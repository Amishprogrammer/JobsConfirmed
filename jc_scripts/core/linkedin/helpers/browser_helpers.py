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
from jc_scripts.core.platform_paths import cookies_file
from jc_scripts.core.debug import (
    DebugRecorder, new_run as _new_run, is_enabled as _debug_enabled,
    debug_event,
)
import psutil

# Module-scoped debug run dir; lazily created on first use when JC_DEBUG=1.
_BH_DEBUG_RUN = _new_run("browser_helpers") if _debug_enabled() else None


jc_profiles = get_jc_collection('jobsconfirmed','admin_profiles')
jc_company = get_jc_collection("jobsconfirmed", "companies")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
def cleanup_driver(driver):
    """Safely quit the Selenium driver and kill its OWN orphan children.

    Previously this scanned every process on the host and killed any
    `chrome.exe`/`chromedriver.exe` — that would terminate the user's
    unrelated Chrome windows on a shared machine. Scope is now narrowed
    to the driver's own service PID and its descendants.
    """
    driver_pid = None
    try:
        driver_pid = getattr(getattr(driver, "service", None), "process", None)
        driver_pid = driver_pid.pid if driver_pid else None
    except Exception:
        driver_pid = None

    try:
        driver.quit()
        log.info("Driver.quit() called successfully.")
    except Exception as e:
        log.warning(f"⚠️ driver.quit() failed: {e}")

    if driver_pid is None:
        return
    try:
        parent = psutil.Process(driver_pid)
        children = parent.children(recursive=True)
        for proc in children + [parent]:
            try:
                proc.kill()
                log.info(f"Killed child process: {proc.name()} (PID {proc.pid})")
            except psutil.NoSuchProcess:
                continue
            except Exception as e:
                log.warning(f"Failed to kill {proc.pid}: {e}")
    except psutil.NoSuchProcess:
        pass
    except Exception as e:
        log.warning(f"cleanup_driver could not enumerate children: {e}")

def _build_chrome_options(headless: bool, binary_path: str | None, user_data_dir: str | None):
    """Construct a fresh uc.ChromeOptions (uc rejects reuse)."""
    options = uc.ChromeOptions()
    base_flags = [
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--disable-blink-features=AutomationControlled",
        "--remote-debugging-port=0",
        "--start-maximized",
    ]
    # --disable-gpu + --headless=new crashes Chrome 148 on macOS (window dies
    # immediately). Only add it in headful mode where it's harmless.
    if not headless:
        base_flags.insert(1, "--disable-gpu")
    for flag in base_flags:
        options.add_argument(flag)
    if headless:
        options.add_argument("--headless=new")
    if binary_path and os.path.exists(binary_path):
        options.binary_location = binary_path
    # --user-data-dir is also unsafe with headless+Chrome 148. uc auto-creates
    # an isolated dir per driver anyway.
    if user_data_dir and not headless:
        options.add_argument(f"--user-data-dir={user_data_dir}")
    return options


def create_driver(session_id: int = 1, headless: bool = False):
    """Create a robust undetected Chrome driver.

    Detects browser version BEFORE first launch and passes `version_main`
    on the initial uc.Chrome() call — eliminates the version-mismatch
    failure path that left a stale Chrome subprocess behind on retry.
    """
    from jc_scripts.core.platform_paths import (
        detect_chromium_binary,
        detect_chrome_major_version,
    )
    import tempfile

    binary_path = detect_chromium_binary()
    if binary_path:
        log.info(f"Chrome binary set to: {binary_path}")
    else:
        log.warning("No Chromium-family browser detected; uc will try auto-detect")

    chrome_major = detect_chrome_major_version(binary_path)

    # Unique per-driver profile dir. Cleaned by OS-tempdir reaper; we don't
    # bother removing manually because uc sometimes lazily writes after quit.
    user_data_dir = tempfile.mkdtemp(prefix=f"uc-profile-{session_id}-")

    def _try_launch(version_main, label):
        opts = _build_chrome_options(headless, binary_path, user_data_dir)
        kw = {"options": opts}
        if version_main:
            kw["version_main"] = version_main
        d = uc.Chrome(**kw)
        log.info(f"✅ Launched Chrome ({label}, major={version_main})")
        return d, opts

    try:
        driver, options = _try_launch(chrome_major, "primary")
    except Exception as e:
        log.warning(f"⚠️ Primary launch failed ({e}); retrying after stale-process cleanup")
        # Best-effort: kill leftover Chrome subprocesses owned by THIS python
        # process tree to avoid retry attaching to a dead window.
        try:
            me = psutil.Process(os.getpid())
            for child in me.children(recursive=True):
                cname = (child.name() or "").lower()
                if "chrome" in cname or "chromedriver" in cname:
                    try:
                        child.kill()
                    except psutil.NoSuchProcess:
                        pass
        except Exception as cleanup_err:
            log.debug(f"stale-proc cleanup skipped: {cleanup_err}")
        # Fresh tmp dir for retry — same dir cannot be reused while Chrome
        # holds a SingletonLock.
        user_data_dir = tempfile.mkdtemp(prefix=f"uc-profile-{session_id}-retry-")
        driver, options = _try_launch(chrome_major, "retry")

    resolutions = [(1920, 1080), (1366, 768), (1440, 900), (1536, 864)]
    width, height = random.choice(resolutions)
    try:
        driver.set_window_size(width, height)
    except Exception as e:
        # Headless Chrome 148+ has no window pre-navigation; resize is best-effort.
        log.warning(f"set_window_size skipped (headless pre-nav): {e}")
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
            human_scroll(driver)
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

