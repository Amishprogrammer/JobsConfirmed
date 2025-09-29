import os
import pickle
import time
import random

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException

from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep, human_scroll
from jc_scripts.core.logger import log
from jc_scripts.core.db import get_jc_collection, safe_insert, check_duplicate, upsert

jc_profiles = get_jc_collection('jobsconfirmed','jc_profiles')
jc_company = get_jc_collection("jobsconfirmed", "companies")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def create_driver(session_id: int = 1, headless: bool = False):
    """
    Create a robust undetected Chrome driver with fallback options.
    """
    options = uc.ChromeOptions()
    # Safe flags to avoid crashes
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-gpu")
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--remote-debugging-port=0")  # let Chrome choose a free port
    # Optional: start maximized
    options.add_argument("--start-maximized")
    # Explicit Chrome binary if auto-detect fails
    chrome_binary = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    if os.path.exists(chrome_binary):
        options.binary_location = chrome_binary

    try:
        # Try auto-detect first
        driver = uc.Chrome(options=options)
        log.info("✅ Launched Chrome (auto-detect mode)")
    except Exception as e:
        log.warning("⚠️ Auto-detect failed, retrying with explicit version_main")
        # Get Chrome version manually if needed
        driver = uc.Chrome(version_main=140, options=options)  # adjust if your Chrome is 140.x
        log.info("✅ Launched Chrome (explicit mode)")

    return driver, options

WAIT_TIMEOUT = 10

def extract_company_details(driver):
    """
    Extracts key summary details (Industry, Location, Followers, Employees) 
    from the company top card block, implementing a retry mechanism to handle 
    dynamic/stale elements.

    The function uses a mix of robust CSS Selectors and XPath expressions 
    for reliable data retrieval.

    Args:
        driver: The initialized Selenium WebDriver instance.

    Returns:
        A dictionary containing the extracted data or "N/A" if extraction fails.
    """
    
    MAX_RETRIES = 5
    WAIT_TIME = 5
    REACQUIRE_WAIT = 1 # Short wait for re-acquiring the element inside the loop

    data = {
        "industry": "",
        "location": "",
        "followers": "",
        "employees": ""
    }

    for attempt in range(MAX_RETRIES):
        try:
            log.info(f"--- Attempt {attempt + 1} of {MAX_RETRIES} ---")
            
            # 1. Acquire the main container block (using CSS Selector)
            summary_block = WebDriverWait(driver, WAIT_TIME).until(
                EC.visibility_of_element_located((By.CSS_SELECTOR, "div.org-top-card-summary-info-list"))
            )

            # --- Data Extraction Steps ---
            # NOTE: We re-acquire the summary_block before each major find to prevent StaleElementReferenceException.

            # 2. Extract Industry (CSS Selector: First element in parent)
            data["industry"] = summary_block.find_element(
                By.CSS_SELECTOR, ":scope > div.org-top-card-summary-info-list__info-item:nth-child(1)"
            ).text.strip()

            # Re-acquire summary_block for safety
            summary_block = WebDriverWait(driver, REACQUIRE_WAIT).until(
                 EC.visibility_of_element_located((By.CSS_SELECTOR, "div.org-top-card-summary-info-list"))
            )
            # 3. Extract Location (CSS Selector: First element in .inline-block)
            data["location"] = summary_block.find_element(
                By.CSS_SELECTOR, ".inline-block > div.org-top-card-summary-info-list__info-item:nth-child(1)"
            ).text.strip()

            # Re-acquire summary_block
            summary_block = WebDriverWait(driver, REACQUIRE_WAIT).until(
                 EC.visibility_of_element_located((By.CSS_SELECTOR, "div.org-top-card-summary-info-list"))
            )
            # 4. Extract Followers (XPATH: Robustly targets by text content 'followers')
            data["followers"] = summary_block.find_element(
                By.XPATH, ".//div[text()[contains(normalize-space(), 'followers')]]"
            ).text.strip()

            # Re-acquire summary_block
            summary_block = WebDriverWait(driver, REACQUIRE_WAIT).until(
                 EC.visibility_of_element_located((By.CSS_SELECTOR, "div.org-top-card-summary-info-list"))
            )
            # 5. Extract Employees (CSS Selector: Targets the span within the unique link)
            data["employees"] = summary_block.find_element(
                By.CSS_SELECTOR, "a.org-top-card-summary-info-list__info-item-link > span"
            ).text.strip()
            
            log.info(f"✅ Successfully fetched details on attempt {attempt + 1}.")
            return data # Success! Return the data and exit the function.

        except (TimeoutException, StaleElementReferenceException, NoSuchElementException) as e:
            log.warning(f"❌ Attempt {attempt + 1} failed due to: {type(e).__name__}. Retrying...")
            if attempt == MAX_RETRIES - 1:
                log.warning("🛑 Maximum retries reached. Data extraction failed.")
                return data # Return the default/partial data if all retries fail.
    # input(data)
    return data # Should only be reached if loop somehow finishes without breaking or returning

