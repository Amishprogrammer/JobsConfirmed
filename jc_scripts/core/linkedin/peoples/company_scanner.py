"""
LinkedIn Company Scanner - Integrated with rabbitmq.Consumer
=============================================================

Usage:
    consumer = rabbitmq.Consumer("companies_queue", process_company_message)
    consumer.run()

This replaces the old queue_helpers.py approach with the new rabbitmq.Consumer pattern.
"""

import os
import json
import time
from datetime import datetime, timedelta
from typing import Optional
import gc

# Selenium imports
import undetected_chromedriver as uc
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By
from selenium.common.exceptions import (
    TimeoutException,
    StaleElementReferenceException,
    NoSuchElementException,
    WebDriverException
)

# Project imports
from jc_scripts.core.logger import log
from jc_scripts.core.db import get_jc_collection, upsert
from jc_scripts.core.linkedin.helpers.humanize_helpers import (
    human_sleep,
    take_long_break,
    random_browsing_action,
    human_scroll
)
from jc_scripts.core.linkedin.helpers.browser_helpers import (
    save_screenshot_on_error,
    create_driver,
    use_cookies_or_login,
    collect_profiles_exhaustive
)
from jc_scripts.core.linkedin.helpers.queue_helpers import queue_message_for_updation ,RabbitPublisher
from jc_scripts.core.linkedin.helpers.account_aging import click_like_button_contains
from jc_scripts.core.global_helpers.mailers import (
    send_email,
    send_web_push_notification
)

# Import the new rabbitmq Consumer
from jc_scripts.core.rabbitmq import Consumer

# ========================
# Database Collections
# ========================
jc_company = get_jc_collection("jobsconfirmed", "companies")
jc_admin_profiles = get_jc_collection("jobsconfirmed", "admin_profiles")
jc_consumer_logs = get_jc_collection("jobsconfirmed", "consumer_logs")

# ========================
# Configuration
# ========================
ADMIN_EMAIL = "amishsingh1210@gmail.com"
ACCOUNT_COOLDOWN_HOURS = 8

# ========================
# Utility Functions
# ========================

def log_activity(company_name: str, profiles_count: int, status: str,
                error_msg: Optional[str] = None):
    """Log consumer activity to database."""
    try:
        log_entry = {
            "timestamp": datetime.utcnow(),
            "company_name": company_name,
            "profiles_count": profiles_count,
            "status": status,
            "error": error_msg,
            "createdAt": datetime.utcnow()
        }
        jc_consumer_logs.insert_one(log_entry)
        log.info(f"✅ Activity logged: {company_name} - {status}")
    except Exception as e:
        log.error(f"Failed to log activity: {e}")


def send_alert_email(company_name: str, profiles_count: int,
                    error_occurred: bool = False, error_msg: Optional[str] = None):
    """Send email alert on completion or failure."""
    try:
        if error_occurred:
            subject = f"❌ FAILED - Company Scanning: {company_name}"
            html_message = f"""
            ❌ Company Scanning Failed\n
                Company: {company_name}\n
                Error: {error_msg or 'Unknown error'}\n
                Profiles Queued Before Failure: {profiles_count}\n
                Timestamp: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}\n
            """
            icon = "❌"
        else:
            subject = f"✅ SUCCESS - Company Scanning: {company_name}"
            html_message = f"""
            ✅ Company Scanning Completed Successfully\n
                    Company: {company_name}\n
                    Profiles Queued: {profiles_count}\n
                    Status: Ready for profile scanning\n
                    Timestamp: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}\n
                    LinkedIn Company Scanner - Auto-generated alert\n
            """
            icon = "✅"

        # Send email
        send_email(
            to_emails=[ADMIN_EMAIL],
            subject=subject,
            message=html_message
        )

        # # Send push notification
        # send_web_push_notification(
        #     payload=json.dumps({
        #         "title": f"{icon} Company Scanner Alert",
        #         "body": f"{company_name}: {profiles_count} profiles" if not error_occurred else f"{company_name}: Failed - {error_msg[:50] if error_msg else 'Unknown'}"
        #     })
        # )

        log.info(f"✅ Alert email sent for {company_name}")

    except Exception as e:
        log.error(f"❌ Failed to send alert email: {e}")


def get_available_admin_profile(collection, acc_type):
    """
    Finds one admin profile that hasn't been used in the last 8 hours.
    Returns the profile document or None.
    """
    eight_hours_ago = datetime.utcnow() - timedelta(hours=ACCOUNT_COOLDOWN_HOURS)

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
                    {"status": {"$ne": "INACTIVE"}},
                    {"status": {"$exists": False}},
                ]
            },
            # {
            #     "$or": [
            #         {"usage_type": {"$ne": acc_type}},
            #         {"usage_type": {"$exists": False}},
            #     ]
            # }
        ]
    }

    profile = collection.find_one(query, sort=[('last_used', 1)])

    if not profile:
        return None

    profile_name = profile.get('profile', 'Unknown')
    log.info(f"✅ Selected admin account: {profile_name}")

    # Mark as inactive immediately
    upsert(collection, {'profile': profile_name}, {'status': 'INACTIVE'})

    return profile


def mark_profile_as_used(session_id: str, acc_type: str = 'company'):
    """Mark profile as used."""
    try:
        upsert(
            jc_admin_profiles,
            {'profile': session_id},
            {
                'last_used': datetime.utcnow(),
                'updatedAt': datetime.utcnow(),
                'usage_type': acc_type,
                'status': 'ACTIVE'
            }
        )
        log.info(f"✅ Profile {session_id} marked as used")
    except Exception as e:
        log.error(f"Failed to mark profile as used: {e}")