def linkedin_login(driver, email, password, profile, options, counter=0, max_retries=3, persist_credentials=True):
    """Login manually if cookies are not available, then save cookies.
       Returns True on success, False on complete failure.
    """
    human_sleep(3, 6)
    if "session_redirect" in driver.current_url:
        try:
            button = driver.find_element(By.XPATH, "//button[contains(@aria-label, 'Login as')]")
            button.click()
            log.info("[✔] Logged in successfully after session redirect.")
            pickle.dump(driver.get_cookies(), open(cookies_file(profile), "wb"))
            human_sleep(3, 5)
            # Re-navigate after login
        except NoSuchElementException:
            log.error("[X] Failed to find the 'Login as' button after session redirect.")
            return
    if counter >= max_retries:
        log.error(f"❌ Max login attempts ({max_retries}) reached. Aborting login.")
        cleanup_driver(driver)
        return False

    if 'feed' in driver.current_url:
        return True

    checker = 0
    try:
        email_field = driver.find_element(By.ID, "username")
        if email_field:
            email_field.send_keys(email)
    except:
        checker += 1
        log.info("USERNAME field not found")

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
        log.info("[*] No login fields found — waiting 30s for LinkedIn auto-login / passkey flow")
        for waited in range(30):
            time.sleep(1)
            if "feed" in driver.current_url or "mynetwork" in driver.current_url:
                log.info(f"[✔] Auto-login completed after {waited+1}s")
                cookie_file = cookies_file(profile)
                try:
                    pickle.dump(driver.get_cookies(), open(cookie_file, "wb"))
                    log.info("[✔] Cookies saved after auto-login")
                except Exception as e:
                    log.warning(f"Could not persist cookies after auto-login: {e}")
                return True
        log.warning("[-] Auto-login did not complete in 30s; retrying login page")
        driver.get('https://www.linkedin.com/login?fromSignIn=true')
        time.sleep(5)
        return linkedin_login(driver, email=email, password=password,
                              profile=profile, counter=counter+1, options=options,
                              persist_credentials=persist_credentials)

    human_sleep(3, 5)
    if "feed" not in driver.current_url:
        log.warning("[-] Login failed, retrying...")
        return linkedin_login(driver, email=email, password=password,
                              profile=profile, counter=counter+1, options=options,
                              persist_credentials=persist_credentials)

    cookie_file = cookies_file(profile)
    pickle.dump(driver.get_cookies(), open(cookie_file, "wb"))
    if persist_credentials:
        # Central-fleet bookkeeping only — a local/desktop caller passes
        # persist_credentials=False (see use_local_session below) so a
        # student's own password is never written to the shared
        # admin_profiles pool.
        upsert(jc_profiles, {'email': email}, {"profile": profile, "email":email,"password": password})
    log.info("[✔] Cookies saved!")
    return True

def save_screenshot_on_error(driver, company_name):
    """Best-effort snapshot. Silently no-ops if the session is already dead so
    callers don't mask the original error with a screenshot exception."""
    try:
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        folder = os.path.join("snapshots", company_name)
        os.makedirs(folder, exist_ok=True)
        filepath = os.path.join(folder, f"error_{timestamp}.png")
        driver.save_screenshot(filepath)
        log.warning(f"[!] Snapshot saved on error: {filepath}")
    except Exception as e:
        log.warning(f"[!] Could not save snapshot ({e}); session likely dead")