def collect_profiles_exhaustive(driver, company):
    """
    Exhaustively collects employee profiles from a LinkedIn company page.
    It is resilient to UI variations and uses explicit waits for reliability.
    """
    url = company + 'people/'
    log.info(url)
    driver.get(url)

    # --- IMPROVEMENT 1: Make summary scraping resilient ---
    # Use a try/except block in case this section doesn't exist on the page.
    try:
        # --- IMPROVEMENT 2: Use WebDriverWait instead of sleep ---
        # Wait up to 10 seconds for the summary block to be visible.
        MAX_RETRIES = 3
        WAIT_TIME = 5 # Reduced the wait time slightly inside the loop for faster retries

        industry = location = followers = employees = "" # Initialize variables
        company_data = {}
        for attempt in range(MAX_RETRIES):
            try:
                human_sleep()
                log.info(f"--- Attempt {attempt + 1} of {MAX_RETRIES} ---")
                company_data = extract_company_details(driver)
                if not company_data:
                    raise NoSuchElementException
                # If everything succeeded, break the loop
                log.info(f"✅ Successfully fetched details on attempt {attempt + 1}.")
                break

            except (TimeoutException, StaleElementReferenceException, NoSuchElementException) as e:
                # Catching NoSuchElementException ensures we retry if a child element is missing
                log.warning(f"❌ Attempt {attempt + 1} failed due to: {type(e).__name__}. Retrying...")
                if attempt == MAX_RETRIES - 1:
                    log.warning("🛑 Maximum retries reached. Data extraction failed.")
                    # Optionally raise the error here if you want the script to stop
                    # raise
                # The loop will automatically continue to the next attempt
        # Assuming `company` is a collection object for upsert
        upsert(jc_company, {"company_link": str(company)}, company_data)
        log.info(f"Successfully scraped company details for {str(company)}.")

    except (TimeoutException, NoSuchElementException):
        log.warning(f"Could not find company summary block for '{str(company)}'. Continuing without it.")

    # Loop to click "Show more results"
    while True:
        try:
            human_scroll(driver, steps=2)
            show_more_button = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, "//button[span[text()='Show more results']]"))
            )
            driver.execute_script("arguments[0].click();", show_more_button)
            log.info("Clicked 'Show more results'...")
            human_sleep(3, 5) # Sleep here is okay to wait for XHR call to finish
        except TimeoutException:
            log.info("No more 'Show more results' button found. Page is fully loaded.")
            break
        except Exception as e:
            log.error(f"An error occurred while clicking 'Show more': {e}")
            break

    # --- IMPROVEMENT 3: Use a more specific selector for profiles ---
    # This targets links specifically within the profile card elements.
    log.info("Page fully loaded. Collecting all profile links...")
    profile_elements = driver.find_elements(By.XPATH, "//div[contains(@class, 'org-people-profile-card__profile-info')]//a")
    
    # Use a set for automatic deduplication and clean the URLs
    profiles = {
        link.get_attribute("href").split('?')[0] 
        for link in profile_elements if '/in/' in link.get_attribute("href")
    }
    
    log.info(f"Exhaustive collection complete. Found {len(profiles)} unique profiles.")
    return list(profiles)

