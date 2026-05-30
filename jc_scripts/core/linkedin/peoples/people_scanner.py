"""
LinkedIn People Profile Scanner - With Database State Management + Safe Driver Cleanup
======================================================================================

Stores state in MongoDB (not globals) so it survives:
- Consumer restarts
- Process crashes
- Multiple consumer instances

Includes safe driver cleanup to prevent WinError 6 crash.
"""

import os
import json
import random
import pytz
import re
import gc
from bson import ObjectId
from datetime import datetime, timedelta
import time
from typing import Optional

from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By

from jc_scripts.core.logger import log
from jc_scripts.core.db import get_jc_collection, upsert
from jc_scripts.core.linkedin.helpers.humanize_helpers import (
    human_sleep,
    random_browsing_action,
    human_scroll
)
from jc_scripts.core.linkedin.helpers.browser_helpers import (
    save_screenshot_on_error,
    create_driver,
    use_cookies_or_login
)
from jc_scripts.core.linkedin.helpers.account_aging import click_like_button_contains
from jc_scripts.core.global_helpers.mailers import send_email

from jc_scripts.core.rabbitmq import Consumer

# ========================
# Database Collections
# ========================
jc_profiles = get_jc_collection("jobsconfirmed", "profiles")
jc_admin_profiles = get_jc_collection("jobsconfirmed", "admin_profiles")
jc_consumer_logs = get_jc_collection("jobsconfirmed", "consumer_logs")
jc_consumer_state = get_jc_collection("jobsconfirmed", "consumer_state")

# ========================
# Configuration
# ========================
ADMIN_EMAIL = "amishsingh1210@gmail.com"
ACCOUNT_COOLDOWN_HOURS = 8
CONSUMER_NAME = "profile_scanner"

KEYWORDS = [
    "referral", "recommendation", "recommend someone", "refer", "refer a candidate",
    "ping me", "ask for referral", "reach out", "contact me", "get in touch", "message me", "email me",
    "resume", " cv ", "portfolio", "work samples",
    r"[a-zA-Z0-9\._%+-]+@[a-zA-Z0-9\.-]+\.[a-zA-Z]{2,}",
    r"\+?\d[\d\s\.\-]{7,}\d"
]

# ========================
# Global State (for current session)
# ========================
driver = None

# ========================
# Driver Management (SAFE!)
# ========================

def safe_quit_driver(driver_obj):
    """
    Safely quit driver without exceptions.
    
    Handles:
    - Already closed drivers
    - Invalid handles (WinError 6)
    - Zombie processes
    """
    if not driver_obj:
        return
    
    try:
        driver_obj.quit()
        log.info("✅ Driver closed gracefully")
    except OSError as e:
        # Handle "invalid handle" error (Windows specific - WinError 6)
        if "invalid handle" in str(e).lower() or "WinError 6" in str(e):
            log.warning(f"Driver already closed (invalid handle) - OK")
        else:
            log.error(f"OSError closing driver: {e}")
    except Exception as e:
        log.warning(f"Error closing driver: {type(e).__name__}: {e}")
    
    finally:
        # Force cleanup
        try:
            gc.collect()
            log.debug("Garbage collected")
        except:
            pass


# ========================
# State Management Functions
# ========================

def init_consumer_state():
    """Initialize consumer state in database."""
    try:
        state = jc_consumer_state.find_one({"consumer": CONSUMER_NAME})
        if not state:
            jc_consumer_state.insert_one({
                "consumer": CONSUMER_NAME,
                "processed_today": 0,
                "current_profile": None,
                "daily_limit": random.randint(40, 60),
                "updatedAt": datetime.utcnow()
            })
            log.info(f"✅ Initialized consumer state")
        else:
            log.info(f"✅ Loaded existing consumer state: processed={state.get('processed_today')}, limit={state.get('daily_limit')}")
    except Exception as e:
        log.error(f"Failed to init state: {e}")


def get_consumer_state():
    """Get current state from database."""
    try:
        state = jc_consumer_state.find_one({"consumer": CONSUMER_NAME})
        if not state:
            init_consumer_state()
            state = jc_consumer_state.find_one({"consumer": CONSUMER_NAME})
        return state
    except Exception as e:
        log.error(f"Failed to get state: {e}")
        return {}


