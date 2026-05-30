import re
import json
import time
import pickle
import random
from urllib.parse import urlparse
from datetime import datetime, timedelta
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from jc_scripts.core.logger import log
from jc_scripts.core.db import get_jc_collection, safe_insert, check_duplicate, upsert
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.linkedin.helpers.browser_helpers import (
    scroll_and_click_jobs, create_driver, use_cookies_or_login
)
from jc_scripts.core.linkedin.helpers.queue_helpers import RabbitPublisher
from jc_scripts.core.platform_paths import cookies_file
from itertools import product
import string

# Companies queue feeds the company_scanner consumer.
COMPANIES_QUEUE = "companies_queue"
_publisher = RabbitPublisher()


def enqueue_company(link: str, company_name: str) -> bool:
    """Publish company to companies_queue. Tag the doc with enqueued_at so
    repeat scrapes skip already-queued rows. Returns True on success."""
    try:
        _publisher.queue_message(
            queue_name=COMPANIES_QUEUE,
            message={"url": link, "company_name": company_name},
            json_dumps=True,
            declare_queue=True,
        )
        upsert(
            companies_col,
            {"company_link": link},
            {"enqueued_at": datetime.utcnow(), "queue": COMPANIES_QUEUE},
        )
        return True
    except Exception as e:
        log.error(f"Failed to enqueue {link}: {e}")
        return False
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
            }
        ]
    }

    profile = collection.find_one(query, sort=[('last_used', 1)])

    if not profile:
        # print("⚠️ No admin account available (all used within 8h or inactive).")
        return None

    print(f"✅ Selected admin account: {profile.get('profile', 'Unknown')}")
    return profile


# --- MongoDB Collection Setup ---
companies_col = get_jc_collection('jobsconfirmed', 'companies')
admin_col = get_jc_collection('jobsconfirmed', 'admin_profiles')


# ---------------------------------------------------------
# UTILITY: Extract Company Name
# ---------------------------------------------------------
def extract_company_name(url: str) -> str:
    path = urlparse(url).path  # e.g. '/company/p-capital-partners/'
    slug = path.strip("/").split("/")[-1]
    return slug.replace("-", " ").title()

def generate_search_terms(max_length=2):
    """
    Generates all lowercase letter combinations up to the given length.
    Example for max_length=2: ['a', 'b', ..., 'z', 'aa', 'ab', ..., 'zz']
    """
    letters = string.ascii_lowercase
    for length in range(1, max_length + 1):
        for combo in product(letters, repeat=length):
            yield ''.join(combo)

# LinkedIn search results layout (2025/2026):
#   <div role="list">
#     <div class="...">  <-- company card (one a[href*='/company/'] inside)
#     <hr ...>           <-- separator
#     <div class="...">  <-- next card
#     ...
# Old layout used `<li class="yCZwbhOZYSrAnHIhTLIZpTzBiPicQDtvQNbY">` — gone.
def extract_company_links_robust(driver):
    """Extract company links from a LinkedIn company-search results page.

    Strategy:
      1. Find container `div[role='list']`.
      2. Iterate top-level <div> children (skips <hr> separators).
      3. Pick first `a[href*='/company/']` per card.
      4. Drop excluded keywords (LinkedIn's own promos / labs).
    """
    EXCLUDED_KEYWORDS = [
        "puzzle by linkedin", "by linkedin", "linkedin project", "linkedin labs",
        "page by linkedin",
    ]
    company_links = []

    try:
        container = driver.find_element(By.CSS_SELECTOR, "div[role='list']")
    except NoSuchElementException:
        log.warning("extract_company_links_robust: no div[role='list'] container")
        return company_links

    cards = container.find_elements(By.XPATH, "./div")
    log.info(f"extract_company_links_robust: {len(cards)} card candidates")

    for card in cards:
        try:
            anchors = card.find_elements(By.CSS_SELECTOR, "a[href*='/company/']")
            if not anchors:
                continue
            main_link = anchors[0]
            href = main_link.get_attribute("href") or ""
            if not href.startswith("https://www.linkedin.com/company/"):
                continue

            link_text = (main_link.text or "").strip().lower()

            image_alt_text = ""
            try:
                img = card.find_element(By.TAG_NAME, "img")
                image_alt_text = (img.get_attribute("alt") or "").strip().lower()
            except Exception:
                pass

            if any(kw in link_text or kw in image_alt_text for kw in EXCLUDED_KEYWORDS):
                log.info(f"Skipping excluded: {link_text or image_alt_text} - {href}")
                continue

            # Prefer image alt as display name when the link text is the full
            # marketing blurb (alt is usually just the company name).
            display = image_alt_text or link_text
            company_links.append([href, display])

        except Exception as e:
            log.warning(f"Skipping card due to structural error: {e}")
            continue

    return company_links