def linkedin_login(driver, email, password, profile, options, counter=0):
    """Login manually if cookies are not available, then save cookies."""
    human_sleep(3, 6)
    if counter > 3:
        return False
    if 'feed' in driver.current_url:
        return True
    if "guest_homepage" in driver.current_url:
        log.info(driver.current_url)
    checker = 0
    try:
        email_field = driver.find_element(By.ID, "username")
        if email_field:
            email_field.send_keys(email)
    except:
        checker += 1
        log.info("USERRNAME field not found")
    try:
        password_field = driver.find_element(By.ID, "password")
        if password_field:
            password_field.send_keys(password)
    except:
        checker += 1
        log.info("Password field not found")
    try:
        button = driver.find_element(By.XPATH, "//button[@type='submit']")
        if button:
            button.click()
    except:
        log.info("BUTTON not found")
        checker += 1
    if checker == 3:
        driver.get('https://www.linkedin.com/login?fromSignIn=true&trk=guest_homepage-basic_nav-header-signin')
        return linkedin_login(driver=driver, email=email, password=password, profile=profile, options=options, counter=counter)
    human_sleep(3, 5)
    if "feed" not in driver.current_url:
        try:
            driver.get("https://www.linkedin.com/login?fromSignIn=true&trk=guest_homepage-basic_nav-header-signin")
            linkedin_login(driver, email=email, password=password, profile=profile, counter=counter+1, options=options)
        except Exception:
            driver.quit()
            driver = uc.Chrome(version_main=139, options=options)
            driver.get("https://www.linkedin.com/login?fromSignIn=true&trk=guest_homepage-basic_nav-header-signin")
            linkedin_login(driver, email=email, password=password, profile=profile, options=options, counter=counter+1)
    cookie_file = os.path.join(BASE_DIR, "..","..","..", "cookies", f"linkedin_cookies{profile}.pkl")
    cookie_file = os.path.normpath(cookie_file)
    log.info(cookie_file)
    pickle.dump(driver.get_cookies(), open(cookie_file, "wb"))
    upsert(jc_profiles, {'email': email}, {"profile": profile, "email":email,"password": password})
    log.info("[✔] Cookies saved!")
    return True

def save_screenshot_on_error(driver, company_name):
    """Takes a snapshot if an unexpected error occurs."""
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    folder = os.path.join("snapshots", company_name)
    os.makedirs(folder, exist_ok=True)
    filepath = os.path.join(folder, f"error_{timestamp}.png")
    driver.save_screenshot(filepath)
    log.warning(f"[!] Snapshot saved on error: {filepath}")

def use_cookies_or_login(driver, profile, options):
    profile_doc = jc_profiles.find_one({"profile": f'{profile}'})
    if profile_doc:
        email = profile_doc.get('email')
        password = profile_doc.get('password')
    else:
        return False
    """Try loading cookies first, fallback to login if expired/absent. Returns True on success."""
    
    # --- Setup File Path ---
    driver.get("https://www.linkedin.com/")
    # Assuming BASE_DIR is defined and imports are correct
    cookie_file = os.path.normpath(os.path.join(BASE_DIR, "..", "..", "..", "cookies", f"linkedin_cookies{profile}.pkl"))
    log.info(f"Cookie file path: {cookie_file}")

    # --- Helper to check if the user is successfully logged in ---
    def is_logged_in(driver):
        # A robust check: look for a known element on the feed/home page, or 'feed' in URL
        return 'feed' in driver.current_url or 'mynetwork' in driver.current_url
    
    # --- Cookie Attempt ---
    if os.path.exists(cookie_file):
        try:
            log.info("[*] Trying cookies login...")
            cookies = pickle.load(open(cookie_file, "rb"))
            
            for cookie in cookies:
                # Prepare and add cookie (handling expiry and potential errors)
                cookie.pop("expiry", None)
                try:
                    driver.add_cookie(cookie)
                except Exception as ce:
                    log.warning(f"[!] Skipped a cookie: {ce}")
            
            driver.refresh()
            human_sleep(2, 5) # Wait for page refresh and load

            if is_logged_in(driver):
                log.info("[✔] Cookies successfully loaded, session active.")
                return True # <--- SUCCESS PATH 1 (Cookies worked)
            
            # Check for the 'Sign in as' redirect button (session redirect logic)
            try:
                a_tag = driver.find_element(By.XPATH, '//a[.//div[contains(text(),"Sign in as")]]')
                a_tag.click()
                log.info("[✔] Clicked 'Sign in as' redirect. Waiting for final load.")
                human_sleep(3, 5)
                
                if is_logged_in(driver):
                    log.info("[✔] Logged in successfully after session redirect.")
                    # Save fresh cookies after successful login
                    pickle.dump(driver.get_cookies(), open(cookie_file, "wb"))
                    return True # <--- SUCCESS PATH 2 (Redirect worked)

            except NoSuchElementException:
                # No 'Sign in as' button found, session is either active or expired.
                pass
            
            # If still not logged in, cookies failed. Fall through to manual login.
            if not is_logged_in(driver):
                log.info("[-] Cookies invalid/expired, falling back to manual login.")
                # The manual login will handle saving new cookies upon success
                return linkedin_login(driver, email, password, profile, options) # <--- SUCCESS PATH 3 (Manual login)

        except Exception as e:
            log.warning(f"[-] Error during cookie load/check ({e}). Falling back to manual login.")
            # The manual login will handle saving new cookies upon success
            return linkedin_login(driver, email, password, profile, options) # <--- SUCCESS PATH 4 (Manual login)
            
    # --- Manual Login (Cookie file did not exist) ---
    else:
        driver.get('https://www.linkedin.com/login?fromSignIn=true')
        log.warning("[!] Cookies file not found, logging in manually.")
        # The manual login will return True/False and save cookies on success
        return linkedin_login(driver, email, password, profile, options) # <--- SUCCESS PATH 5 (Manual login)

    # --- Default/Final Return (Should only be reached if all logic fails to establish a session) ---
    return False

