import re
import json
from urllib.parse import quote_plus
from jc_scripts.core.logger import log
import argparse
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import pickle
from jc_scripts.core.db import get_jc_collection, safe_insert, check_duplicate, upsert
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.common.exceptions import NoSuchElementException
from jc_scripts.core.rabbitmq import Consumer
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.linkedin.helpers.browser_helpers import scroll_and_click_jobs, create_driver, use_cookies_or_login
from jc_scripts.core.platform_paths import cookies_file

# --- MongoDB Collection Setup ---
jobs = get_jc_collection('jobsconfirmed','jobs')
jobs_alerts = get_jc_collection('jobsconfirmed','jobalerts')
keywords_collection = get_jc_collection('jobsconfirmed','keywords')
jc_admin_profiles = get_jc_collection('jobsconfirmed','admin_profiles')

# Test insert for keyword (kept for context, but usually happens elsewhere)
# safe_insert(keywords_collection, {"keyword": "frontend developer"}, {"keyword": "frontend developer"})
profile = 2

driver = None
options = None

def collect_job_links_to_db(driver, key, key_id, latest, under10, session_id, experience_levels=None):
    """
    Scrapes job links for a given keyword, iterates over experience filters,
    and inserts a unique job alert into the database for every unique
    combination of job, keyword, and experience filter used to find it.
    """
    latest_flag = 'f_TPR=r1800&' if latest else ''
    under_10 = 'f_EA=true&' if under10 else ''
    experience_flag = 'f_E='
    levels = experience_levels if experience_levels else list(range(1, 7))
    first_level = levels[0]
    experience_link = experience_flag + f"{first_level}&"
    # URL-encode each search token so '+', '&', '#' etc. don't break the query.
    keywords_param = '%20'.join(quote_plus(t) for t in key)
    search_url = f"https://www.linkedin.com/jobs/search-results/?geoId=102713980&{experience_link}{latest_flag}{under_10}keywords={keywords_param}&origin=CLASSIC_SEARCH_MODE_FROM_SEMANTIC&sortBy=DD"
    # log.info(f"Navigating to search URL for experience level {x}: {search_url}")
    driver.get(search_url)
    count = 0
    for x in levels:
        experience_link = experience_flag + f"{x}&"
        human_sleep()
        log.info(f"Navigating to search URL for experience level {x}: {search_url}")
        if x > 0:
            search_url = f"https://www.linkedin.com/jobs/search-results/?geoId=102713980&{experience_link}{latest_flag}{under_10}keywords={keywords_param}&origin=CLASSIC_SEARCH_MODE_FROM_SEMANTIC&sortBy=DD"
            driver.get(search_url)
        initial_id = scroll_and_click_jobs(driver, iterations=5, delay=(1, 3), jobs=True)
        search_url = f'https://www.linkedin.com/jobs/search/?currentJobId={initial_id}&{experience_link}{latest_flag}{under_10}&geoId=102713980&keywords={keywords_param}&origin=CLASSIC_SEARCH_MODE_FROM_SEMANTIC&refresh=true&sortBy=DD'
        log.info(f"Navigating to search URL for experience level {x}: {search_url}")
        driver.get(search_url)
        if "session_redirect" in driver.current_url:
            try:
                button = driver.find_element(By.XPATH, "//button[contains(@aria-label, 'Login as')]")
                button.click()
                log.info("[✔] Logged in successfully after session redirect.")
                pickle.dump(driver.get_cookies(), open(cookies_file(session_id), "wb"))
                human_sleep(3, 5)
                # Re-navigate after login
                driver.get(search_url)
            except NoSuchElementException:
                log.error("[X] Failed to find the 'Login as' button after session redirect.")
                return
        while True:
            human_sleep(1, 3)
            log.info(f"\n[+] Starting new results page... Total found so far: {count} (Exp: {x})")
            scroll_and_click_jobs(driver, iterations=5, delay=(1, 3))
            human_sleep(3, 5)
            job_cards = driver.find_elements(By.XPATH, "//div[@data-job-id]")
            new_jobs_found = 0
            log.info(f"[+] Number of job_cards on page: {len(job_cards)}")
            human_sleep(2, 4)
            for card in job_cards:
                job_objid = None
                try:
                    job_id = card.get_attribute("data-job-id")
                    if not job_id or job_id == 'search' or not job_id.isdigit():
                        continue
                    clean_link = f"https://www.linkedin.com/jobs/view/{job_id}"
                    ease_apply = "easy apply" in card.get_attribute("innerHTML").lower()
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
                    time = datetime.now(tz=ZoneInfo("Asia/Kolkata")) # Default to now
                    try:
                        time_el = card.find_element(By.CSS_SELECTOR, "time")
                        time_iso = time_el.get_attribute("datetime").strip()
                        relative_text = time_el.text.strip().lower()
                        now_tz = datetime.now(tz=ZoneInfo("Asia/Kolkata"))
                        
                        relative_time = None
                        if "minute" in relative_text or "hour" in relative_text or "day" in relative_text:
                            match = re.search(r"(\d+)", relative_text)
                            value = int(match.group(1)) if match else 1
                            if "minute" in relative_text:
                                relative_time = now_tz - timedelta(minutes=value)
                            elif "hour" in relative_text:
                                relative_time = now_tz - timedelta(hours=value)
                            elif "day" in relative_text:
                                relative_time = now_tz - timedelta(days=value)
                        elif "yesterday" in relative_text:
                            relative_time = now_tz - timedelta(days=1)
                        elif time_iso:
                            time_only_date = datetime.fromisoformat(time_iso).date()
                            relative_time = now_tz.replace(hour=12, minute=0, second=0, microsecond=0).replace(month=time_only_date.month, day=time_only_date.day)
                        time = relative_time.replace(tzinfo=now_tz.tzinfo) if relative_time else time
                    except Exception as e:
                        log.warning(f"Failed to parse time for job {job_id}: {e}")
                    query = {
                        "job_link": clean_link
                    }
                    is_new_job = not check_duplicate(jobs, query)
                    if is_new_job:
                        job_data = {
                            "job_title": title,
                            "company": company,
                            "source": "LinkedIn",
                            "location": location,
                            "job_link": clean_link,
                            "time_posted": time
                        }
                        job_objid = safe_insert(jobs, query, job_data)
                        if job_objid:
                            log.info(f"Job '{title}' inserted into DB with ID: {job_objid}.")
                            new_jobs_found += 1
                        else:
                            job_objid = jobs.find_one(query)["_id"] if jobs.find_one(query) else None
                    else:
                        result = jobs.find_one(query)
                        job_objid = result["_id"] if result else None
                        log.info(f"Duplicate job '{title}' found. Fetching existing _id: {job_objid}")
                    if job_objid and key_id:
                        alert_data = {
                            "keyword": key_id,
                            "job": job_objid,
                            "experience": x,
                            "ease": ease_apply
                        }
                        if safe_insert(jobs_alerts, alert_data, alert_data):
                            log.info(f"Job alert for '{title}' (Exp: {x}) inserted into DB.")
                        count += 1
                except Exception as e:
                    log.error(f"[-] Error parsing or inserting job card (Exp: {x}): {e}")
            log.info(f"[✔] Found {new_jobs_found} new jobs on this results page.")
            try:
                next_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[@aria-label='View next page' and not(@disabled)]"))
                )
                
                if next_button.get_attribute('disabled'):
                    log.info("[-] 'Next page' button is disabled. Ending scrape for this experience level.")
                    break
                    
                log.info("[+] Clicking 'Next page'...")
                next_button.click()
                human_sleep(4, 7)
            except TimeoutException:
                log.info("[-] No clickable 'Next page' button found within timeout. Ending scrape for this experience level.")
                break
            except Exception as e:
                log.error(f"[-] Error clicking 'Next page' button: {e}. Ending scrape for this experience level.")
                break
    log.info(f"Scraping completed for keyword. Total jobs processed: {count}")
    return True


