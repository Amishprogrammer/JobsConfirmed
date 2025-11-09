import os
import json
import random
import pytz
import re
from bson import ObjectId
import argparse
from datetime import datetime, timedelta
import time
import undetected_chromedriver as uc
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By
from jc_scripts.core.logger import log
from jc_scripts.core.db import get_jc_collection, upsert
from jc_scripts.core.linkedin.helpers.queue_helpers import consume_from_queue, publish_to_queue
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep, take_long_break, random_browsing_action, human_scroll
from jc_scripts.core.linkedin.helpers.browser_helpers import save_screenshot_on_error, create_driver, use_cookies_or_login, collect_profiles_exhaustive
from jc_scripts.core.linkedin.helpers.account_aging import click_like_button_contains
from jc_scripts.core.global_helpers.mailers import send_email, send_web_push_notification
# --- Database Connection ---
jc_profiles = get_jc_collection("jobsconfirmed", "profiles")
jc_admin_profiles = get_jc_collection("jobsconfirmed", "admin_profiles")
# --- Configuration ---
DAILY_PROCESS_LIMIT = random.randint(180, 250)
KEYWORDS = [
    "referral", "recommendation", "recommend someone", "refer", "refer a candidate",
    "ping me", "ask for referral", "reach out", "contact me", "get in touch", "message me", "email me",
    "resume", " cv ", "portfolio", "projects", "work samples",
    # Regex patterns
    r"[a-zA-Z0-9\._%+-]+@[a-zA-Z0-9\.-]+\.[a-zA-Z]{2,}",  # email
    r"\+?\d[\d\s\.\-]{7,}\d"  # phone
]

def get_available_admin_profile(collection, acc_type):
    """
    Finds one admin profile that hasn't been used in the last 8 hours.
    Returns the profile document or None.
    """
    eight_hours_ago = datetime.utcnow() - timedelta(hours=8)

    query = {
        "status": "ACTIVE",
        "profile": {"$exists": True, "$ne": ""},
        "$and": [
            {
                "$or": [
                    {"last_used": {"$lt": eight_hours_ago}},
                    {"last_used": {"$exists": False}},
                ]
            },
            # {
            #     "$or": [
            #         {"usage_type": {"$ne": acc_type}},
            #         {"usage_type": {"$exists": False}},
            #     ]
            # }
            {
                "$or": [
                    {"status": {"$ne": 'INACTIVE'}},
                    {"status": {"$exists": False}},
                ]
            }
        ]
    }

    profile = collection.find_one(query, sort=[('last_used', 1)])

    if not profile:
        # print("⚠️ No admin account available (all used within 8h or inactive).")
        return None

    print(f"✅ Selected admin account: {profile.get('profile', 'Unknown')}")
    upsert(collection, {'profile':profile.get('profile')},{'status':'INACTIVE'})
    return profile

def contains_keyword(text, keywords=KEYWORDS):
    text = text.lower()
    for kw in keywords:
        # Detect if it's a regex pattern
        if any(ch in kw for ch in ".+*?[]()\\|@"):
            if re.search(kw, text, flags=re.IGNORECASE):
                return True
        else:
            if re.search(rf"\b{re.escape(kw)}\b", text):
                return True
    return False

def _get_processed_today_count(self):
    """Counts profiles processed today from the database."""
    # Note: Using 'datetime.datetime' here is redundant, assuming the import 'from datetime import datetime' is correct
    today_utc = datetime.utcnow().date()
    start_of_day = datetime(today_utc.year, today_utc.month, today_utc.day, tzinfo=pytz.UTC)
    # Convert to IST for query, assuming 'updatedAt' is stored in IST
    ist = pytz.timezone('Asia/Kolkata')
    start_of_day_ist = start_of_day.astimezone(ist)
    # NOTE: Your original code had a bug here (using datetime.datetime.utcnow().date())
    # and then returned 0. I'm keeping the original return of 0 to avoid DB side effects.
    # query = {"updatedAt": {"$gte": start_of_day_ist}}
    # return self.jc_profiles.count_documents(query)
    return 0