def get_scrollable_div(driver, company = False, timeout=10):
    """
    Locates the main scrollable <ul> element containing the job cards.
    Uses a primary selector and a robust fallback if the primary fails.
    """
    try:
        # NOTE: Your primary strategy is likely to fail due to dynamic/missing classes.
        # It's kept here for completeness, but the robust fallback is better.
        if company:
            scrollable_element = WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((
                    By.CSS_SELECTOR, "ul[role='list']"
                )))
        else:
            scrollable_element = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((
                By.CSS_SELECTOR, "ul.semantic-search-results-list" 
            )))
        log.info("[+] Found scrollable job list <ul> via primary selector.")
        return scrollable_element
    except Exception as e:
        log.warning(f"[-] Primary selector failed: {e}")
        try:
            # --- Robust Fallback Strategy: Find a job card (li) and get its parent <ul> ---
            first_li = WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((
                    By.CSS_SELECTOR, "li[data-occludable-job-id]"
                ))
            )
            
            # Navigate from <li> to its parent <ul>, which is the scrollable container.
            # The original XPath was './parent::ul/parent::div', which is likely the wrapper DIV.
            # However, in most LinkedIn structures, the <ul> itself is the scrollable element.
            # We'll use the <ul> as the default scroll element based on common LinkedIn structure.
            scrollable_ul = first_li.find_element(By.XPATH, "./parent::ul") 
            
            log.info("[+] Found scrollable job list <ul> via robust fallback.")
            return scrollable_ul
        except Exception as e:
            log.error(f"[-] FATAL: Could not find scrollable div using any method: {e}")
        return None


def scroll_and_click_jobs(driver, jobs=False, company=False, iterations=5, delay=(0.8, 1.6)):
    for _ in range(1):
        log.info(_+1)
        
        # Get the scrollable element
        scrollable_div = get_scrollable_div(driver, company=company)
        if not scrollable_div:
            log.info("[-] Scrollable div not found, skipping.")
            return

        # Reset scroll to top
        driver.execute_script("arguments[0].scrollTop = 0;", scrollable_div)
        
        # Perform scrolling to load all/many job cards
        step = 1.0 / max(iterations, 1)
        if not jobs:
            for i in range(iterations):
                # Scroll down by a fraction of the total scroll height
                driver.execute_script(
                    "arguments[0].scrollTop += arguments[0].scrollHeight * arguments[1];",
                    scrollable_div, step
                )
                log.info(f"[+] Scroll iteration {i+1}/{iterations}")
                time.sleep(random.uniform(*delay))
        
        # Locate all job cards (the divs containing data-job-id)
        job_cards = driver.find_elements(
            By.XPATH,
            "//div[@data-job-id]"
        )
        log.info(f"[+] Found {len(job_cards)} job cards")
        
        if not jobs:
            job_cards = driver.find_elements(
                By.XPATH,
                "//div[contains(@class, 'linked-area')]"
            )
            log.info(f"[+] Found {len(job_cards)} company cards (non-job mode)")
            human_sleep(4,7) # Wait after scrolling
        
        # --- NEW IMPRESSION LOGIC ---
        
        # We will iterate through job cards and simulate a 300ms impression
        # on the main job card container (which is a non-link element).
        impression_delay_ms = 350
        
        for idx, card in enumerate(job_cards, 1):
            try:
                # 1. Scroll the element into the center of the viewport
                # This simulates the element becoming visible (an "impression").
                driver.execute_script("arguments[0].scrollIntoView({block:'center'});", card)
                
                # 2. Simulate the impression duration (300ms)
                # We use time.sleep to pause the script.
                time.sleep(impression_delay_ms / 1000.0)
                
                log.info(f"[+] Simulating {impression_delay_ms}ms impression on job card #{idx}")
                
            except Exception as e:
                log.error(f"[-] Error simulating impression on card #{idx}: {e}")

        # The commented-out code for clicking is removed, as the goal was just to implement the impression.
        
        # Reset scroll to top before returning
        driver.execute_script("arguments[0].scrollTop = 0;", scrollable_div)
        
        # Return a random job ID or None as originally intended
        return job_cards[random.randint(0,len(job_cards)-1)].get_attribute("data-job-id") if job_cards else None