def update_consumer_state(updates):
    """Update state in database."""
    try:
        jc_consumer_state.update_one(
            {"consumer": CONSUMER_NAME},
            {"$set": {
                **updates,
                "updatedAt": datetime.utcnow()
            }}
        )
    except Exception as e:
        log.error(f"Failed to update state: {e}")


def increment_processed_count():
    """Increment processed count."""
    try:
        jc_consumer_state.update_one(
            {"consumer": CONSUMER_NAME},
            {"$inc": {"processed_today": 1}}
        )
    except Exception as e:
        log.error(f"Failed to increment count: {e}")


def try_reserve_daily_slot():
    """Atomically reserve a slot under the daily limit.

    Returns the post-increment processed_today value if a slot was reserved,
    or None if the limit is already reached. Prevents the read-then-increment
    race that lets multiple consumers blow past the daily limit.
    """
    try:
        # Use aggregation pipeline update (Mongo 4.2+) so we can compare
        # against daily_limit in the same atomic operation.
        result = jc_consumer_state.find_one_and_update(
            {
                "consumer": CONSUMER_NAME,
                "$expr": {"$lt": ["$processed_today", "$daily_limit"]},
            },
            {"$inc": {"processed_today": 1},
             "$set": {"updatedAt": datetime.utcnow()}},
            return_document=True,
        )
        if not result:
            return None
        return result.get("processed_today")
    except Exception as e:
        log.error(f"try_reserve_daily_slot failed: {e}")
        return None


def reset_daily_state():
    """Reset daily counts ONLY if last reset was on a previous day.
    Prevents the infinite reset-on-hit loop that pushed usage past LinkedIn's safe band.
    """
    try:
        from datetime import date
        state = get_consumer_state() or {}
        last_reset = state.get("last_reset_date")
        today = date.today().isoformat()
        if last_reset == today:
            log.warning("Daily limit already hit today; refusing to reset until tomorrow")
            return False
        new_limit = random.randint(40, 60)  # Safe band under LinkedIn ~150/day ceiling
        update_consumer_state({
            "processed_today": 0,
            "current_profile": None,
            "daily_limit": new_limit,
            "last_reset_date": today,
        })
        log.warning(f"✅ Daily state reset. New limit: {new_limit}")
        return True
    except Exception as e:
        log.error(f"Failed to reset daily state: {e}")
        return False


# ========================
# Utility Functions
# ========================

def log_activity(profile_name: str, status: str, error_msg: Optional[str] = None):
    """Log consumer activity to database."""
    try:
        log_entry = {
            "timestamp": datetime.utcnow(),
            "consumer": CONSUMER_NAME,
            "profile_name": profile_name,
            "status": status,
            "error": error_msg,
            "createdAt": datetime.utcnow()
        }
        jc_consumer_logs.insert_one(log_entry)
        log.info(f"✅ Activity logged: {profile_name} - {status}")
    except Exception as e:
        log.error(f"Failed to log activity: {e}")


def send_alert_email(profile_name: str, error_occurred: bool = False, error_msg: Optional[str] = None):
    """Send email on FAILURE only. Success path is silent to avoid mailbox spam."""
    try:
        if not error_occurred:
            return
        subject = f"❌ FAILED - Profile Scanner: {profile_name}"
        message = f"Profile: {profile_name}\nError: {error_msg or 'Unknown'}\nTime: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}"
        send_email(to_emails=[ADMIN_EMAIL], subject=subject, message=message)
        log.info(f"✅ Alert email sent for {profile_name}")
    except Exception as e:
        log.error(f"Failed to send email: {e}")


def get_available_admin_profile(collection, acc_type):
    """Get available admin profile."""
    import os as _os
    pinned = _os.environ.get("JC_ADMIN_PROFILE")
    if pinned:
        profile = collection.find_one_and_update(
            {"profile": pinned, "status": {"$ne": "INACTIVE"}},
            {"$set": {"status": "INACTIVE", "updatedAt": datetime.utcnow()}},
        )
        if profile:
            log.info(f"✅ Pinned admin account (JC_ADMIN_PROFILE): {pinned} [claimed atomically]")
            return profile
        if collection.find_one({"profile": pinned}):
            log.warning(f"Pinned account {pinned} held by another consumer; waiting")
            return None
        log.error(f"JC_ADMIN_PROFILE={pinned} not found in admin_profiles")
        return None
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
            {
                "$or": [
                    {"usage_type": {"$ne": acc_type}},
                    {"usage_type": {"$exists": False}},
                ]
            }
        ]
    }

    profile = collection.find_one(query, sort=[('last_used', 1)])

    if not profile:
        return None

    profile_name = profile.get('profile', 'Unknown')
    log.info(f"✅ Selected admin account: {profile_name}")
    upsert(collection, {'profile': profile_name}, {'status': 'INACTIVE'})
    return profile


