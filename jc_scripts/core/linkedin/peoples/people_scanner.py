import os
import json
import random
import pytz
import re
from bson import ObjectId
import argparse
import datetime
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

# --- Database Connection ---
jc_company = get_jc_collection("jobsconfirmed", "companies")

# --- Configuration ---
DAILY_PROCESS_LIMIT = random.randint(170, 230)
KEYWORDS = [
    "referral", "recommendation", "recommend someone", "refer", "refer a candidate",
    "ping me", "ask for referral", "reach out", "contact me", "get in touch", "message me", "email me",
    "resume", " cv ", "portfolio", "projects", "work samples",
    # Regex patterns
    r"[a-zA-Z0-9\._%+-]+@[a-zA-Z0-9\.-]+\.[a-zA-Z]{2,}",  # email
    r"\+?\d[\d\s\.\-]{7,}\d"  # phone
]

# --- Helper Class & Function ---

class ConsumerState:
    """Helper class to communicate state from the callback to the outer loop."""
    def __init__(self):
        self.should_stop = False
        self.daily_limit_hit = False

def _countdown_sleep(seconds_left):
    """Provides a visual countdown timer."""
    log.info(f"Sleeping for {seconds_left} seconds...")
    countdown = seconds_left
    while countdown > 0:
        hours = countdown // 3600
        minutes = (countdown % 3600) // 60
        seconds = countdown % 60
        print(f"\rResuming in {hours:02d}h {minutes:02d}m {seconds:02d}s...  ", end="", flush=True)
        
        sleep_interval = min(10, countdown) # Sleep in 10-second intervals
        time.sleep(sleep_interval)
        countdown -= sleep_interval
    print("\rResuming session...                                    ") # Clear the line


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

# --- Scraper Class (Worker) ---

class LinkedInScraper:
    """
    A class to manage LinkedIn scraping operations.
    It holds the driver for a SINGLE session and its associated state.
    """
    def __init__(self, session_id, driver):
        self.driver = driver
        self.session_id = session_id
        self.jc_profiles = get_jc_collection("jobsconfirmed", "profiles")
        # Get count of profiles processed *today* from DB
        self.processed_today = self._get_processed_today_count()
        self.published_today = 0
        log.info(f"Session started. Already processed {self.processed_today} profiles today.")

    def _get_processed_today_count(self):
        """Counts profiles processed today from the database."""
        today_utc = datetime.datetime.utcnow().date()
        start_of_day = datetime.datetime(today_utc.year, today_utc.month, today_utc.day, tzinfo=pytz.UTC)
        # Convert to IST for query, assuming 'updatedAt' is stored in IST
        ist = pytz.timezone('Asia/Kolkata')
        start_of_day_ist = start_of_day.astimezone(ist)
        
        query = {"updatedAt": {"$gte": start_of_day_ist}}
        # return self.jc_profiles.count_documents(query)
        return 0

    def find_resume_on_profile(self, profile_url):
        """Checks a profile's recent activity for resume-related keywords."""
        try:
            self.driver.get(f"{profile_url}/recent-activity/all/")
            human_sleep()
            try:
                # Scroll a few times to load initial posts
                for _ in range(3):
                    human_scroll(self.driver, steps=2)
                    human_sleep(1, 2)
                    if random.randint(0, 1):
                        click_like_button_contains(self.driver)
                    
                    # Try to click 'Show more results' if available, but don't fail
                    try:
                        show_more_button = WebDriverWait(self.driver, 3).until(
                            EC.element_to_be_clickable((By.XPATH, "//button[span[text()='Show more results']]"))
                        )
                        self.driver.execute_script("arguments[0].click();", show_more_button)
                        log.info("Clicked 'Show more results'...")
                        human_sleep(3, 5) # Wait for XHR
                    except:
                        pass # Button not found, just continue
            
            except Exception as scroll_e:
                log.warning(f"Error during scrolling/clicking 'show more': {scroll_e}")
                pass # Continue to text extraction even if scrolling fails

            # Final scroll to be sure
            human_scroll(self.driver, steps=3)
            
            page_text = self.driver.find_element(By.TAG_NAME, "main").text
            if not page_text.strip():
                page_text = self.driver.find_element(By.TAG_NAME, "body").text
            
            return contains_keyword(page_text.lower())
        
        except Exception as e:
            log.error(f"Error checking profile {profile_url}: {e}")
            save_screenshot_on_error(self.driver, "find_resume_error")
            return False

