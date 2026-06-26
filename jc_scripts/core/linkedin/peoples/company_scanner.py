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
from selenium.webdriver.chrome.webdriver import WebDriver as _ChromeWebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By
from selenium.common.exceptions import (
    TimeoutException,
    StaleElementReferenceException,
    NoSuchElementException,
    WebDriverException
)

# See referral_messenger.py: uc.Chrome.get_wrapped post-nav probe crashes on
# Chrome 149 + macOS. Restore vanilla Selenium get.
uc.Chrome.get = _ChromeWebDriver.get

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
jc_consumer_state = get_jc_collection("jobsconfirmed", "consumer_state")

# ========================
# Configuration
# ========================
ADMIN_EMAIL = "amishsingh1210@gmail.com"
ACCOUNT_COOLDOWN_HOURS = 8

CONSUMER_NAME = "company_scanner"
DAILY_LIMIT_ENV = "JC_COMPANY_DAILY_LIMIT"
# Seconds the profile_scanner must have been idle (no consumer_state.updatedAt
# bump) before we trust that the prior batch's in-flight profile is finished.
GATE_GRACE_SECS = int(os.environ.get("JC_GATE_GRACE_SECS", "180"))


def _resolve_company_daily_limit() -> int:
    raw = os.environ.get(DAILY_LIMIT_ENV, "").strip()
    if raw:
        try:
            n = int(raw)
            if n > 0:
                return n
        except ValueError:
            log.warning(f"{DAILY_LIMIT_ENV}={raw!r} not int; defaulting to 1")
    return 1


# ========================
# Consumer State (daily-limit + gate bookkeeping)
# ========================

def init_company_consumer_state():
    """Create the consumer_state record on first boot; sync env cap on every boot."""
    try:
        existing = jc_consumer_state.find_one({"consumer": CONSUMER_NAME})
        if not existing:
            jc_consumer_state.insert_one({
                "consumer": CONSUMER_NAME,
                "processed_today": 0,
                "daily_limit": _resolve_company_daily_limit(),
                "updatedAt": datetime.utcnow(),
            })
            log.info("Initialized company_scanner consumer_state")
            return
        if os.environ.get(DAILY_LIMIT_ENV, "").strip():
            update_company_state({"daily_limit": _resolve_company_daily_limit()})
    except Exception as e:
        log.error(f"init_company_consumer_state failed: {e}")


def get_company_state() -> dict:
    try:
        return jc_consumer_state.find_one({"consumer": CONSUMER_NAME}) or {}
    except Exception as e:
        log.error(f"get_company_state failed: {e}")
        return {}


def update_company_state(updates: dict):
    try:
        jc_consumer_state.update_one(
            {"consumer": CONSUMER_NAME},
            {"$set": {**updates, "updatedAt": datetime.utcnow()}},
            upsert=True,
        )
    except Exception as e:
        log.error(f"update_company_state failed: {e}")


def increment_company_processed():
    try:
        jc_consumer_state.update_one(
            {"consumer": CONSUMER_NAME},
            {"$inc": {"processed_today": 1},
             "$set": {"updatedAt": datetime.utcnow()}},
        )
    except Exception as e:
        log.error(f"increment_company_processed failed: {e}")


def _maybe_reset_company_daily():
    """Reset the daily counter when a new calendar day has begun (local clock)."""
    from datetime import date
    state = get_company_state()
    today = date.today().isoformat()
    if state.get("last_reset_date") == today:
        return
    update_company_state({
        "processed_today": 0,
        "daily_limit": _resolve_company_daily_limit(),
        "last_reset_date": today,
    })
    log.info(f"company_scanner daily reset; new_limit={_resolve_company_daily_limit()}")


# ========================
# Pre-flight Gate: only pull a new company when the prior batch is fully drained.
# ========================

