import json
from jc_scripts.core.logger import log
import argparse
from datetime import datetime
from zoneinfo import ZoneInfo
import pickle
from jc_scripts.core.db import get_jc_collection, safe_insert, check_duplicate
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException
from jc_scripts.core.linkedin.helpers.queue_helpers import consume_from_queue
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.linkedin.helpers.browser_helpers import scroll_and_click_jobs, create_driver, use_cookies_or_login
from jc_scripts.core import LINKEDIN_MAIL, LINKEDIN_PASSWORD

job_alerts = get_jc_collection('jobsconfirmed','jobs_alerts')

profile = 2

driver = None
options = None

def collect_job_links_to_file(driver, key, latest, under10, experience, ease):
    latest_flag = ''
    under_10 = ''
    ease_apply = ''
    if latest:
        latest_flag = 'f_TPR=r1800&'
    if under10:
        under_10 = 'f_EA=true&'
    if ease:
        ease_apply = 'f_AL=true&'
    if experience:
        experience_flag = 'f_E=1%2C2&'
    search_url = f"https://www.linkedin.com/jobs/search-results/?{experience_flag}{latest_flag}{under_10}{ease_apply}keywords={'%20'.join(key)}&origin=JOB_SEARCH_PAGE_JOB_FILTER"
    driver.get(search_url)
    if "session_redirect" in driver.current_url:
        button = driver.find_element(By.XPATH, "//button[contains(@aria-label, 'Login as')]")
        button.click()
        log.info("[✔] Logged in successfully after session redirect.")
        pickle.dump(driver.get_cookies(), open(f"jc_scripts\cookies\linkedin_cookies{profile}.pkl", "wb"))
        human_sleep(3, 5)
    driver.get(search_url)
    human_sleep(5, 8)
    count = 0
    while True:
        print(f"\n[+] Starting new results page...{count}")
        page_new_jobs = 0
        for _ in range(1):
            scroll_and_click_jobs(driver, iterations=5, delay=(1, 3))
            human_sleep()
            job_cards = driver.find_elements(By.XPATH, "//div[@data-job-id]")
            new_jobs_found = 0
            print("[+] Number of job_cards",len(job_cards))
            for card in job_cards:
                try:
                    job_id = card.get_attribute("data-job-id")
                    clean_link = f"https://www.linkedin.com/jobs/view/{job_id}"
                    try:
                        title_el = card.find_element(
                            By.XPATH,
                            ".//div[contains(@class,'artdeco-entity-lockup__title') or contains(@class,'job-card-job-posting-card-wrapper__title')]"
                        )
                        try:
                            hidden_text = title_el.find_element(By.CSS_SELECTOR, ".visually-hidden").text.strip()
                            title = hidden_text if hidden_text else title_el.text.strip()
                        except:
                            title = title_el.text.strip()
                    except:
                        title = "N/A"
                    try:
                        company = card.find_element(By.CSS_SELECTOR, ".artdeco-entity-lockup__subtitle").text.strip()
                    except:
                        company = "N/A"
                    try:
                        location = card.find_element(By.CSS_SELECTOR, ".artdeco-entity-lockup__caption").text.strip()
                    except:
                        location = "N/A"
                    try:
                        time = card.find_element(By.CSS_SELECTOR, "time").get_attribute("datetime").strip()
                        time = datetime.fromisoformat(time)
                    except:
                        time = datetime.now(tz=ZoneInfo("Asia/Kolkata"))
                    query = {"job_id": job_id}
                    if job_id and not check_duplicate(job_alerts, query):
                        job_data = {
                            "job_id": job_id,
                            "job_title": title,
                            "company": company,
                            "location": location,
                            "job_link": clean_link,
                            "date_posted": time
                        }
                        log.info(f"New job found: {job_data}")
                        if safe_insert(job_alerts,query, job_data):
                            log.info(f"Job {job_id} inserted into DB.")
                            new_jobs_found += 1
                        else:
                            log.info(f"Duplicate job {job_id} found. Skipping insertion.")
                        count += 1
                except Exception as e:
                    print(f"[-] Error parsing job: {e}")
            page_new_jobs += new_jobs_found
            print(f"[✔] Found {new_jobs_found} new jobs this page.")

        try:
            next_button = driver.find_element(By.XPATH, "//button[@aria-label='View next page']")
            if next_button.is_displayed() and next_button.is_enabled():
                print("[+] Clicking 'Next page'...")
                next_button.click()
                human_sleep(4, 7)
            else:
                print("[-] 'Next page' button not clickable. Ending scrape.")
                break
        except NoSuchElementException:
            print("[-] No 'Next page' button found. Ending scrape.")
            break
    log.info(f"Scraping completed. Total new jobs found: {count}")


def scrapper(driver, keyword,  latest, under10, experience, ease):
    try:
        keyword = keyword.split(',')
        for key in keyword:
            log.info(f"Starting job collection for keyword: {key}")
            search_key = key.split()
            collect_job_links_to_file(driver, search_key, latest, under10, experience, ease)
    finally:
        driver.quit()


# https://www.linkedin.com/jobs/search/?currentJobId=4303586078&origin=CLASSIC_SEARCH_MODE_FROM_SEMANTIC

# https://www.linkedin.com/jobs/search/?currentJobId=4272491692&f_E=1%2C2&origin=JOB_SEARCH_PAGE_JOB_FILTER

def callback(ch, method, properties, body):
    """
    ch          -> Channel object (used for ACK, NACK, publishing)
    method      -> Delivery info (exchange, routing key, delivery_tag, etc.)
    properties  -> Message metadata (headers, priority, correlation_id, etc.)
    body        -> Actual message payload (bytes)
    """
    global driver
    try:
        message = json.loads(body.decode("utf-8"))
        keywords = message.get("keywords", "")
        latest = message.get("latest", False)
        under10 = message.get("under10", False)
        experience = message.get("experience", True)
        ease = message.get("ease", False)
        log.info(f" [x] Received: {message}")
        scrapper(driver, keywords, latest, under10, experience, ease)
    except Exception as e:
        log.error(f"Error processing message: {e}")
# driver, options = create_driver(session_id=profile, headless=True)
# use_cookies_or_login(driver, LINKEDIN_MAIL, LINKEDIN_PASSWORD, profile, options)
# callback(body=b'{"keywords": "python developer", "latest": true, "under10": false, "experience": true, "ease": false}', ch=None, method=None, properties=None)
if __name__ == "__main__":
    log.basicConfig(level=log.INFO)
    parser = argparse.ArgumentParser(description="Run RabbitMQ LinkedIn scraper consumer")
    parser.add_argument("--queue", type=str, default="scraper_queue", help="RabbitMQ queue name")
    parser.add_argument("--rabbitmq-url", type=str, default="amqp://guest:guest@localhost:5672/", help="RabbitMQ connection URL")
    parser.add_argument("--session-id", type=str, default="1", help="LinkedIn profile/session ID")
    args = parser.parse_args()
    driver, options = create_driver(session_id=args.session_id, headless=True)
    use_cookies_or_login(driver, LINKEDIN_MAIL, LINKEDIN_PASSWORD, args.session_id, options)
    log.info("Driver ready and logged in, waiting for jobs...")
    args = parser.parse_args()
    try:
        consume_from_queue(queue_name=args.queue, rabbitmq_url=args.rabbitmq_url, callback=callback)
    finally:
        driver.quit()