# --- Main Consumer Loops ---

def run_company_loop(session_id):
    """
    Runs the consumer for the 'companies_queue'.
    Processes ONE company, sleeps, then restarts with a new driver.
    """
    while True: # Outer loop: ensures consumer "never dies"
        driver = None
        scraper = None
        state = ConsumerState()
        
        try:
            log.info("Starting new COMPANY processing session...")
            driver, options = create_driver(session_id=session_id, headless=True)
            use_cookies_or_login(driver, session_id, options)
            scraper = LinkedInScraper(session_id=session_id, driver=driver)
            
            def handle_company(ch, method, properties, body):
                """Callback to process one company message."""
                try:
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
                    profiles = collect_profiles_exhaustive(scraper.driver, company_name)
                    log.info(f"Collected {len(profiles)} profiles for {company_name}")
                    
                    company_id = jc_company.find_one({"company_link": company_name}, {"_id": 1})
                    
                    if company_id:
                        for p_url in profiles:
                            msg = {"company": str(company_id.get('_id')), "profile_url": p_url}
                            publish_to_queue("profiles_queue", msg)
                            scraper.published_today += 1
                            time.sleep(0.2) # Small delay to avoid flooding
                        log.warning(f"Done publishing {len(profiles)} profiles for {company_name}.")
                    else:
                        log.error(f"Could not find company_id for {company_name}. Skipping profile publishing.")
                    
                    # ✅ Acknowledge message after success
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                    
                    # Signal outer loop to stop this session
                    state.should_stop = True
                    ch.stop_consuming() 
                
                except Exception as e:
                    log.error(f"Error handling company message: {e}")
                    # ❌ Nack and requeue on failure
                    ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
                    # Signal outer loop to stop this session
                    state.should_stop = True
                    ch.stop_consuming()

            # Start consuming. This will block until ch.stop_consuming() is called.
            log.info("Waiting for company message...")
            consume_from_queue("companies_queue", callback=handle_company)

        except Exception as e:
            log.error(f"A fatal error occurred in company loop: {e}. Restarting after delay.")
            time.sleep(60) # Wait 1 min on major error
            
        finally:
            if driver:
                log.info("Quitting driver for company session.")
                driver.quit()
            
            # This sleep happens *after* the driver is quit, outside the consumer
            if state.should_stop:
                # Sleep for a designated period (e.g., 30-60 minutes)
                sleep_duration = random.randint(1800, 3600) 
                log.info(f"Processed one company. Sleeping for {sleep_duration} seconds...")
                _countdown_sleep(sleep_duration)
            else:
                # Consumer stopped for an unknown reason (e.g., queue deleted)
                log.warning("Consumer stopped unexpectedly. Restarting after 60s.")
                time.sleep(60)