def _can_pull_next_company(grace_secs: int = GATE_GRACE_SECS) -> bool:
    """Return True iff profiles_queue is empty AND profile_scanner has been
    idle for at least `grace_secs` (so any unacked in-flight profile has settled).
    """
    from jc_scripts.core.linkedin.helpers.queue_helpers import get_status_of_queue
    try:
        info = get_status_of_queue("profiles_queue")
    except Exception as e:
        if "NOT_FOUND" in str(e) or "404" in str(e):
            log.info("profiles_queue not declared yet → treating as drained")
            info = {"message_count": 0, "consumer_count": 0}
        else:
            log.error(f"GATE: queue inspect failed: {e}")
            return False

    ready = info.get("message_count", -1)
    if ready != 0:
        log.info(f"GATE BLOCKED: profiles_queue has {ready} ready messages")
        return False

    try:
        ps_state = jc_consumer_state.find_one({"consumer": "profile_scanner"}) or {}
        last_update = ps_state.get("updatedAt")
        if last_update:
            age = (datetime.utcnow() - last_update).total_seconds()
            if age < grace_secs:
                log.info(
                    f"GATE BLOCKED: profile_scanner active {age:.0f}s ago "
                    f"(< {grace_secs}s grace)"
                )
                return False
            log.info(f"GATE OK: profile_scanner idle {age:.0f}s; ready=0")
    except Exception as e:
        log.warning(f"GATE: profile_scanner state read failed (treating as idle): {e}")

    return True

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
    """Send email alert on FAILURE only (success path is silent to cut noise)."""
    try:
        if not error_occurred:
            return  # Silent on success to avoid mailbox spam
        subject = f"❌ FAILED - Company Scanning: {company_name}"
        html_message = f"""
        ❌ Company Scanning Failed\n
            Company: {company_name}\n
            Error: {error_msg or 'Unknown error'}\n
            Profiles Queued Before Failure: {profiles_count}\n
            Timestamp: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}\n
        """
        icon = "❌"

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
    """Mark profile as used. Keeps status=INACTIVE so lock stays held during browser work.

    Preserves the admin's pre-assigned `usage_type` tag when pinned via
    JC_ADMIN_PROFILE — overwriting it would erase the operator's deliberate
    account-to-role mapping (e.g. profile 18 ↔ 'company_scrape').
    """
    try:
        updates = {
            'last_used': datetime.utcnow(),
            'updatedAt': datetime.utcnow(),
        }
        if not os.environ.get("JC_ADMIN_PROFILE"):
            updates['usage_type'] = acc_type
        upsert(jc_admin_profiles, {'profile': session_id}, updates)
        log.info(f"✅ Profile {session_id} marked as used (lock held)")
    except Exception as e:
        log.error(f"Failed to mark profile as used: {e}")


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
        # Per-message "Account In Use" email removed — caused mailbox spam.
        log.info(f"Account {session_id} selected for {company_name}")

        # ==========================================
        # Step 4: Initialize browser
        # ==========================================
        # Chrome 148/149 + undetected_chromedriver has a launch race where the
        # window can die immediately ("no such window"/"invalid session id")
        # before we navigate. Retry launch+login as a unit so a transient crash
        # doesn't waste the single daily company slot. Mirrors referral_messenger.
        log.info(f"Initializing browser...")
        SESSION_DEAD_MARKERS = (
            "no such window", "invalid session id", "session deleted",
            "target window already closed", "chrome not reachable", "disconnected",
        )
        driver = options = None
        max_launch_attempts = 5
        for attempt in range(1, max_launch_attempts + 1):
            try:
                driver, options = create_driver(session_id=session_id, headless=True)
                use_cookies_or_login(driver, session_id, options)
                mark_profile_as_used(session_id, 'company')
                log.info(f"✅ Browser ready (attempt {attempt})")
                break
            except Exception as le:
                msg = str(le).lower()
                if driver:
                    try: driver.quit()
                    except Exception: pass
                    driver = None
                if attempt < max_launch_attempts and any(m in msg for m in SESSION_DEAD_MARKERS):
                    log.warning(f"Launch attempt {attempt} hit session race ({le}); retrying")
                    time.sleep(3)
                    continue
                raise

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
        # Publish ALL collected profiles — company scan is intentionally
        # uncapped. The 200/day cap is enforced downstream by people_scanner at
        # consumption time, not at publish time.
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
        try:
            sid = (locals().get('session_id') or '').strip()
            if sid:
                release_profile(sid)
        except Exception as _e:
            log.warning(f"release on finish failed: {_e}")

# ========================
# One-shot Mode (cron-driven)
# ========================

