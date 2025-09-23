import os
import pickle
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
import time, random
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.support import expected_conditions as EC
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep

def create_driver(session_id, headless=True):
    options = uc.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-background-timer-throttling")
    options.add_argument("--disable-backgrounding-occluded-windows")
    options.add_argument("--disable-renderer-backgrounding")
    options.add_argument("--wm-window-animations-disabled")
    profile_dir = os.path.join(os.getcwd(), f"profile_{session_id}")
    options.user_data_dir = profile_dir  
    driver_exe_dir = os.path.join(os.getcwd(), f"uc_driver_{session_id}")
    os.makedirs(driver_exe_dir, exist_ok=True)
    return uc.Chrome(version_main=139, options=options), options

def linkedin_login(driver, email, password, profile, options):
    """Login manually if cookies are not available, then save cookies."""
    try:
        driver.get("https://www.linkedin.com/")
    except Exception:
        driver.quit()
        driver = uc.Chrome(version_main=139, options=options)
        driver.get("https://www.linkedin.com/")
    human_sleep(3, 6)
    driver.find_element(By.ID, "username").send_keys(email)
    driver.find_element(By.ID, "password").send_keys(password)
    driver.find_element(By.XPATH, "//button[@type='submit']").click()
    human_sleep(30, 35)
    pickle.dump(driver.get_cookies(), open(f"cookies/linkedin_cookies{profile}.pkl", "wb"))
    print("[✔] Cookies saved!")


def use_cookies_or_login(driver, email, password, profile, options):
    """Try loading cookies first, fallback to login if expired/absent."""
    driver.get("https://www.linkedin.com/")
    if os.path.exists(f"cookies/linkedin_cookies{profile}.pkl"):
        try:
            print("[*] Trying cookies login...")
            #  driver.delete_all_cookies()
            # print("driver cookie deleted successfully")
            cookies = pickle.load(open(f"cookies/linkedin_cookies{profile}.pkl", "rb"))
            print("cookie opened successfully")
            for cookie in cookies:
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
    try:
        scrollable_div = WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((
            By.CSS_SELECTOR, "ul.semantic-search-results-list"
        ))
    )
        print("[+] Found scrollable job list <ul>")
        return scrollable_div
    except Exception as e:
        print(f"[-] Could not find scrollable div: {e}")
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

def create_driver(session_id):
    options = uc.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")
    options.add_argument("--headless=new")
    options.add_argument("--disable-background-timer-throttling")
    options.add_argument("--disable-backgrounding-occluded-windows")
    options.add_argument("--disable-renderer-backgrounding")
    options.add_argument("--wm-window-animations-disabled")
    profile_dir = os.path.join(os.getcwd(), f"profile_{session_id}")
    options.user_data_dir = profile_dir  
    driver_exe_dir = os.path.join(os.getcwd(), f"uc_driver_{session_id}")
    os.makedirs(driver_exe_dir, exist_ok=True)
    return uc.Chrome(version_main=139, options=options), options