def run_profile_loop(session_id):
    """
    Runs the consumer for the 'profiles_queue'.
    Processes profiles until daily limit is hit, then waits until tomorrow.
    """
    global DAILY_PROCESS_LIMIT
    
    while True: # Outer loop: ensures consumer "never dies"
        driver = None
        scraper = None
        state = ConsumerState()
        
        try:
            log.info("Starting new PROFILE processing session...")
            driver, options = create_driver(session_id=session_id, headless=True)
            use_cookies_or_login(driver, session_id, options)
            
            # A new scraper is created for each session, refreshing the 'processed_today' count
            scraper = LinkedInScraper(session_id=session_id, driver=driver)
            
            def handle_profile(ch, method, properties, body):
                """Callback to process one profile message."""
                nonlocal scraper # Allow modifying the scraper instance
                try:
                    # --- 1. Check Daily Limit ---
                    if scraper.processed_today >= DAILY_PROCESS_LIMIT:
                        log.warning(f"Daily limit ({DAILY_PROCESS_LIMIT}) reached. Stopping consumer.")
                        state.daily_limit_hit = True
                        # ❌ Nack and REQUEUE this message for the next session
                        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
                        ch.stop_consuming()
                        return # Stop processing
                        
                    # --- 2. Decode Message ---
                    try:
                        msg = json.loads(body.decode("utf-8"))
                    except json.JSONDecodeError:
                        msg = {"profile_url": body.decode("utf-8")}

                    profile_url = msg.get("profile_url")
                    company = msg.get("company", None)

                    if not profile_url:
                        log.warning(f"Skipping message with no profile_url: {msg}")
                        ch.basic_ack(delivery_tag=method.delivery_tag)
                        return

                    log.info(f"Processing profile: {profile_url} ({scraper.processed_today + 1}/{DAILY_PROCESS_LIMIT})")
                    random_browsing_action(scraper.driver)

                    # --- 3. Process Profile ---
                    name = profile_url.strip("/").split("/")[-1]
                    resume_found = scraper.find_resume_on_profile(profile_url)
                    
                    data = {
                        "name": name,
                        "link": profile_url,
                        "resume_found": resume_found,
                        "company": ObjectId(company) if company else None,
                        "updatedAt": datetime.datetime.now(pytz.timezone('Asia/Kolkata')),
                    }

                    upsert(scraper.jc_profiles, {"link": profile_url}, data)
                    log.info(f"Upserted data for {name}: Resume found: {resume_found}")
                    
                    scraper.processed_today += 1
                    human_sleep(10, 20)

                    # --- 4. Acknowledge ---
                    # ✅ Acknowledge after all processing is successful
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                    
                    # --- 5. Check Limit Again (after increment) ---
                    if scraper.processed_today >= DAILY_PROCESS_LIMIT:
                        log.warning(f"Daily limit ({DAILY_PROCESS_LIMIT}) hit after processing. Stopping.")
                        state.daily_limit_hit = True
                        ch.stop_consuming()

                except Exception as e:
                    log.error(f"Error in profile consumer: {e}")
                    # ❌ Nack and REQUEUE on failure
                    ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
                    # Stop this session to restart the driver
                    state.should_stop = True 
                    ch.stop_consuming()
            
            # Start consuming. This will block until limit is hit or an error occurs.
            log.info("Waiting for profile messages...")
            consume_from_queue("profiles_queue", callback=handle_profile)
            
            # If we're here, ch.stop_consuming() was called.
            # If it wasn't due to limit or error, it might be an empty queue.
            if not state.daily_limit_hit and not state.should_stop:
                log.info("Queue is empty. Pausing for 5 minutes before checking again.")
                # We can keep the same driver session.
                driver.quit()
                # time.sleep(300)
                # 'continue' will restart the 'try' block *with the same driver*
                # To force a relogin even on empty queue, move 'driver.quit()'
                # out of the 'finally' and put it here.
                # For now, we keep the session alive.
                
                # Let's force a relogin to be safe and mimic user behavior
                log.info("Forcing relogin after empty queue.")
                state.should_stop = True # Treat as a session stop

        except Exception as e:
            log.error(f"A fatal error occurred in profile loop: {e}. Restarting after delay.")
            time.sleep(60) # Wait 1 min on major error
            
        finally:
            if driver:
                log.info("Quitting driver for profile session.")
                driver.quit()

            # This logic runs *after* the driver is quit
            if state.daily_limit_hit:
                log.warning("Daily limit reached. Sleeping until tomorrow.")
                
                # Calculate wait time until midnight (from your original code)
                target_time = datetime.datetime.now(pytz.timezone('Asia/Kolkata')).replace(hour=0, minute=0, second=0, microsecond=0)
                now = datetime.datetime.now(pytz.timezone('Asia/Kolkata'))
                if now > target_time:
                    target_time += datetime.timedelta(days=1)
                
                # Add a 5-15 minute random buffer past midnight
                seconds_left = random.randint(21300, 21900) 
                
                _countdown_sleep(seconds_left)
                
                # Reset the global limit for the next session
                DAILY_PROCESS_LIMIT = random.randint(170, 230)
                log.info(f"New daily limit set to: {DAILY_PROCESS_LIMIT}")

            elif state.should_stop:
                # Stopped due to an error or empty queue
                log.warning("Session ended. Restarting after a 30-second delay.")
                time.sleep(30)
            else:
                # Consumer stopped for an unknown reason
                log.warning("Consumer stopped unexpectedly. Restarting after 60s.")
                time.sleep(60)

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

    try:
        if args.mode == "company":
            run_company_loop(args.session_id)
        elif args.mode == "profile":
            run_profile_loop(args.session_id)
            
    except KeyboardInterrupt:
        log.info("\nKeyboard interrupt detected. Shutting down gracefully.")
        # The 'finally' blocks inside the loop functions will have already
        # been executed during the exception's propagation, closing any
        # active driver.
        pass