def run_one_shot() -> int:
    """Pull at most one message from companies_queue, process it, exit.

    Used by the daily cron at 09:30 IST. Enforces:
      - daily_limit (default 1) via consumer_state
      - pre-flight gate: profiles_queue empty AND profile_scanner idle ≥ grace
    Exits 0 on every clean path (no work to do, gate blocked, success, or NACK).
    """
    init_company_consumer_state()
    _maybe_reset_company_daily()
    state = get_company_state()
    done = int(state.get("processed_today", 0))
    cap = int(state.get("daily_limit", 1))
    if done >= cap:
        log.info(f"Daily company-scan limit hit ({done}/{cap}); exiting clean")
        return 0
    if not _can_pull_next_company():
        log.info("Pre-flight gate blocked the run; exiting clean")
        return 0

    import pika
    import threading
    host = os.environ.get("RABBITMQ_HOST", "localhost")
    port = int(os.environ.get("RABBITMQ_PORT", "5672"))
    log.info(f"Connecting to RabbitMQ @ {host}:{port}")
    conn = pika.BlockingConnection(
        pika.ConnectionParameters(host=host, port=port, heartbeat=90)
    )
    ch = conn.channel()
    ch.queue_declare(queue="companies_queue", durable=True)

    method, _props, body = ch.basic_get(queue="companies_queue", auto_ack=False)
    if method is None:
        log.info("companies_queue empty; nothing to process")
        try:
            conn.close()
        except Exception:
            pass
        return 0

    log.info(
        f"Got message delivery_tag={method.delivery_tag}; "
        f"processing in worker thread (main pumps heartbeats)"
    )

    # Selenium scrape can take 15-30 min. The broker will tear down a silent
    # connection at ~heartbeat * 2 (default 60s here → 180s). Run the message
    # handler off-thread and pump pika I/O on the main thread so heartbeat
    # frames keep flowing — otherwise basic_ack at the end raises
    # BrokenPipeError, the message is re-queued, and the next cron re-scrapes
    # the same company. Same pattern as jc_scripts.core.rabbitmq.Consumer.
    result = {"ok": False}

    def _worker():
        try:
            result["ok"] = bool(process_company_message(body))
        except Exception as exc:
            log.error(f"process_company_message worker raised: {exc}")
            result["ok"] = False

    worker = threading.Thread(target=_worker, name="company-scan-worker", daemon=True)
    worker.start()
    while worker.is_alive():
        try:
            conn.process_data_events(time_limit=10)
        except Exception as e:
            log.warning(f"process_data_events died mid-scrape: {e}")
            break
    worker.join(timeout=5)
    ok = result["ok"]

    try:
        if ok:
            ch.basic_ack(delivery_tag=method.delivery_tag)
            increment_company_processed()
            log.info("Company message ACKed; counter incremented")
        else:
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
            log.warning("Company message NACKed + requeued")
    except Exception as e:
        log.error(f"ack/nack failed after worker exit: {e}")
    try:
        conn.close()
    except Exception:
        pass
    return 0


# ========================
# Main Entry Point
# ========================

if __name__ == "__main__":
    import argparse, sys
    ap = argparse.ArgumentParser(description="LinkedIn Company Scanner")
    ap.add_argument(
        "--one-shot",
        action="store_true",
        help=("Pull a single message from companies_queue and exit. "
              "Pre-flight gate skips the run if profiles_queue is not yet drained. "
              "Used by the daily cron."),
    )
    args = ap.parse_args()

    if args.one_shot:
        log.info("=" * 80)
        log.info("Company Scanner — one-shot mode")
        log.info(f"Admin: {ADMIN_EMAIL} | Cooldown: {ACCOUNT_COOLDOWN_HOURS}h")
        log.info(f"Pinned profile (JC_ADMIN_PROFILE): "
                 f"{os.environ.get('JC_ADMIN_PROFILE') or '(auto)'}")
        log.info(f"Daily limit env: {os.environ.get(DAILY_LIMIT_ENV) or '(default 1)'}")
        log.info("=" * 80)
        sys.exit(run_one_shot())

    log.info("=" * 80)
    log.info("Starting LinkedIn Company Scanner — long-lived Consumer")
    log.info("=" * 80)
    log.info(f"Admin Email: {ADMIN_EMAIL}")
    log.info(f"Account Cooldown: {ACCOUNT_COOLDOWN_HOURS} hours")
    log.info(f"Queue: companies_queue")
    log.info("=" * 80)

    init_company_consumer_state()

    try:
        consumer = Consumer(
            queue_name="companies_queue",
            callable=process_company_message,
            prefetch=1,
            durable=True,
            heartbeat=90,
            local_args={}
        )
        consumer.run()
    except KeyboardInterrupt:
        log.info("Consumer interrupted by user")
    except Exception as e:
        log.error(f"Fatal error: {e}")
        raise