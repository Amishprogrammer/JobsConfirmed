import os
import json
import random
import re
from bson import ObjectId
import argparse
import datetime
import time
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By
from jc_scripts.core.logger import log
from jc_scripts.core.db import get_jc_collection, upsert
from jc_scripts.core.linkedin.helpers.queue_helpers import consume_from_queue, publish_to_queue
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep, take_long_break, random_browsing_action, human_scroll
from jc_scripts.core.linkedin.helpers.browser_helpers import save_screenshot_on_error, create_driver, use_cookies_or_login, collect_profiles_exhaustive
from jc_scripts.core import LINKEDIN_MAIL, LINKEDIN_PASSWORD

jc_company = get_jc_collection("jobsconfirmed", "companies")
# --- Configuration ---
DAILY_PROCESS_LIMIT = 200
KEYWORDS = [
    "referral", "recommendation", "recommend someone", "refer", "refer a candidate",
    "resume", " cv ", "portfolio", "projects", "work samples",
    r"(a-zA-Z0-9._%+-)+@(a-zA-Z0-9.-)+\.(a-zA-Z){2,}",
    r"\+?\d(\d\s.\-){7,}\d"
]

def contains_keyword(text, keywords=KEYWORDS):
    text = text.lower()
    for kw in keywords:
        # If kw looks like a regex (email), search without \b word boundaries
        if kw.startswith("(") or "@" in kw:
            if re.search(kw, text):
                return True
        else:
            if re.search(rf"\b{re.escape(kw.lower())}\b", text):
                return True
    return False
class LinkedInScraper:
    """
    A class to manage LinkedIn scraping operations, encapsulating the driver,
    database connection, and consumer logic.
    """
    def __init__(self, session_id):
        self.session_id = session_id
        self.jc_profiles = get_jc_collection("jobsconfirmed", "profiles")
        self.processed_today = self._get_processed_today_count()
        log.info(f"Already processed {self.processed_today} profiles today.")

    def _get_processed_today_count(self):
        """Counts profiles processed today from the database."""
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        # Query to find documents updated on the current day
        query = {"updatedAt": {"$regex": f"^{today}"}}
        return self.jc_profiles.count_documents(query)

    def find_resume_on_profile(self, driver, profile_url):
        """Checks a profile's recent activity for resume-related keywords."""
        try:
            driver.get(f"{profile_url}/recent-activity/all/")
            human_sleep()
            try:
                while True:
                    human_scroll(driver, steps=2)
                    show_more_button = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[span[text()='Show more results']]"))
                    )
                    driver.execute_script("arguments[0].click();", show_more_button)
                    log.info("Clicked 'Show more results'...")
                    human_sleep(3, 5) # Sleep here is okay to wait for XHR call to finish
            except:
                human_scroll(driver, steps=3)
                page_text = driver.find_element(By.TAG_NAME, "main").text
                if not page_text.strip():
                    page_text = driver.find_element(By.TAG_NAME, "body").text
                page_text = page_text.lower()
                return contains_keyword(page_text)
        except Exception as e:
            log.error(f"Error checking profile {profile_url}: {e}")
            save_screenshot_on_error(driver, "find_resume_error")
            return False

    def company_consumer(self, driver):
        """
        Consumes company names from a queue, finds employee profiles,
        and publishes them to the profiles_queue.
        """
        log.info("Starting COMPANY consumer...")
        
        def handle_company(ch, method, properties, body):
            # ch.basic_ack(delivery_tag=method.delivery_tag)
            # return True
            try:
                # Decode message
                message = body.decode("utf-8")
                # return True
                # If JSON message
                try:
                    data = json.loads(message)
                    company_name = data.get("url", message)
                except Exception as e:
                    # If plain string
                    company_name = message
                print(company_name)
                company_name = company_name.strip().replace('"','').replace("'",'')
                log.info(f"Collecting profiles for: {company_name}")
                profiles = collect_profiles_exhaustive(driver, company_name)
                log.info(f"Collected {len(profiles)} profiles for {company_name}")
                log.info(f"{profiles}")
                company_id = jc_company.find_one({"company_link": company_name}, {"_id": 1})
                if company_id:
                    for p_url in profiles:
                        msg = {"company": str(company_id.get('_id')), "profile_url": p_url}
                        publish_to_queue("profiles_queue", msg)
                        time.sleep(0.2)

                # ✅ Acknowledge message after success
                ch.basic_ack(delivery_tag=method.delivery_tag)
                return True


            except Exception as e:
                log.error(f"Error handling company message: {e}")
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
                return False

        consume_from_queue("companies_queue", callback=handle_company)

    def profile_consumer(self, driver):
        """
        Consumes profiles from a queue, checks for resume keywords,
        and saves the data to MongoDB.
        """
        log.info("Starting PROFILE consumer...")

        def handle_profile(ch, method, properties, body):
            # ch.basic_ack(delivery_tag=method.delivery_tag)
            # return True
            try:
                # Convert body to dict
                try:
                    msg = json.loads(body.decode("utf-8"))
                except json.JSONDecodeError:
                    msg = {"profile_url": body.decode("utf-8")}

                # Use self.processed_today to check the daily limit
                if self.processed_today >= DAILY_PROCESS_LIMIT:
                    log.warning("Daily limit reached. Skipping further processing.")
                    # ch.basic_ack(delivery_tag=method.delivery_tag)
                    exit()
                    return

                company = msg.get("company", None)
                profile_url = msg.get("profile_url")

                if not profile_url:
                    log.warning(f"Skipping message with no profile_url: {msg}")
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                    return

                log.info(f"Processing profile: {profile_url}")
                random_browsing_action(driver)

                # Extract name from URL (simple but effective)
                name = profile_url.strip("/").split("/")[-1]
                
                resume_found = self.find_resume_on_profile(driver, profile_url)
                timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

                data = {
                    "name": name,
                    "link": profile_url,
                    "resume_found": resume_found,
                    "company": ObjectId(company),
                    "updatedAt": timestamp,
                }

                upsert(self.jc_profiles, {"link": profile_url}, data)
                log.info(f"Upserted data for {name}: Resume found: {resume_found}")
                
                self.processed_today += 1
                human_sleep(10, 20)

                # ✅ Acknowledge after success
                ch.basic_ack(delivery_tag=method.delivery_tag)
                return True

            except Exception as e:
                log.error(f"Error in profile consumer: {e}")
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
                return False

        consume_from_queue("profiles_queue", callback=handle_profile)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run LinkedIn Scraper Consumers")
    parser.add_argument("--session-id", type=str, default="1", help="A unique ID for the scraping session")
    parser.add_argument(
        "--mode", 
        type=str, 
        required=True, 
        choices=["company", "profile"], 
        help="Consumer mode: 'company' to find profiles or 'profile' to process them."
    )
    args = parser.parse_args()
    driver, options = create_driver(session_id=args.session_id, headless=True)
    use_cookies_or_login(driver, LINKEDIN_MAIL, LINKEDIN_PASSWORD, args.session_id, options)
    scraper = None
    try:
        scraper = LinkedInScraper(session_id=args.session_id)
        
        if args.mode == "company":
            scraper.company_consumer(driver)
        elif args.mode == "profile":
            scraper.profile_consumer(driver)
            
    except Exception as e:
        log.error(f"A fatal error occurred in the main execution block: {e}")
    finally:
        if scraper:
            if driver:
                driver.quit()