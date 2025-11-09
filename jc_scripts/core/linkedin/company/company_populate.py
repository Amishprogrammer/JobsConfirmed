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
from jc_scripts.core.linkedin.helpers.queue_helpers import consume_from_queue
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.linkedin.helpers.browser_helpers import (
    scroll_and_click_jobs, create_driver, use_cookies_or_login
)
from itertools import product
import string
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

# --- Corrected Code ---
def extract_company_links_robust(driver):
    """
    Extracts company links from search results, excluding links that
    have excluded keywords in either the link text or the company logo's alt text.
    """
    # Use a more stable XPath to find the main list items containing the company data
    company_list_items = driver.find_elements(By.XPATH, "//li[contains(@class, 'yCZwbhOZYSrAnHIhTLIZpTzBiPicQDtvQNbY')]")

    company_links = []
    
    # Define keywords once and make them lowercase for easy comparison
    EXCLUDED_KEYWORDS = [
        "puzzle by linkedin", "by linkedin", 'linkedin project', "linkedin labs"
    ]

    for item in company_list_items:
        try:
            # 1. Find the main link for the company within the list item
            main_link_element = item.find_element(
                By.XPATH, 
                ".//a[contains(@href, 'company/') and not(contains(@class, 'reusable-search-simple-insight__wrapping-link'))]"
            )
            
            href = main_link_element.get_attribute("href")
            link_text = main_link_element.text.strip().lower()

            # 2. Check the Image alt text
            image_alt_text = ""
            try:
                # Find the img tag inside the item and get its alt text
                image_element = item.find_element(By.TAG_NAME, "img")
                image_alt_text = image_element.get_attribute("alt").strip().lower()
            except:
                # Image might not be present or alt text missing, proceed with link text check only
                pass

            # 3. Validation
            if not href or not href.startswith("https://www.linkedin.com/company/"):
                continue

            # Check for exclusion keywords in link text OR alt text
            is_excluded = False
            for kw in EXCLUDED_KEYWORDS:
                if kw in link_text or kw in image_alt_text:
                    is_excluded = True
                    log.info(f"Skipping excluded link: {link_text} (Alt: {image_alt_text}) - URL: {href}")
                    break
            
            if not is_excluded:
                # If both link text and alt text pass the check, add the company
                company_links.append([href, link_text])

        except Exception as e:
            # If an item structure is unexpected or element not found, just skip that item
            log.warning(f"Skipping company card due to structural error: {e}")
            continue

    return company_links

# Example usage (assuming 'driver' is instantiated and on a search results page):
# extracted_links = extract_company_links_robust(driver)
# ---------------------------------------------------------
# MAIN SCRAPER LOGIC
# ---------------------------------------------------------
def collect_companies(driver = None, profile_id = None):
    total_found = 0

    for x in generate_search_terms(max_length=2):
        driver, profile_id = get_driver_for_new_account("company_scrape")
        search_url = f"https://www.linkedin.com/search/results/companies/?keywords={x}&origin=GLOBAL_SEARCH_HEADER"
        log.info(f"🔍 Searching companies containing '{x}': {search_url}")
        driver.get(search_url)

        # Handle redirect or login expiry
        if "session_redirect" in driver.current_url:
            try:
                button = driver.find_element(By.XPATH, "//button[contains(@aria-label, 'Login as')]")
                button.click()
                log.info("✅ Logged in successfully after session redirect.")
                pickle.dump(driver.get_cookies(), open(f"jc_scripts/cookies/linkedin_cookies{profile_id}.pkl", "wb"))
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
            for link, name in company_links:
                try:
                    if not name:
                        company_name = extract_company_name(link)
                    else:
                        company_name = name
                    if re.search(r'^\d+$',company_name,re.I):
                        continue
                    if check_duplicate(companies_col, {"company_link": link}):
                        continue
                    company_data = {
                        "company_name": company_name,
                        "company_link": link,
                        "source": "linkedin",
                        "createdAt": datetime.utcnow(),
                    }
                    safe_insert(companies_col, {"company_link": link}, company_data)
                    new_count += 1
                    total_found += 1
                except Exception as e:
                    log.error(f"Error inserting company: {e}")

            log.info(f"✅ Found {new_count} new companies on page {page}.")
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
def get_driver_for_new_account(acc_type="company_scrape"):
    """Fetch available account & create driver."""
    while True:
        profile = get_available_admin_profile(admin_col, acc_type)
        if profile:
            session_id = profile.get("profile")
            driver, options = create_driver(session_id=session_id, headless=True)
            use_cookies_or_login(driver, session_id, options)
            upsert(
                admin_col,
                {"profile": session_id},
                {"last_used": datetime.utcnow(), "updatedAt": datetime.utcnow(), "usage_type": acc_type},
            )
            return driver, profile
        log.info("⏳ No available account (waiting 8h cooldown). Retrying in 5 min...")
        time.sleep(300)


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
# MAIN ENTRY POINT
# ---------------------------------------------------------
if __name__ == "__main__":
    # if args.standalone:
    log.info("🚀 Running in standalone mode...")
    collect_companies()
    # else:
    #     log.info("📦 Running in consumer mode (RabbitMQ)...")
    #     consume_from_queue("company_queue", callback=handle_message)
