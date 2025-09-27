import os
import pickle
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
import time, random
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep, human_scroll
from jc_scripts.core.logger import log
from jc_scripts.core.db  import get_jc_collection, safe_insert, check_duplicate, upsert

jc_profiles = get_jc_collection('jobs_confirmed','jc_profiles')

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
        print("✅ Launched Chrome (auto-detect mode)")
    except Exception as e:
        print("⚠️ Auto-detect failed, retrying with explicit version_main")
        # Get Chrome version manually if needed
        driver = uc.Chrome(version_main=140, options=options)  # adjust if your Chrome is 140.x
        print("✅ Launched Chrome (explicit mode)")

    return driver, options

def collect_profiles_exhaustive(driver, company):
    """
    Exhaustively clicks "Show more results" until all profiles are loaded,
    then scrapes them all at once for a complete list.
    """
    url = f"https://www.linkedin.com/company/{company}/people/"
    driver.get(url)
    human_sleep(4, 7)

    # Loop to click the "Show more" button until it's gone
    while True:
        human_scroll(driver, iterations=2) # Scroll to trigger the button
        try:
            show_more_button = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, "//button[span[text()='Show more results']]"))
            )
            driver.execute_script("arguments[0].click();", show_more_button)
            print("[+] Clicked 'Show more results'...")
            human_sleep(4, 7) # Wait for new results to load
        except TimeoutException:
            print("[-] No more 'Show more results' button found. Page is fully loaded.")
            break
        except Exception as e:
            print(f"[!] An error occurred while clicking 'Show more': {e}")
            break

    # After the page is fully loaded, scrape all profiles
    print("[i] Page fully loaded. Collecting all profile links...")
    all_links = driver.find_elements(By.XPATH, "//a[contains(@href, '/in/')]")
    profiles = {link.get_attribute("href").split("?")[0] for link in all_links if '/in/' in link.get_attribute("href")}
    
    print(f"[✔] Exhaustive collection complete. Found {len(profiles)} unique profiles.")
    return list(profiles)


def linkedin_login(driver, email, password, profile, options):
    """Login manually if cookies are not available, then save cookies."""
    try:
        driver.get("https://www.linkedin.com/login?fromSignIn=true&trk=guest_homepage-basic_nav-header-signin")
    except Exception:
        driver.quit()
        driver = uc.Chrome(version_main=139, options=options)
        driver.get("https://www.linkedin.com/login?fromSignIn=true&trk=guest_homepage-basic_nav-header-signin")
    human_sleep(3, 6)
    driver.find_element(By.ID, "username").send_keys(email)
    driver.find_element(By.ID, "password").send_keys(password)
    driver.find_element(By.XPATH, "//button[@type='submit']").click()
    human_sleep(30, 35)
    pickle.dump(driver.get_cookies(), open(f"jc_scripts\cookies\linkedin_cookies{profile}.pkl", "wb"))
    upsert(jc_profiles, {"profile": profile, 'email': email}, {"password": password})
    print("[✔] Cookies saved!")

def save_screenshot_on_error(driver, company_name):
    """Takes a snapshot if an unexpected error occurs."""
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    folder = os.path.join("snapshots", company_name)
    os.makedirs(folder, exist_ok=True)
    filepath = os.path.join(folder, f"error_{timestamp}.png")
    driver.save_screenshot(filepath)
    print(f"[!] Snapshot saved on error: {filepath}")

def use_cookies_or_login(driver, email, password, profile, options):
    """Try loading cookies first, fallback to login if expired/absent."""
    driver.get("https://www.linkedin.com/")
    upsert(jc_profiles, {"profile": profile, 'email': email}, {"last_used": time.time()})
    if os.path.exists(f"jc_scripts\cookies\linkedin_cookies{profile}.pkl"):
        try:
            print("[*] Trying cookies login...")
            #  driver.delete_all_cookies()
            # print("driver cookie deleted successfully")
            cookies = pickle.load(open(f"jc_scripts\cookies\linkedin_cookies{profile}.pkl", "rb"))
            print("cookie opened successfully")
            for cookie in cookies:
                cookie.pop("expiry", None)  # Remove expiry if present
                try:
                    driver.add_cookie(cookie)
                except Exception as ce:
                    print(f"[!] Skipped a cookie: {ce}")
            driver.refresh()
            human_sleep(2,5)
            if "login" in driver.current_url and not driver.current_url.startswith("https://www.linkedin.com/feed"):
                print("[-] Cookies invalid/expired, logging in again.")
                linkedin_login(driver, email, password, profile, options)
        except Exception as e:
            print(f"[-] Could not load cookies: {e}")
            linkedin_login(driver, email, password, profile, options)
        
    else:
        print("[!] Cookies file not found, logging in manually.")
        linkedin_login(driver, email, password, profile, options)

