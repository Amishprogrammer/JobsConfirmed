import os
import json
import random
import argparse
import datetime, time
from selenium.webdriver.common.by import By
from jc_scripts.core.logger import log
from jc_scripts.core.db import get_jc_collection, upsert
from jc_scripts.core.linkedin.helpers.queue_helpers import consume_from_queue, publish_to_queue
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep, take_long_break, random_browsing_action, human_scroll
from jc_scripts.core.linkedin.helpers.browser_helpers import save_screenshot_on_error, create_driver, use_cookies_or_login, collect_profiles_exhaustive
from jc_scripts.core import LINKEDIN_MAIL, LINKEDIN_PASSWORD

# --- Config ---
DAILY_PROCESS_LIMIT = 200
PROCESS_BATCH_SIZE_MIN = 20
PROCESS_BATCH_SIZE_MAX = 30
KEYWORDS = ["resume", " cv ", "portfolio", "referral", ".com"]

# Mongo collection
jc_profiles = get_jc_collection("jobsconfirmed", "profiles")

# --- Helpers ---
def find_resume_on_profile(driver, profile_url, keywords):
    """Check if a profile has resume-related content in posts or images."""
    driver.get(f"{profile_url}/recent-activity/all/")
    human_sleep()
    human_scroll(driver, iterations=3, delay=(1, 2))
    page_text = driver.find_element(By.TAG_NAME, "body").text.lower()
    return any(kw.lower() in page_text for kw in keywords)


# --- Consumers ---
def company_consumer(session_id):
    """
    Consumes company names, collects profiles, 
    and pushes them to the profile queue.
    """
    driver = create_driver(session_id)
    try:
        use_cookies_or_login(driver, LINKEDIN_MAIL, LINKEDIN_PASSWORD, session_id)

        def handle_company(company):
            log.info(f"[COMPANY_CONSUMER] Collecting profiles for: {company}")
            profiles = collect_profiles_exhaustive(driver, company)
            log.info(f"[COMPANY_CONSUMER] Collected {len(profiles)} profiles for {company}")

            for p in profiles:
                publish_to_queue("profiles_queue", {"company": company, "profile_url": p})

        consume_from_queue("companies_queue", handle_company)

    except Exception as e:
        log.error(f"[COMPANY_CONSUMER] Fatal error: {e}")
        save_screenshot_on_error(driver, "company_consumer_error")
    finally:
        driver.quit()


def profile_consumer(session_id):
    """
    Consumes profiles from the queue and processes them.
    """
    driver = create_driver(session_id)
    processed_today = 0

    try:
        use_cookies_or_login(driver, LINKEDIN_MAIL, LINKEDIN_PASSWORD, session_id)

        def handle_profile(msg):
            nonlocal processed_today
            if processed_today >= DAILY_PROCESS_LIMIT:
                log.warning("[PROFILE_CONSUMER] Daily limit reached. Skipping.")
                return

            company = msg["company"]
            profile_url = msg["profile_url"]

            log.info(f"[PROFILE_CONSUMER] Processing profile: {profile_url}")
            random_browsing_action(driver)

            name = profile_url.split("/")[-1]
            resume_found = find_resume_on_profile(driver, profile_url, KEYWORDS)
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

            data = {
                "name": name,
                "link": profile_url,
                "resume_found": resume_found,
                "company": company,
                "updatedAt": timestamp,
            }

            upsert(jc_profiles, {"link": profile_url}, data)
            log.info(data)

            processed_today += 1
            human_sleep(10, 20)

        consume_from_queue("profiles_queue", handle_profile)

    except Exception as e:
        log.error(f"[PROFILE_CONSUMER] Fatal error: {e}")
        save_screenshot_on_error(driver, "profile_consumer_error")
    finally:
        driver.quit()


# --- Entrypoint ---
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LinkedIn Scraper Consumers.")
    parser.add_argument("--session-id", type=int, default=1, help="Session ID for the Chrome profile.")
    parser.add_argument("--mode", type=str, required=True, choices=["company", "profile"], help="Run company or profile consumer.")
    args = parser.parse_args()

    if args.mode == "company":
        company_consumer(args.session_id)
    elif args.mode == "profile":
        profile_consumer(args.session_id)