# ========================
# CONSUMER MESSAGE HANDLER
# ========================

def process_company_message(body, **kwargs):
    """
    Main message handler for company scanning.
    
    Called by rabbitmq.Consumer for each message.
    Returns True to ACK, False to NACK.
    """
    driver = None
    company_name = None
    session_id = None
    profiles_published = 0
    error_msg = None

    try:
        log.info("===== START PROCESSING =====")

        # ==========================================
        # Step 1: Decode message
        # ==========================================
        try:
            if isinstance(body, bytes):
                message = body.decode("utf-8")
            else:
                message = str(body)

            try:
                data = json.loads(message)
                company_name = data.get("url", message)
            except:
                company_name = message
        except Exception as e:
            log.error(f"Failed to decode message: {e}")
            company_name = "unknown"
            return True  # ACK invalid messages to prevent requeue

        company_name = company_name.strip().replace('"', '').replace("'", '')
        log.info(f"Processing company: {company_name}")

        # ==========================================
        # Step 2: Get available admin profile
        # ==========================================
        profile = get_available_admin_profile(jc_admin_profiles, 'company')

        while not profile:
            profile = get_available_admin_profile(jc_admin_profiles, 'company')
            time.sleep(60)

        session_id = profile.get('profile', '')
        log.info(f"✅ Got account: {session_id}")

        # ==========================================
        # Step 3: Send account usage email
        # ==========================================
        try:
            send_email(
                to_emails=[ADMIN_EMAIL],
                subject="🔄 Account In Use - Company Scanner",
                message=f"""
                Account Selected for Scanning\n
                Company: {company_name}\n
                Account: {session_id}\n
                Started: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}\n
                This is an automated notification from Company Scanner\n
                """
            )
            log.info(f"✅ Account usage email sent")
        except Exception as e:
            log.warning(f"Failed to send account email: {e}")

        # ==========================================
        # Step 4: Initialize browser
        # ==========================================
        log.info(f"Initializing browser...")
        driver, options = create_driver(session_id=session_id, headless=True)
        use_cookies_or_login(driver, session_id, options)
        mark_profile_as_used(session_id, 'company')
        log.info(f"✅ Browser ready")

        # ==========================================
        # Step 5: Collect profiles
        # ==========================================
        log.info(f"Collecting profiles from {company_name}...")
        profiles = collect_profiles_exhaustive(driver, company_name)
        log.info(f"✅ Collected {len(profiles)} profiles")

        # ==========================================
        # Step 6: Get company ID and publish profiles
        # ==========================================
        company_record = jc_company.find_one(
            {"company_link": company_name},
            {"_id": 1}
        )

        if not company_record:
            error_msg = f"Company not found in database: {company_name}"
            log.error(f"{error_msg}")
            raise Exception(error_msg)

        company_id = str(company_record.get('_id', ''))
        log.info(f"Publishing {len(profiles)} profiles...")

        for idx, profile_url in enumerate(profiles, 1):
            try:
                msg = {
                    "company": company_id,
                    "profile_url": profile_url
                }
                # Use rabbitmq publisher or your existing publish function
                publisher = RabbitPublisher()
                publisher.queue_message(
                    queue_name="profiles_queue",
                    message=msg,
                    json_dumps=True
                )
                profiles_published += 1
                time.sleep(0.2)
            except Exception as e:
                log.error(f"Failed to publish profile {idx}: {e}")
                continue

        log.info(f"✅ Published {profiles_published}/{len(profiles)} profiles")

        # ==========================================
        # Step 7: Log and send completion email
        # ==========================================
        log_activity(company_name, profiles_published, 'SUCCESS')
        send_alert_email(company_name, profiles_published, error_occurred=False)

        log.info(f"===== COMPLETED SUCCESSFULLY =====")
        return True  # ACK

    except Exception as e:
        error_msg = str(e)
        log.error(f"❌ ERROR: {error_msg}")
        log.error(f"Exception type: {type(e).__name__}")

        log_activity(company_name or "unknown", profiles_published, 'FAILED', error_msg)
        send_alert_email(
            company_name or "unknown",
            profiles_published,
            error_occurred=True,
            error_msg=error_msg
        )

        log.error(f"===== FAILED =====")
        return False  # NACK to requeue

    finally:
        if driver:
            try:
                driver.quit()
                log.info(f"✅ Browser closed")
            except Exception as e:
                log.error(f"Error closing browser: {e}")
            gc.collect()

# ========================
# Main Entry Point
# ========================

if __name__ == "__main__":
    log.info("=" * 80)
    log.info("Starting LinkedIn Company Scanner - With rabbitmq.Consumer")
    log.info("=" * 80)
    log.info(f"Admin Email: {ADMIN_EMAIL}")
    log.info(f"Account Cooldown: {ACCOUNT_COOLDOWN_HOURS} hours")
    log.info(f"Queue: companies_queue")
    log.info(f"Pattern: consumer = Consumer(queue_name, function)")
    log.info("=" * 80)

    try:
        # Create consumer with manual_ack_nack=True for explicit control
        # Return value: True = ACK, False = NACK (will requeue)
        consumer = Consumer(
            queue_name="companies_queue",
            callable=process_company_message,
            # auto_ack=False,        # ✅ Don't auto-ACK
            # manual_ack_nack=True,  # Manual control of ack/nack
            prefetch=1,            # Process one message at a time
            durable=True,
            heartbeat=90,
            local_args={}
        )

        # Run the consumer
        consumer.run()

    except KeyboardInterrupt:
        log.info("Consumer interrupted by user")
    except Exception as e:
        log.error(f"Fatal error: {e}")
        raise