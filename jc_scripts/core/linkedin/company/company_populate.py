import re
import json
from jc_scripts.core.logger import log
import argparse
from urllib.parse import urlparse
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import pickle
from jc_scripts.core.db import get_jc_collection, safe_insert, check_duplicate
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.common.exceptions import NoSuchElementException
from jc_scripts.core.linkedin.helpers.queue_helpers import consume_from_queue
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.linkedin.helpers.browser_helpers import scroll_and_click_jobs, create_driver, use_cookies_or_login
from jc_scripts.core import LINKEDIN_MAIL, LINKEDIN_PASSWORD

# --- MongoDB Collection Setup ---
company = get_jc_collection('jobsconfirmed','companies')

def extract_company_name(url: str) -> str:
    """
    Extracts a readable company name from a LinkedIn company URL.
    Example: https://www.linkedin.com/company/p-capital-partners/ -> "P. Capital Partners"
    """
    path = urlparse(url).path  # e.g. '/company/p-capital-partners/'
    slug = path.strip("/").split("/")[-1]  # 'p-capital-partners'
    
    # Replace hyphens with spaces and title-case
    name = slug.replace("-", " ").title()
    
    return name

# Test insert for keyword (kept for context, but usually happens elsewhere)
# safe_insert(keywords_collection, {"keyword": "frontend developer"}, {"keyword": "frontend developer"})
profile = 2

driver = None
options = None

def collect_companies(driver):
    """
    Scrapes job links for a given keyword, iterates over experience filters,
    and inserts a unique job alert into the database for every unique
    combination of job, keyword, and experience filter used to find it.
    """
    count = 0
    for x in "wertyuiopasdfghjklzxcvbnmq":
        search_url = f"https://www.linkedin.com/search/results/companies/?keywords={x}&origin=GLOBAL_SEARCH_HEADER&sid=_VN"
        log.info(f"Navigating to companies with name contaning {x}: {search_url}")
        driver.get(search_url)
        if "session_redirect" in driver.current_url:
            try:
                button = driver.find_element(By.XPATH, "//button[contains(@aria-label, 'Login as')]")
                button.click()
                log.info("[✔] Logged in successfully after session redirect.")
                pickle.dump(driver.get_cookies(), open(f"jc_scripts/cookies/linkedin_cookies{profile}.pkl", "wb"))
                human_sleep(3, 5)
                # Re-navigate after login
                driver.get(search_url)
            except NoSuchElementException:
                log.error("[X] Failed to find the 'Login as' button after session redirect.")
                return
        while True:
            human_sleep(1, 3)
            log.info(f"\n[+] Starting new results page... Total companies found so far: {count} (string: {x})")
            scroll_and_click_jobs(driver, company=True, iterations=5, delay=(1, 3))
            human_sleep(3, 5)
            company_cards = driver.find_elements(By.XPATH, "//a[contains(@href, 'company/')]")
            company_links = [a.get_attribute("href") for a in company_cards]
            new_company_found = 0
            log.info(f"[+] Number of company on page: {len(company_links)}")
            for link in company_links:
                try:
                    company_name = extract_company_name(link)
                    log.info(f"[+] Processing company: {company_name} ({link})")
                    if check_duplicate(company, {"company_link": link}):
                        log.info("[-] Duplicate company found in DB, skipping.")
                        continue
                    company_data = {
                        "company_name": company_name,
                        "company_link": link,
                        "source": "linkedin"
                    }
                    safe_insert(company, {"company_link": link}, company_data)
                    new_jobs_found += 1
                    count += 1
                except Exception as e:
                    log.error(f"[-] Error parsing or inserting company data: {e}")
            log.info(f"[✔] Found {new_company_found} new company on this results page.")
            try:
                next_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[@aria-label='Next' and not(@disabled)]"))
                )
                
                if next_button.get_attribute('disabled'):
                    log.info("[-] 'Next page' button is disabled. Ending scrape for this experience level.")
                    break
                    
                log.info("[+] Clicking 'Next page'...")
                next_button.click()
                human_sleep(4, 7)
            except TimeoutException:
                log.info("[-] No clickable 'Next page' button found within timeout. Ending scrape for this experience level.")
                break
            except Exception as e:
                log.error(f"[-] Error clicking 'Next page' button: {e}. Ending scrape for this experience level.")
                break
    log.info(f"Scraping completed for keyword. Total jobs processed: {count}")


def scrapper(driver):
    try:
        collect_companies(driver)
    except Exception as e:
        log.error(f"Error in scrapper: {e}")

driver, options = create_driver(session_id=profile, headless=True)
use_cookies_or_login(driver, LINKEDIN_MAIL, LINKEDIN_PASSWORD, profile, options)
scrapper(driver)
# def callback(ch, method, properties, body):
#     """
#     Consumer callback function to process messages from RabbitMQ queue.
#     """
#     global driver
#     try:
#         # Decode body and load JSON message
#         message = json.loads(body.decode("utf-8"))
#         log.info(f" [x] Received: {message}")

#         # Call your scraper or processing function
#         scrapper(driver)

#         # ✅ Acknowledge successful processing
#         log.info(" [✔] Done processing message.")
#         ch.basic_ack(delivery_tag=method.delivery_tag)
#         return True

#     except Exception as e:
#         log.error(f"Error processing message: {e}")

#         # ❌ Negative acknowledge → message will go back to queue
#         # (set requeue=False if you don’t want to retry)
#         if ch and method:
#             ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
#         return False

# # --- Initialization and Execution (for testing) ---
# # The original script had this outside the __main__ block for immediate execution:
# # driver, options = create_driver(session_id=profile, headless=True)
# # use_cookies_or_login(driver, LINKEDIN_MAIL, LINKEDIN_PASSWORD, profile, options)
# # callback(body=b'{"keyword": "frontend developer", "latest": true, "under10": false}', ch=None, method=None, properties=None)

# if __name__ == "__main__":
#     parser = argparse.ArgumentParser(description="Run RabbitMQ LinkedIn scraper consumer")
#     parser.add_argument("--session-id", type=str, default="1", help="LinkedIn profile/session ID")
#     args = parser.parse_args()
#     driver, options = create_driver(session_id=args.session_id, headless=True)
#     use_cookies_or_login(driver, LINKEDIN_MAIL, LINKEDIN_PASSWORD, args.session_id, options)
#     log.info("Driver ready and logged in, waiting for companies...")
#     args = parser.parse_args()
#     try:
#         consume_from_queue("scraper_queue", callback=callback)
#     finally:
#         driver.quit()
