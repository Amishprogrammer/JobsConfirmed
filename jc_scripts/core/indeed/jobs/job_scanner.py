import argparse
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
import re
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, ElementClickInterceptedException
import time
import json
from urllib.parse import parse_qs, urlparse
import base64
from jc_scripts.core.indeed.request_helpers import create_driver
from jc_scripts.core.indeed.queue_helpers import consume_from_queue
from jc_scripts.core.db import get_jc_collection, safe_insert, upsert
from jc_scripts.core.logger import log
from selenium.common.exceptions import WebDriverException
from jc_scripts.core.indeed.jobs.screen_toggler import set_window_topmost_by_title
driver = None
def analyze_page(driver, save_prefix="indeed_block"):
    html = driver.page_source
    url = driver.current_url
    status_hint = "unknown"
    ts = int(time.time())
    driver.save_screenshot(f"{save_prefix}_{ts}.png")
    with open(f"{save_prefix}_{ts}.html", "w", encoding="utf-8") as f:
        f.write(html)
    lowered = html.lower()
    if "captcha" in lowered or "recaptcha" in lowered:
        status_hint = "captcha"
    elif "access denied" in lowered or "blocked" in lowered or "forbidden" in lowered:
        status_hint = "forbidden"
    elif "service temporarily unavailable" in lowered or "503" in lowered:
        status_hint = "service_challenge"
    elif "please enable javascript" in lowered:
        status_hint = "js_required"
    else:
        status_hint = "unknown_or_dynamic"
    print("URL:", url)
    print("Likely block type:", status_hint)
    print("Saved:", f"{save_prefix}_{ts}.png", f"{save_prefix}_{ts}.html")
    return status_hint

jc_keywords = get_jc_collection('jobsconfirmed', 'keywords')
jc_jobs_data = get_jc_collection('jobsconfirmed', 'jobs')
jc_job_alert = get_jc_collection('jobsconfirmed', 'jobalerts')

def safe_b64decode(data: str) -> dict:
    """Decode base64 (URL-safe) JSON payload safely from Indeed."""
    if not data:
        return {}

    # Convert URL-safe to standard base64 (just in case)
    data = data.replace("-", "+").replace("_", "/")

    # Fix padding
    missing_padding = len(data) % 4
    if missing_padding:
        data += "=" * (4 - missing_padding)

    try:
        decoded_bytes = base64.b64decode(data)
        decoded_str = decoded_bytes.decode("utf-8")
        return json.loads(decoded_str)
    except (base64.binascii.Error, json.JSONDecodeError) as e:
        log.error(f"Decoding error: {e}")
        return {"raw": data}

def click_page(driver, page_number: int):
    wait = WebDriverWait(driver, 10)
    try:
        # Construct CSS selector or use XPath to match the data-testid attribute
        page_btn = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, f"a[data-testid='pagination-page-next']")
            )
        )

        # driver.execute_script("arguments[0].scrollIntoView(true);", page_btn)
        page_btn.click()
        time.sleep(3)
        log.info(f"Clicked page {page_number}")
        return driver.current_url
    except Exception as e:
        log.error(f"Could not click page {page_number}: {e}")
        return ''

def parse_job_payload(body: dict) -> dict:
    """Parse the Indeed job payload from autoOpenTwoPaneViewjobResponse."""
    if not body:
        return {}
    base64_str = body.get("base64EncodedJson")
    return safe_b64decode(base64_str)

jobs_data = []

def build_indeed_url(keyword, location="India", start=0):
    base_url = (
        "https://in.indeed.com/jobs?"
        f"q={keyword}"
        f"&l={location}"
        f"&sc=0%3B"
        f"&radius=25"
        f"&sort=date"
        f"&fromage=1"
        f"&from=searchOnDesktopSerp"
        f"&start={start}"
    )
    return base_url

def click_go_home(driver, timeout=10):
    """
    Click the 'Go home' anchor on Indeed block page.
    Tries several fallbacks and uses JS click if necessary.
    """
    wait = WebDriverWait(driver, timeout)
    selectors = [
        (By.CSS_SELECTOR, 'a[data-tn-element="auth-page-go-home-button-link"]'),
        (By.CSS_SELECTOR, 'a.dd-privacy-allow'),
        (By.LINK_TEXT, "Go home"),
        (By.XPATH, '//a[@data-tn-element="auth-page-go-home-button-link"]'),
        (By.XPATH, '//a[contains(@class,"dd-privacy-allow") and normalize-space()="Go home"]'),
    ]

    last_exc = None
    for by, sel in selectors:
        try:
            el = wait.until(EC.element_to_be_clickable((by, sel)))
            try:
                el.click()
                return True
            except ElementClickInterceptedException:
                driver.execute_script("arguments[0].click();", el)
                return True
        except TimeoutException as e:
            last_exc = e
            # try next selector
    # If nothing worked, raise with helpful info
    # raise TimeoutException(f"Could not find/click 'Go home' link using selectors. Last error: {last_exc}")
    return ''