def find_resume_on_profile(driver, profile_url):
    # ... (Contents of this method are unchanged)
    """Checks a profile's recent activity for resume-related keywords."""
    try:
        driver.get(f"{profile_url}/recent-activity/all/")
        human_sleep()
        try:
            # Scroll a few times to load initial posts
            for _ in range(3):
                human_scroll(driver, steps=2)
                human_sleep(1, 2)
                if random.randint(0, 1):
                    click_like_button_contains(driver)
                # Try to click 'Show more results' if available, but don't fail
                try:
                    show_more_button = WebDriverWait(driver, 3).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[span[text()='Show more results']]"))
                    )
                    driver.execute_script("arguments[0].click();", show_more_button)
                    log.info("Clicked 'Show more results'...")
                    human_sleep(3, 5) # Wait for XHR
                except:
                    pass # Button not found, just continue
        except Exception as scroll_e:
            log.warning(f"Error during scrolling/clicking 'show more': {scroll_e}")
            pass # Continue to text extraction even if scrolling fails
        # Final scroll to be sure
        human_scroll(driver, steps=3)
        page_text = driver.find_element(By.TAG_NAME, "main").text
        if not page_text.strip():
            page_text = driver.find_element(By.TAG_NAME, "body").text
        return contains_keyword(page_text.lower())
    except Exception as e:
        log.error(f"Error checking profile {profile_url}: {e}")
        save_screenshot_on_error(driver, "find_resume_error")
        return False

driver = None
processed_today = 0
profile = None
def handle_profile(ch, method, properties, body):
    global driver, processed_today, profile, DAILY_PROCESS_LIMIT
    try:
        if not profile:
            profile =  get_available_admin_profile(jc_admin_profiles,'profile')
            log.info("No accounts available to use now (must wait 8 hours). Pausing.")
            time.sleep(120)
            if profile:
                send_email(to_emails=["amishsingh1210@gmail.com"], subject="Currect account in use", message=f"The account currently in use is {profile} for profile scanning")
                send_web_push_notification(payload= json.dumps({
                    "title": "People Scanner",
                    "body": f"Currect account in use: {profile}"
                }))
        if not profile:
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
            return
        session_id = profile.get('profile', '')
        if not session_id:
            log.error("Found profile with no session_id. Skipping.")
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
            return
        if not driver:
            driver, options = create_driver(session_id=session_id, headless=True)
            use_cookies_or_login(driver, session_id, options)
        upsert(jc_admin_profiles, {'profile': session_id}, {'last_used': datetime.utcnow(), 'updatedAt': datetime.utcnow(), 'usage_type': 'profile', 'status':'ACTIVE'})
        """Callback to process one profile message."""
        try:
            if processed_today >= DAILY_PROCESS_LIMIT:
                log.warning(f"PROFILE Daily limit ({DAILY_PROCESS_LIMIT}) reached. Stopping consumer.")
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
                DAILY_PROCESS_LIMIT = random.randint(170, 230)
                processed_today = 0
                driver.quit()
                driver = None
                profile = None
                return
            try:
                msg = json.loads(body.decode("utf-8"))
            except json.JSONDecodeError:
                msg = {"profile_url": body.decode("utf-8")}
            profile_url = msg.get("profile_url")
            company = msg.get("company", None)
            if not profile_url:
                log.warning(f"Skipping message with no profile_url: {msg}")
                ch.basic_ack(delivery_tag=method.delivery_tag)
                return True
            log.info(f"Processing profile: {profile_url} ({processed_today + 1}/{DAILY_PROCESS_LIMIT})")
            random_browsing_action(driver)
            name = profile_url.strip("/").split("/")[-1]
            resume_found = find_resume_on_profile(driver, profile_url)
            data = {
                "name": name,
                "link": profile_url,
                "resume_found": resume_found,
                "company": ObjectId(company) if company else None,
                "updatedAt": datetime.now(pytz.timezone('Asia/Kolkata')), # FIX: Use correct datetime
            }
            upsert(jc_profiles, {"link": profile_url}, data)
            log.info(f"Upserted data for {name}: Resume found: {resume_found}")
            processed_today += 1
            human_sleep(10, 20)
            # --- 4. Acknowledge ---
            ch.basic_ack(delivery_tag=method.delivery_tag)
            # --- 5. Check Limit Again (after increment) ---
            if processed_today >= DAILY_PROCESS_LIMIT:
                log.warning(f"PROFILE Daily limit ({DAILY_PROCESS_LIMIT}) hit after processing. Stopping.")
                DAILY_PROCESS_LIMIT = random.randint(170, 250)
                processed_today = 0
                driver.quit()
                driver = None
                profile = None
        except Exception as e:
            log.error(f"Error in profile consumer: {e}")
            driver.quit()
            driver = None
            profile = None
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
            return
    except Exception as e:
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
        return

if __name__ == "__main__":
    consume_from_queue("profiles_queue", callback=handle_profile)