# Example usage (assuming 'driver' is instantiated and on a search results page):
# extracted_links = extract_company_links_robust(driver)
# ---------------------------------------------------------
# MAIN SCRAPER LOGIC
# ---------------------------------------------------------
def collect_companies(driver = None, profile_id = None, force_profile=None):
    total_found = 0

    for x in generate_search_terms(max_length=2):
        # Close previous iteration's driver to prevent process leak (26+ iterations otherwise).
        if driver is not None:
            try:
                driver.quit()
            except Exception as e:
                log.warning(f"driver.quit() between iterations failed: {e}")
            driver = None
        driver, profile_id = get_driver_for_new_account("company_scrape", force_profile=force_profile)
        if driver is None:
            log.error("❌ No driver / login failed; aborting scrape loop")
            if force_profile is not None:
                log.error(f"   forced profile {force_profile} could not log in — refresh cookies via cookies_creation")
            return
        search_url = f"https://www.linkedin.com/search/results/companies/?keywords={x}&origin=GLOBAL_SEARCH_HEADER"
        log.info(f"🔍 Searching companies containing '{x}': {search_url}")
        driver.get(search_url)

        # Handle redirect or login expiry
        if "session_redirect" in driver.current_url:
            try:
                button = driver.find_element(By.XPATH, "//button[contains(@aria-label, 'Login as')]")
                button.click()
                log.info("✅ Logged in successfully after session redirect.")
                pickle.dump(driver.get_cookies(), open(cookies_file(profile_id), "wb"))
                human_sleep(3, 5)
                driver.get(search_url)
            except NoSuchElementException:
                log.error("❌ Failed to find the 'Login as' button after redirect.")
                return

        page = 1
        while True:
            human_sleep(1, 3)
            log.info(f"[Page {page}] Scraping companies starting with '{x}'... Total found: {total_found}")
            scroll_and_click_jobs(driver, company=True, iterations=5, delay=(1, 3))
            human_sleep(3, 5)

            extracted_links = extract_company_links_robust(driver)
            company_links = list(set(tuple(link) for link in extracted_links if link))

            new_count = 0
            enqueued_count = 0
            for link, name in company_links:
                try:
                    company_name = name if name else extract_company_name(link)
                    if re.search(r'^\d+$', company_name, re.I):
                        continue
                    existing = companies_col.find_one({"company_link": link})
                    if existing:
                        # Backfill queue once even for previously-scraped rows
                        # that pre-date the queue (no enqueued_at yet).
                        if not existing.get("enqueued_at"):
                            if enqueue_company(link, existing.get("company_name", company_name)):
                                enqueued_count += 1
                        continue
                    company_data = {
                        "company_name": company_name,
                        "company_link": link,
                        "source": "linkedin",
                        "createdAt": datetime.utcnow(),
                    }
                    inserted_id = safe_insert(companies_col, {"company_link": link}, company_data)
                    new_count += 1
                    total_found += 1
                    if inserted_id and enqueue_company(link, company_name):
                        enqueued_count += 1
                except Exception as e:
                    log.error(f"Error inserting company: {e}")

            log.info(
                f"✅ Page {page}: {new_count} new + "
                f"{enqueued_count - new_count} backfilled = {enqueued_count} total enqueued"
            )
            page += 1

            # Try going to next page
            try:
                next_btn = WebDriverWait(driver, 8).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[@aria-label='Next' and not(@disabled)]"))
                )
                driver.execute_script("arguments[0].click();", next_btn)
                human_sleep(4, 7)
            except TimeoutException:
                log.info("⚠️ No more pages for this query. Moving to next letter.")
                break
            except Exception as e:
                log.error(f"Error clicking next page: {e}")
                break

    log.info(f"🎯 Scraping completed. Total companies collected: {total_found}")