def mark_profile_as_used(session_id: str):
    """Mark profile as used. Keeps status=INACTIVE so lock stays held during browser work."""
    try:
        upsert(
            jc_admin_profiles,
            {'profile': session_id},
            {
                'last_used': datetime.utcnow(),
                'updatedAt': datetime.utcnow(),
                'usage_type': 'profile',
            }
        )
        log.info(f"✅ Profile {session_id} marked as used (lock held)")
    except Exception as e:
        log.error(f"Failed to mark profile: {e}")


def release_profile(session_id: str):
    """Release lock — set status back to ACTIVE so other consumers can grab."""
    try:
        upsert(
            jc_admin_profiles,
            {'profile': session_id},
            {'status': 'ACTIVE', 'updatedAt': datetime.utcnow()},
        )
        log.info(f"🔓 Profile {session_id} released")
    except Exception as e:
        log.error(f"Failed to release profile: {e}")


def contains_keyword(text, keywords=KEYWORDS):
    """Check if text contains any keywords."""
    text = text.lower()
    for kw in keywords:
        if any(ch in kw for ch in ".+*?[]()\\|@"):
            if re.search(kw, text, flags=re.IGNORECASE):
                return True
        else:
            if re.search(rf"\b{re.escape(kw)}\b", text):
                return True
    return False


def find_resume_on_profile(driver, profile_url):
    """Check if profile has resume/contact info."""
    try:
        driver.get(f"{profile_url}/recent-activity/all/")
        human_sleep()
        
        try:
            for _ in range(3):
                human_scroll(driver, steps=2)
                human_sleep(1, 2)
                
                if random.randint(0, 1):
                    click_like_button_contains(driver)
                
                try:
                    show_more_button = WebDriverWait(driver, 3).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[span[text()='Show more results']]"))
                    )
                    driver.execute_script("arguments[0].click();", show_more_button)  # ✅ Fixed: arguments[0] instead of arguments
                    log.info("Clicked 'Show more results'...")
                    human_sleep(3, 5)
                except:
                    pass
        except Exception as scroll_e:
            log.warning(f"Error during scrolling: {scroll_e}")
        
        human_scroll(driver, steps=3)
        
        try:
            page_text = driver.find_element(By.TAG_NAME, "main").text
        except:
            page_text = driver.find_element(By.TAG_NAME, "body").text
        
        if not page_text.strip():
            return False
        
        return contains_keyword(page_text.lower())
    
    except Exception as e:
        log.error(f"Error checking profile {profile_url}: {e}")
        save_screenshot_on_error(driver, "find_resume_error")
        return False


# ========================
# CONSUMER MESSAGE HANDLER
# ========================