def scrapper(driver, keyword,  latest, under10, session_id, experience_levels=None):
    try:
        key_doc = keywords_collection.find_one({"keyword": keyword})
        if not key_doc:
            raise ValueError(f"Keyword '{keyword}' not found in keywords collection. Please insert it first.")
        key_id = key_doc.get("_id")
        log.info(f"Starting job collection for keyword: {keyword} (ID: {key_id})")
        search_key = keyword.strip().split()
        collect_job_links_to_db(driver, search_key, key_id, latest, under10, session_id, experience_levels=experience_levels)
        return True
    except Exception as e:
        log.error(f"Error in scrapper: {e}")


def callback(body):
    """
    Consumer callback function to process messages from RabbitMQ queue.
    """
    global driver
    driver = None
    MAX_PROFILE_WAIT_ATTEMPTS = 16  # ~16 * (300-600s) = up to ~2.6h ceiling
    try:
        local_profile = get_available_admin_profile(jc_admin_profiles, 'JOB_SCANNER')
        attempts = 0
        while not local_profile and attempts < MAX_PROFILE_WAIT_ATTEMPTS:
            attempts += 1
            log.error(f"No available admin profile (attempt {attempts}/{MAX_PROFILE_WAIT_ATTEMPTS})")
            human_sleep(300, 600)
            local_profile = get_available_admin_profile(jc_admin_profiles, 'JOB_SCANNER')
        if not local_profile:
            log.error("Profile wait exhausted; NACK message for requeue")
            return False
        session_id = local_profile.get('profile')
        driver, options = create_driver(session_id=session_id, headless=True)
        use_cookies_or_login(driver, session_id, options)
        # Keep status=INACTIVE so lock stays held during browser work; release in finally.
        upsert(jc_admin_profiles, {'profile': session_id}, {'last_used': datetime.utcnow(), 'updatedAt': datetime.utcnow(), 'usage_type': 'JOB_SCANNER'})
        message = json.loads(body.decode("utf-8"))
        keywords = message.get("keyword", "")
        latest = message.get("latest", False)
        under10 = message.get("under10", False)
        experience_levels = message.get("experience_levels") or None

        log.info(f" [x] Received: {message}")

        scrapper(driver, keywords, latest, under10, session_id, experience_levels=experience_levels)

        log.info(" [✔] Done processing message.")
        return True

    except Exception as e:
        log.error(f"Error processing message: {e}")
        return False
    finally:
        if driver is not None:
            try:
                driver.quit()
            except Exception as e:
                log.warning(f"driver.quit() failed: {e}")
            driver = None
        try:
            sid = (locals().get('session_id') or '').strip()
            if sid:
                upsert(jc_admin_profiles, {'profile': sid}, {'status': 'ACTIVE', 'updatedAt': datetime.utcnow()})
                log.info(f"🔓 Released account {sid}")
        except Exception as _e:
            log.warning(f"release on finish failed: {_e}")