# ---------------------------------------------------------
# ACCOUNT ROTATION LOGIC
# ---------------------------------------------------------
def get_driver_for_new_account(acc_type="company_scrape", max_attempts=12, force_profile=None):
    """Fetch available account & create driver.

    Bounded retry (default ~1h ceiling: 12 × 5min). Returns (None, None) on
    exhaustion so callers can decide whether to NACK / exit cleanly instead
    of hanging the consumer forever.

    If `force_profile` is set, skip the cooldown query and use that profile
    directly. Useful for testing a specific account's cookies.
    """
    def _build_for_profile(profile_doc):
        """Create driver, run cookies/login, return (driver, profile_doc) or
        (None, None) on login failure. Driver is cleaned up before returning."""
        session_id = profile_doc.get("profile")
        driver, options = create_driver(session_id=session_id, headless=True)
        ok = use_cookies_or_login(driver, session_id, options)
        if not ok:
            log.error(f"❌ Login failed for profile {session_id}; cleaning up driver")
            try:
                driver.quit()
            except Exception:
                pass
            return None, None
        upsert(
            admin_col,
            {"profile": session_id},
            {"last_used": datetime.utcnow(), "updatedAt": datetime.utcnow(), "usage_type": acc_type},
        )
        return driver, profile_doc

    if force_profile is not None:
        profile = admin_col.find_one({"profile": str(force_profile)})
        if not profile:
            log.error(f"force_profile={force_profile} not found in admin_profiles")
            return None, None
        log.info(f"🔒 Forcing admin profile: {profile.get('profile')}")
        return _build_for_profile(profile)

    for attempt in range(max_attempts):
        profile = get_available_admin_profile(admin_col, acc_type)
        if profile:
            driver, p = _build_for_profile(profile)
            if driver is not None:
                return driver, p
            # Login failed — mark profile so cooldown picks a different one next iter
            try:
                upsert(admin_col, {"profile": profile.get("profile")},
                       {"last_used": datetime.utcnow(), "login_failed_at": datetime.utcnow()})
            except Exception:
                pass
            continue
        log.info(f"⏳ No available account (attempt {attempt+1}/{max_attempts}). Retrying in 5 min...")
        time.sleep(300)
    log.error("get_driver_for_new_account: exhausted retries without finding a profile")
    return None, None


# ---------------------------------------------------------
# CALLBACK for RabbitMQ (if used)
# ---------------------------------------------------------
def handle_message(ch, method, properties, body):
    try:
        driver, profile = get_driver_for_new_account(acc_type="company_scrape")
        collect_companies(driver, profile.get("profile"))
        driver.quit()
        ch.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as e:
        log.error(f"Error processing message: {e}")
        if ch and method:
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)


# ---------------------------------------------------------
# Backfill: enqueue every company already in DB but never queued
# ---------------------------------------------------------
def backfill_queue(limit: int = 0, dry_run: bool = False) -> dict:
    """Enqueue all companies missing `enqueued_at`. Optional --limit for testing."""
    query = {"enqueued_at": {"$exists": False}}
    cursor = companies_col.find(query, {"company_link": 1, "company_name": 1})
    if limit:
        cursor = cursor.limit(limit)
    total = enqueued = errors = 0
    for doc in cursor:
        total += 1
        link = doc.get("company_link")
        name = doc.get("company_name") or extract_company_name(link)
        if not link:
            continue
        if dry_run:
            log.info(f"[DRY] would enqueue: {name} ({link})")
            enqueued += 1
            continue
        if enqueue_company(link, name):
            enqueued += 1
        else:
            errors += 1
    log.info(f"backfill: total={total} enqueued={enqueued} errors={errors} dry_run={dry_run}")
    return {"total": total, "enqueued": enqueued, "errors": errors}


# ---------------------------------------------------------
# MAIN ENTRY POINT
# ---------------------------------------------------------
if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--backfill", action="store_true",
                    help="Enqueue all companies without enqueued_at (no Selenium scrape).")
    ap.add_argument("--limit", type=int, default=0,
                    help="Cap rows when --backfill (0 = all).")
    ap.add_argument("--dry-run", action="store_true",
                    help="Show what would be enqueued without publishing.")
    ap.add_argument("--profile-id", default=None,
                    help="Force a specific admin_profiles.profile id (skips cooldown).")
    args = ap.parse_args()
    if args.backfill:
        log.info("📦 Backfilling companies_queue...")
        backfill_queue(limit=args.limit, dry_run=args.dry_run)
    else:
        log.info(f"🚀 Running in standalone mode (scrape + enqueue, profile={args.profile_id or 'auto'})")
        collect_companies(force_profile=args.profile_id)
    # else:
    #     log.info("📦 Running in consumer mode (RabbitMQ)...")
    #     consume_from_queue("company_queue", callback=handle_message)