def get_scrollable_div(driver, timeout=10):
    """
    Locates the main scrollable <ul> element containing the job cards.
    Uses a primary selector and a robust fallback if the primary fails.
    """
    try:
        # --- Primary Strategy (Less reliable due to class obfuscation, but direct) ---
        scrollable_div = WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((
            # Use a more generic, layout-based selector if available, or the one you know worked before
            # The class "semantic-search-results-list" is not in your HTML, so this is likely to fail.
            By.CSS_SELECTOR, "ul.semantic-search-results-list" 
        )))
        log.info("[+] Found scrollable job list <ul> via primary selector.")
        return scrollable_div
    except Exception as e:
        # --- Fallback Strategy (More reliable based on stable list item class) ---
        log.warning(f"[-] Primary selector failed")
        try:
            first_li = WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((
                    By.CSS_SELECTOR, "li[data-occludable-job-id]"
                ))
            )

            # 2. Get the parent <ul> element which is the scrollable container
            scrollable_ul = first_li.find_element(By.XPATH, "./parent::ul/parent::div")
            
            # NOTE: If you need the *outer* DIV (the grandparent of the <li>),
            # change the XPath to: ./parent::ul/parent::div

            return scrollable_ul
        except Exception as e:
            log.error(f"[-] FATAL: Could not find scrollable div using any method: {e}")
        return None


def scroll_and_click_jobs(driver, iterations=5, delay=(0.8, 1.6)):
    for _ in range(1):
        print(_+1)
        scrollable_div = get_scrollable_div(driver)
        if not scrollable_div:
            print("[-] Scrollable div not found, skipping.")
            return
        driver.execute_script("arguments[0].scrollTop = 0;", scrollable_div)
        step = 1.0 / max(iterations, 1)
        for i in range(iterations):
            driver.execute_script(
                "arguments[0].scrollTop += arguments[0].scrollHeight * arguments[1];",
                scrollable_div, step
            )
            print(f"[+] Scroll iteration {i+1}/{iterations}")
            time.sleep(random.uniform(*delay))
        job_cards = driver.find_elements(
            By.XPATH,
            "//div[@data-job-id]"
        )
        print(f"[+] Found {len(job_cards)} job cards")
        human_sleep(4,7)
        # clicked = 0
        # for idx, card in enumerate(job_cards, 1):
        #     try:
        #         # Find the clickable <a> inside the card
        #         link = None
        #         for sel in [
        #             ".//a[contains(@class,'job-card-list__title')]",
        #             ".//a[@role='link']",
        #             ".//a[@href]"
        #         ]:
        #             found = card.find_elements(By.XPATH, sel)
        #             if found:
        #                 link = found[0]
        #                 break

        #         if not link:
        #             print(f"[-] No clickable anchor found for card #{idx}")
        #             continue

        #         # Scroll and click via JS (bypasses “not clickable at point” errors)
        #         driver.execute_script("arguments[0].scrollIntoView({block:'center'});", link)
        #         time.sleep(0.1)
        #         driver.execute_script("arguments[0].click();", link)

        #         jid = card.get_attribute("data-job-id")
        #         print(f"[+] Clicked job card #{idx} id={jid}")
        #         clicked += 1

        #         # Wait for details to load
        #         time.sleep(random.uniform(1.2, 2.0))
        #     except Exception as e:
        #         print(f"[-] Error on card #{idx}: {e}")

        # print(f"[=] Done. Clicked {clicked}/{len(job_cards)} job cards.")
    driver.execute_script("arguments[0].scrollTop = 0;", scrollable_div)
    return job_cards[0].get_attribute("data-job-id") if job_cards else None