# --- Initialization and Execution (for testing) ---
# The original script had this outside the __main__ block for immediate execution:
# driver, options = create_driver(session_id=profile, headless=True)
# use_cookies_or_login(driver, LINKEDIN_MAIL, LINKEDIN_PASSWORD, profile, options)
# callback(body=b'{"keyword": "frontend developer", "latest": true, "under10": false}', ch=None, method=None, properties=None)

def get_available_admin_profile(collection, acc_type):
    """
    Finds one admin profile that hasn't been used in the last 8 hours.
    Returns the profile document or None.
    """
    global profile
    import os as _os
    pinned = _os.environ.get("JC_ADMIN_PROFILE")
    if pinned:
        profile = collection.find_one_and_update(
            {"profile": pinned, "status": {"$ne": "INACTIVE"}},
            {"$set": {"status": "INACTIVE", "updatedAt": datetime.utcnow()}},
        )
        if profile:
            print(f"✅ Pinned admin account (JC_ADMIN_PROFILE): {pinned} [claimed atomically]")
            return profile
        if collection.find_one({"profile": pinned}):
            log.warning(f"Pinned account {pinned} held by another consumer; waiting")
            return None
        log.error(f"JC_ADMIN_PROFILE={pinned} not found in admin_profiles")
        return None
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

profile = None
if __name__ == "__main__":
    consumer = Consumer(
            queue_name="scraper_queue",
            callable=callback,
            prefetch=1,
            durable=True,
            heartbeat=90,
            local_args={}
        )
    consumer.run()