def use_cookies_or_login(driver, profile, options):
    profile_doc = jc_profiles.find_one({"profile": profile})
    if not profile_doc:
        log.error("[-] No credentials found in DB for this profile.")
        cleanup_driver(driver)
        return False

    email = profile_doc.get('email')
    password = profile_doc.get('password')

    driver.get("https://www.linkedin.com/")
    cookie_file = cookies_file(profile)
    log.info(f"Cookie file path: {cookie_file}")

    def is_logged_in(driver):
        return 'feed' in driver.current_url or 'mynetwork' in driver.current_url

    if os.path.exists(cookie_file):
        try:
            log.info("[*] Trying cookies login...")
            cookies = pickle.load(open(cookie_file, "rb"))
            for cookie in cookies:
                cookie.pop("expiry", None)
                try:
                    driver.add_cookie(cookie)
                except Exception as ce:
                    log.warning(f"[!] Skipped a cookie: {ce}")
            driver.refresh()
            human_sleep(10, 15)

            if is_logged_in(driver):
                log.info("[✔] Cookies successfully loaded, session active.")
                return True

            log.info("[-] Cookies invalid, falling back to manual login.")
            success = linkedin_login(driver, email, password, profile, options)
            if not success:
                cleanup_driver(driver)
            return success

        except Exception as e:
            log.warning(f"[-] Error during cookie load ({e}). Falling back to manual login.")
            success = linkedin_login(driver, email, password, profile, options)
            if not success:
                cleanup_driver(driver)
            return success

    else:
        log.warning("[!] Cookies file not found, logging in manually.")
        success = linkedin_login(driver, email, password, profile, options)
        if not success:
            cleanup_driver(driver)
        return success
def use_local_session(driver, profile):
    """Local-only counterpart to use_cookies_or_login(): NEVER reads or
    writes the central admin_profiles Mongo collection, and NEVER attempts
    a login itself. A desktop install automates one student's own
    LinkedIn account from a session captured once via
    capture_first_run_session() below (Option B: the student logs into
    LinkedIn themselves, in their own real browser window, however
    LinkedIn asks -- password, 2FA, passkey, whatever -- and we only ever
    replay the resulting cookies afterward, headless or not. Their
    password never passes through this codebase.)

    Returns True if a valid cached session was reused. Returns False if
    there's no cookie file yet, or the cached session has expired -- the
    caller should treat that as "first-run setup hasn't happened (or needs
    redoing) on this machine" and either abort (a headless batch run has
    no one at the keyboard to log in) or point the caller at
    linkedin_session_setup.py's CLI / the sidecar's /linkedin/connect
    route, whichever is calling.
    """
    cookie_file = cookies_file(profile)
    log.info(f"[local-session] Cookie file path: {cookie_file}")

    if not os.path.exists(cookie_file):
        log.warning("[local-session] No local cookie file yet -- first-run login required.")
        return False

    def is_logged_in(d):
        return 'feed' in d.current_url or 'mynetwork' in d.current_url

    driver.get("https://www.linkedin.com/")
    try:
        log.info("[local-session] Trying cookies login...")
        cookies = pickle.load(open(cookie_file, "rb"))
        for cookie in cookies:
            cookie.pop("expiry", None)
            try:
                driver.add_cookie(cookie)
            except Exception as ce:
                log.warning(f"[!] Skipped a cookie: {ce}")
        driver.refresh()
        human_sleep(10, 15)
        if is_logged_in(driver):
            log.info("[local-session] Cookies valid, session active.")
            return True
        log.info("[local-session] Cookies invalid/expired -- first-run login required again.")
        return False
    except Exception as e:
        log.warning(f"[local-session] Error during cookie load ({e}) -- first-run login required.")
        return False


def capture_first_run_session(driver, profile, timeout_seconds=300, poll_interval=2):
    """First-run LinkedIn session capture (Option B: "let them log in
    themselves"). The caller MUST have launched `driver` HEADFUL
    (create_driver(..., headless=False)) -- this opens LinkedIn's own
    login page with nothing pre-filled and simply waits for LinkedIn to
    consider the student logged in, however that actually happens
    (password, an authenticator app, a passkey, an email code, a "verify
    it's you" challenge -- whatever LinkedIn itself decides to ask for on
    that machine/account). We never see or type the student's password;
    it goes straight from their own keyboard into LinkedIn's own page in
    a real, visible browser window.

    Once logged in, writes ONLY the local cookie file
    (cookies_file(profile), same one use_local_session() reads) and never
    touches the central admin_profiles Mongo collection.

    Returns True if login completed within timeout_seconds, False on
    timeout (the caller should tell the student to run it again and
    finish logging in before it times out)."""
    driver.get("https://www.linkedin.com/login")
    log.info("[first-run] Waiting for the student to finish logging in to LinkedIn...")

    def is_logged_in(d):
        return 'feed' in d.current_url or 'mynetwork' in d.current_url

    waited = 0
    while waited < timeout_seconds:
        try:
            logged_in = is_logged_in(driver)
        except Exception as e:
            log.warning(f"[first-run] Could not read current_url ({e}); is the window still open?")
            return False
        if logged_in:
            cookie_file = cookies_file(profile)
            pickle.dump(driver.get_cookies(), open(cookie_file, "wb"))
            log.info(f"[first-run] Login detected -- cookies saved to {cookie_file}")
            return True
        time.sleep(poll_interval)
        waited += poll_interval

    log.warning(f"[first-run] Timed out after {timeout_seconds}s waiting for login")
    return False


