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
jc_company = get_jc_collection("jobsconfirmed", "companies")
jc_admin_profiles = get_jc_collection("jobsconfirmed", "admin_profiles")
# --- Configuration ---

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
            {
                "$or": [
                    {"usage_type": {"$ne": acc_type}},
                    {"usage_type": {"$exists": False}},
                ]
            },
            {
                "$or": [
                    {"status": {"$ne": "INACTIVE"}},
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

# --- Main Consumer Loops (REVISED) ---
def handle_company(ch, method, properties, body):
    driver = None
    published_today = 0
    try:
        profile = get_available_admin_profile(jc_admin_profiles, 'company')
        while not profile:
            log.info("No accounts available to use now (must wait 8 hours). Pausing.")
            time.sleep(60) # Wait 10 minutes and try again
            profile = get_available_admin_profile(jc_admin_profiles,'company')
        if profile:
            send_email(to_emails=["amishsingh1210@gmail.com"], subject="Currect account in use", message=f"The account currently in use is {profile} for company scanning")
            send_web_push_notification(payload= json.dumps({
                    "title": "Company Scanner",
                    "body": f"Currect account in use: {profile}"
                }))
        session_id = profile.get('profile', '')
        log.info(f"Starting new COMPANY session with profile ID: {session_id}")
        driver, options = create_driver(session_id=session_id, headless=True)
        use_cookies_or_login(driver, session_id, options)
        # --- 3. Mark Profile as Used (Crucial for 8-hour cooldown) ---
        upsert(jc_admin_profiles, {'profile': session_id}, {'last_used': datetime.utcnow(), 'updatedAt': datetime.utcnow(), 'usage_type': 'company', 'status':'ACTIVE'})
        # Decode message
        message = body.decode("utf-8")
        try:
            data = json.loads(message)
            company_name = data.get("url", message)
        except Exception as e:
            company_name = message
        company_name = company_name.strip().replace('"', '').replace("'", '')
        log.info(f"Collecting profiles for: {company_name}")
        # Use the scraper's driver
        profiles = collect_profiles_exhaustive(driver, company_name)
        log.info(f"Collected {len(profiles)} profiles for {company_name}")
        company_id = jc_company.find_one({"company_link": company_name}, {"_id": 1})
        if company_id:
            for p_url in profiles:
                msg = {"company": str(company_id.get('_id')), "profile_url": p_url}
                publish_to_queue("profiles_queue", msg)
                published_today += 1
                time.sleep(0.2) # Small delay to avoid flooding
            log.warning(f"Done publishing {published_today} profiles for {company_name}.")
            driver.quit()
        else:
            log.error(f"Could not find company_id for {company_name}. Skipping profile publishing.")
            driver.quit()
        # ✅ Acknowledge message after success
        ch.basic_ack(delivery_tag=method.delivery_tag)
        # Signal outer loop to stop this session, forcing a rotation
    except Exception as e:
        if driver:
            driver.quit()
        log.error(f"Error handling company message: {e}")
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

if __name__ == "__main__":
    consume_from_queue("companies_queue", callback=handle_company)