def extract_job_url(redirect_url):
    # Parse the URL
    parsed_url = urlparse(redirect_url)
    
    # Extract the 'jk' parameter
    job_key = parse_qs(parsed_url.query).get('jk', [None])[0]
    
    if job_key:
        # Construct the main job URL
        return f"https://in.indeed.com/viewjob?jk={job_key}"
    else:
        return None

def collect_job_links_to_db(driver = None, keyword_id = '' ,page_number = 0, page = ''):
    if not driver:
        log.error("Driver not initialized.")
        return
    keyword = jc_keywords.find_one({'_id': keyword_id}).get('keyword', 'all')
    if not page:
        page_number = jc_keywords.find_one({'_id': keyword_id}).get('indeed_page', 0)
        page = build_indeed_url(keyword, "India", page_number)
        # set_window_topmost_by_title('user',topmost=True,timeout=5)
        driver.get(page)
        # set_window_topmost_by_title('user',topmost=False,timeout=5)
        upsert(jc_keywords, {'_id': keyword_id}, {'indeed_page': 0})
    try:
        # driver.get(page)
        wait = WebDriverWait(driver, 15)
        time.sleep(3)
        driver.execute_script("window.scrollBy(0, 500);")
        time.sleep(2)
        driver.execute_script("window.scrollBy(0, document.body.scrollHeight);")
        time.sleep(5)
        # Handle optional checkboxes
        try:
            checkbox = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "input[type='checkbox']")))
            if checkbox:
                checkbox.click()
            time.sleep(2)
            search_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit']")))
            if search_btn:
                search_btn.click()
            time.sleep(2)
        except Exception as e:
            # log.error(f"No checkbox/search button: {e}")
            pass

        # Optional return home click
        try:
            return_home = wait.until(EC.element_to_be_clickable((By.ID, "returnHome")))
            if return_home:
                return_home.click()
                time.sleep(2)
        except Exception as e:
            pass

        # selenium_cookies = driver.get_cookies()
        # cookies_dict = {c["name"]: c["value"] for c in selenium_cookies}

        # Grab initial data and decode job payload
        # initial_data = driver.execute_script("return window._initialData;")
        # job_payload = parse_job_payload(initial_data.get('autoOpenTwoPaneViewjobResponse', {}).get('body'))

        # Extract jobs from page
            count = 0
        job_cards = driver.find_elements(By.CSS_SELECTOR, "td.resultContent")
        if not job_cards:
            analyze_page(driver)
            if driver.current_url == 'https://in.indeed.com/':
                collect_job_links_to_db(driver = driver,keyword_id=keyword_id, page_number=page_number)
                return
        for card in job_cards:
            try:
                title_el = card.find_element(By.CSS_SELECTOR, "h2.jobTitle a span")
                title = title_el.get_attribute("title") or title_el.text
            except Exception:
                title = ''

            try:
                company = card.find_element(By.CSS_SELECTOR, "span[data-testid='company-name']").text
            except Exception:
                company = ''

            try:
                location = card.find_element(By.CSS_SELECTOR, "div[data-testid='text-location']").text
            except Exception:
                location = ''

            # try:
            #     job_type = card.find_element(By.CSS_SELECTOR, "ul li").text
            # except Exception:
            #     job_type = ''

            try:
                job_url = card.find_element(By.CSS_SELECTOR, "h2.jobTitle a").get_attribute("href")
            except Exception:
                job_url = ''
            try:
                metadata_block = card.find_element(By.CSS_SELECTOR, "div.jobMetaDataGroup")
                metadata_items = metadata_block.find_elements(By.CSS_SELECTOR, "li.metadata div[data-testid='attribute_snippet_testid']")
                metadata_texts = [item.text.strip() for item in metadata_items if item.text.strip()]
                metadata = " | ".join(metadata_texts) if metadata_texts else ''
            except Exception:
                metadata = ''
            job_url = extract_job_url(job_url)
            job_id = safe_insert(jc_jobs_data,{'job_link': job_url, "source":"Indeed"},{
                "job_title": title,
                "company": company,
                "location": location,
                "source": "Indeed",
                "job_link": job_url,
                "metadata": metadata
            })
            if not job_id:
                job_id = jc_jobs_data.find_one({"job_link": job_url}).get('_id')
            job_alert = safe_insert(jc_job_alert, {'job': job_id, 'keyword':keyword_id},{'job': job_id, 'keyword':keyword_id})
            if job_alert:
                count += 1
        # set_window_topmost_by_title(f'{keyword}',topmost=True,timeout=5)
        page = click_page(driver=driver, page_number=page_number)
        # set_window_topmost_by_title(f'{keyword}', topmost=False)
        number = re.search(r'start=(\d+)&', page, re.I)
        if number:
            page_number = str(int(number.group(1)))
            upsert(jc_keywords, {'_id': keyword_id}, {'indeed_page': int(page_number)})
            if driver.current_url == 'https://in.indeed.com/':
                collect_job_links_to_db(driver = driver,keyword_id=keyword_id, page_number=page_number)
                return
        else:
            # t%253D
            number = re.search(r'secure.indeed.com\/auth.*start%\d*D(\d+)%', driver.current_url, re.I)
            if number:
                page_number = str(int(number.group(1)))
                upsert(jc_keywords, {'_id': keyword_id}, {'indeed_page': int(page_number)})
                set_window_topmost_by_title(f'sign', topmost=True)
                if click_go_home(driver) == '':
                    return
                set_window_topmost_by_title(f'search', topmost=False)
                collect_job_links_to_db(driver = driver,keyword_id=keyword_id, page_number=page_number, page=page)
                return
            if driver.current_url == 'https://in.indeed.com/':
                collect_job_links_to_db(driver = driver,keyword_id=keyword_id, page_number=page_number)
                return
            page_number = 0
        if count < 10:
            log.info(f'\n\nCount was less than 10: {count}')
            return
        if page:
            upsert(jc_keywords, {'_id': keyword_id}, {'indeed_page': int(page_number)})
            log.info(f"[+] now page is {page}, page number: {page_number}")
            collect_job_links_to_db(driver = driver,keyword_id=keyword_id, page_number=page_number, page=page)
            return
    except Exception as e:
        log.error(f"Error in scraping: {e}")
    finally:
        if driver:
            driver.quit()
        else:
            return