def _snapshot_dom_on_failure(driver, label: str):
    """Dump HTML + screenshot when a selector misses, so we can pin the new DOM.

    No-op unless JC_DEBUG=1. Artifacts land under debug/<run>/.
    """
    if _BH_DEBUG_RUN is None:
        return
    try:
        rec = DebugRecorder(driver, _BH_DEBUG_RUN, label)
        rec.snapshot("selector_miss")
        debug_event(_BH_DEBUG_RUN, "selector_miss", label=label,
                    url=getattr(driver, "current_url", ""))
    except Exception as e:
        log.warning(f"[debug] snapshot failed: {e}")


# Selector candidates for LinkedIn search results (company tab). Tried in
# order — first match wins. Newest selectors first so the script tracks DOM
# changes without code edits. Add a new one at the top when LinkedIn ships.
_COMPANY_SCROLLABLE_SELECTORS = [
    # 2025/2026 layout — search results live under a div with role=list
    "div[role='list']",
    "div.search-results-container ul",
    "div.search-results__list",
    # Older layouts
    "ul[role='list']",
    "ul.reusable-search__entity-result-list",
    "ul.scaffold-layout__list-container",
]


def get_scrollable_div(driver, company=False, timeout=10):
    """Locate the scrollable list container on a LinkedIn search results page.

    For `company=True` we walk a list of known selectors (newest first) so the
    script keeps working when LinkedIn ships a small DOM change. On total
    miss we dump an HTML + screenshot via DebugRecorder for post-mortem.
    """
    try:
        if company:
            last_err = None
            for sel in _COMPANY_SCROLLABLE_SELECTORS:
                try:
                    el = WebDriverWait(driver, max(timeout // 3, 3)).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, sel))
                    )
                    log.info(f"[+] scrollable container matched selector: {sel}")
                    return el
                except Exception as e:
                    last_err = e
                    continue
            log.error("[-] FATAL: no scrollable container matched any selector")
            _snapshot_dom_on_failure(driver, "get_scrollable_div_company")
            return None

        # Non-company (job results) path
        first_li = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "li.scaffold-layout__list-item"))
        )
        parent_ul = first_li.find_element(By.XPATH, "./parent::ul")
        is_scrollable = driver.execute_script(
            "return arguments[0].scrollHeight > arguments[0].clientHeight;", parent_ul
        )
        if is_scrollable:
            log.info("[+] Found scrollable <ul> element.")
            return parent_ul
        grandparent_div = parent_ul.find_element(By.XPATH, "./parent::div")
        log.info("[+] Using parent <div> as scrollable container.")
        return grandparent_div

    except Exception as e:
        log.error(f"[-] FATAL: Could not find scrollable container: {e}")
        _snapshot_dom_on_failure(driver, "get_scrollable_div_jobs")
        return None

def _is_internally_scrollable(driver, el):
    try:
        return bool(driver.execute_script(
            "return arguments[0].scrollHeight > arguments[0].clientHeight + 4;", el
        ))
    except Exception:
        return False


def scroll_and_click_jobs(driver, jobs=False, company=False, iterations=5, delay=(0.8, 1.6)):
    for _ in range(1):
        # Get the scrollable element
        scrollable_div = get_scrollable_div(driver, company=company)
        if not scrollable_div:
            log.info("[-] Scrollable div not found, skipping.")
            return

        use_window_scroll = not _is_internally_scrollable(driver, scrollable_div)
        if use_window_scroll:
            log.info("[+] container not internally scrollable → using window scroll")
            driver.execute_script("window.scrollTo(0, 0);")
        else:
            driver.execute_script("arguments[0].scrollTop = 0;", scrollable_div)

        step = 1.0 / max(iterations, 1)
        for i in range(iterations):
            if use_window_scroll:
                driver.execute_script(
                    "window.scrollBy(0, document.documentElement.scrollHeight * arguments[0]);",
                    step,
                )
            else:
                driver.execute_script(
                    "arguments[0].scrollTop += arguments[0].scrollHeight * arguments[1];",
                    scrollable_div, step,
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

        # Reset scroll to top before returning
        if use_window_scroll:
            driver.execute_script("window.scrollTo(0, 0);")
        else:
            driver.execute_script("arguments[0].scrollTop = 0;", scrollable_div)

        return job_cards[random.randint(0, len(job_cards) - 1)].get_attribute("data-job-id") if job_cards else None