def process_profile_message(body, **kwargs):
    """
    Process profile message.
    Returns True to ACK, False to NACK.
    """
    global driver
    
    profile_url = None

    try:
        log.info("===== START PROFILE PROCESSING =====")

        # Get current state from database
        state = get_consumer_state()
        processed_today = state.get("processed_today", 0)
        current_profile_id = state.get("current_profile", None)
        daily_limit = state.get("daily_limit", random.randint(40, 60))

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
                profile_url = data.get("profile_url", message)
                company_id = data.get("company", None)
            except:
                profile_url = message
                company_id = None
        except Exception as e:
            log.error(f"Failed to decode message: {e}")
            return True

        profile_url = profile_url.strip().replace('"', '').replace("'", '')
        log.info(f"Processing: {profile_url} ({processed_today + 1}/{daily_limit})")

        # ==========================================
        # Step 2: Check daily limit
        # ==========================================
        if processed_today >= daily_limit:
            log.warning(f"Daily limit ({daily_limit}) reached — stopping consumer for today to stay under LinkedIn safe band")
            # Try reset only if a calendar day has passed; otherwise stay halted.
            did_reset = reset_daily_state()
            if driver:
                safe_quit_driver(driver)
                driver = None
            if not did_reset:
                # Sleep so RabbitMQ requeue doesn't busy-loop us. Wakes naturally
                # next day; cron/systemd will respawn if process exits cleanly.
                log.warning("Sleeping 1h before next check (limit still in force)")
                time.sleep(3600)
            return False  # NACK → requeue

        # ==========================================
        # Step 3: Get admin profile
        # ==========================================
        profile = None
        
        # First, check if we have a current profile from state
        if current_profile_id:
            try:
                profile = jc_admin_profiles.find_one({"_id": ObjectId(current_profile_id)})
            except:
                profile = None
        
        # If not, get a new one
        if not profile:
            profile = get_available_admin_profile(jc_admin_profiles, 'profile')

        # Wait if necessary
        attempts = 0
        while not profile and attempts < 500:  # ~8 hours
            attempts += 1
            if attempts == 1:
                log.info("No accounts available. Waiting...")
            elif attempts % 60 == 0:
                hours = attempts / 60
                log.info(f"Still waiting... ({hours:.1f}h elapsed)")
            
            time.sleep(60)
            profile = get_available_admin_profile(jc_admin_profiles, 'profile')

        if not profile:
            log.error("No accounts after 8 hours")
            return False

        session_id = profile.get('profile', '')
        profile_id = str(profile.get('_id', ''))
        
        # Save profile to state
        update_consumer_state({"current_profile": profile_id})
        log.info(f"✅ Got account: {session_id}")

        # ==========================================
        # Step 4: Initialize browser
        # ==========================================
        if not driver:
            log.info("Initializing browser...")
            driver, options = create_driver(session_id=session_id, headless=True)
            use_cookies_or_login(driver, session_id, options)
            mark_profile_as_used(session_id)
            log.info("✅ Browser ready")

        # ==========================================
        # Step 5: Process profile
        # ==========================================
        random_browsing_action(driver)
        name = profile_url.strip("/").split("/")[-1]
        resume_found = find_resume_on_profile(driver, profile_url)

        # ==========================================
        # Step 6: Save to database
        # ==========================================
        data = {
            "name": name,
            "link": profile_url,
            "resume_found": resume_found,
            "company": ObjectId(company_id) if company_id else None,
            "updatedAt": datetime.now(pytz.timezone('Asia/Kolkata')),
        }
        upsert(jc_profiles, {"link": profile_url}, data)
        log.info(f"✅ Upserted {name}: Resume={resume_found}")

        # ==========================================
        # Step 7: Increment counter (in database!)
        # ==========================================
        increment_processed_count()  # ✅ Database increment
        # Longer between-profile sleep to look human and respect LinkedIn rate limits.
        human_sleep(45, 90)

        log_activity(name, 'SUCCESS')
        # send_alert_email(name, error_occurred=False)

        log.info(f"===== COMPLETED SUCCESSFULLY =====")
        return True  # ACK

    except Exception as e:
        error_msg = str(e)
        log.error(f"❌ ERROR: {error_msg}")

        log_activity(profile_url or "unknown", 'FAILED', error_msg)
        send_alert_email(profile_url or "unknown", error_occurred=True, error_msg=error_msg)

        log.error(f"===== FAILED =====")
        return False  # NACK
    finally:
        try:
            sid = (locals().get('session_id') or '').strip()
            if sid:
                release_profile(sid)
        except Exception as _e:
            log.warning(f"release on finish failed: {_e}")


# ========================
# Main Entry Point
# ========================

if __name__ == "__main__":
    log.info("=" * 80)
    log.info("Starting LinkedIn People Profile Scanner - With Database State + Safe Cleanup")
    log.info("=" * 80)
    
    # Initialize state in database
    init_consumer_state()
    state = get_consumer_state()
    log.info(f"State: Processed={state.get('processed_today')}, Limit={state.get('daily_limit')}, Profile={state.get('current_profile')}")
    log.info("=" * 80)

    try:
        consumer = Consumer(
            queue_name="profiles_queue",
            callable=process_profile_message,
            prefetch=1,
            durable=True,
            heartbeat=90,
            local_args={}
        )

        consumer.run()

    except KeyboardInterrupt:
        log.info("Consumer interrupted by user")
        if driver:
            safe_quit_driver(driver)  # ✅ Safe cleanup!
    except Exception as e:
        log.error(f"Fatal error: {e}")
        if driver:
            safe_quit_driver(driver)  # ✅ Safe cleanup!
        raise
    finally:
        if driver:
            safe_quit_driver(driver)