def scrapper(driver, keyword):
    try:
        key_doc = jc_keywords.find_one({"keyword": keyword})
        if not key_doc:
            raise ValueError(f"Keyword '{keyword}' not found in keywords collection. Please insert it first.")
        key_id = key_doc.get("_id")
        last_page_num = key_doc.get("indeed_page", 0)
        log.info(f"Starting job collection for keyword: {keyword} (ID: {key_id})")
        search_key = keyword.strip().split() 
        collect_job_links_to_db(driver, key_id, last_page_num)
    except Exception as e:
        log.error(f"Error in scrapper: {e}")


def callback(ch, method, properties, body):
    """
    Consumer callback function to process messages from RabbitMQ queue.
    """
    global driver
    driver, options = create_driver(headless=False)
    try:
        # Decode body and load JSON message
        message = json.loads(body.decode("utf-8"))
        keywords = message.get("keyword", "")
        log.info(f" [x] Received: {message}")
        # Call your scraper or processing function
        scrapper(driver, keywords)
        # Acknowledge successful processing
        log.info(" [✔] Done processing message.")
        ch.basic_ack(delivery_tag=method.delivery_tag)
        return True

    except Exception as e:
        log.error(f"Error processing message: {e}")

        # Negative acknowledge → message will go back to queue
        # (set requeue=False if you don’t want to retry)
        driver.quit()
        if ch and method:
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
        return False


# testing
# keyword = input("Enter the keyword: ")
# if not keyword:
#     safe_insert(jc_keywords, {'keyword': ''},{'keyword': ''})
# else:
#     safe_insert(jc_keywords, {'keyword': keyword},{'keyword': keyword})
# data = {"keyword": keyword}
# json_string = json.dumps(data)
# body = json_string.encode('utf-8')
# callback(body=body, ch=None, method=None, properties=None)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run RabbitMQ Indeed scraper consumer")
    parser.add_argument("--session-id", type=str, default="1", help="Indeed Consumer session ID")
    args = parser.parse_args()
    # driver, options = create_driver(session_id=args.session_id, headless=False)
    args = parser.parse_args()
    try:
        consume_from_queue("indeed_scraper_queue", callback=callback)
    finally:
        pass
