"""
Indeed Job Scraper - Integrated with rabbitmq.Consumer
======================================================

Replaces old queue_helpers.consume_from_queue pattern with new rabbitmq.Consumer.

Usage:
    consumer = rabbitmq.Consumer("indeed_scraper_queue", process_indeed_message)
    consumer.run()

Or directly:
    python indeed_scraper.py
"""

import argparse
import re
import time
import json
import base64
from urllib.parse import parse_qs, urlparse, urljoin

import cloudscraper  # Replaces selenium/undetected_chromedriver
from parsel import Selector  # Replaces selenium's find_elements
from requests.exceptions import RequestException

from jc_scripts.core.db import get_jc_collection, safe_insert, upsert
from jc_scripts.core.logger import log
from jc_scripts.core.rabbitmq import Consumer
from jc_scripts.core.debug import new_run as _new_run, is_enabled as _debug_enabled, debug_event, capture_exception

# Base URL for resolving relative links
BASE_INDEED_URL = "https://in.indeed.com"

# ========================
# Database Collections
# ========================
jc_keywords = get_jc_collection('jobsconfirmed', 'keywords')
jc_jobs_data = get_jc_collection('jobsconfirmed', 'jobs')
jc_job_alert = get_jc_collection('jobsconfirmed', 'jobalerts')


# ========================
# Helper Functions
# ========================

def analyze_page_cloud(html: str, url: str, save_prefix="indeed_block"):
    """
    Analyzes static HTML from a failed request to diagnose blocking.
    """
    ts = int(time.time())
    filename = f"{save_prefix}_{ts}.html"
    
    try:
        with open(filename, "w", encoding="utf-8") as f:
            f.write(html)
    except Exception as e:
        log.error(f"Could not save block page HTML: {e}")

    lowered = html.lower()
    status_hint = "unknown"

    if "captcha" in lowered or "recaptcha" in lowered:
        status_hint = "captcha"
    elif "access denied" in lowered or "blocked" in lowered or "forbidden" in lowered:
        status_hint = "forbidden"
    elif "service temporarily unavailable" in lowered or "503" in lowered:
        status_hint = "service_challenge"
    elif "please enable javascript" in lowered:
        status_hint = "js_required"
    else:
        status_hint = "unknown_or_dynamic"

    log.warning(f"URL: {url}")
    log.warning(f"Likely block type: {status_hint}")
    log.warning(f"Saved block page to: {filename}")
    return status_hint


def handle_cloudflare_verification(session, html: str, current_url: str, keyword: str):
    """
    Detects Cloudflare or 'Additional Verification Required' pages and handles them.
    Simulates clicking checkbox + Return Home by resending requests.
    """
    lowered = html.lower()

    # Detect the block
    if (
        "additional verification required" in lowered
        or "cloudflare" in lowered
        or "ray id" in lowered
        or 'id="returnhome"' in lowered
    ):
        log.warning(f"[⚠] Cloudflare verification page detected at {current_url}")

        # Simulate 'Return Home' click
        home_url = "https://www.indeed.com/"
        try:
            session.get(home_url, timeout=10)
            log.info("[✔] Simulated Return Home click. Retrying search...")
        except Exception as e:
            log.error(f"Error visiting home page: {e}")
            return "blocked"

        # Rebuild the Indeed search URL for retry
        retry_url = build_indeed_url(keyword, "India", 0)
        time.sleep(5)
        try:
            response = session.get(retry_url, timeout=20)
            if "additional verification required" in response.text.lower():
                log.error("[❌] Still blocked after retry. Giving up for now.")
                analyze_page_cloud(response.text, retry_url)
                return "blocked"
            else:
                log.info("[✔] Successfully bypassed verification page. Resuming scraping.")
                return response.text  # return new HTML to continue scraping
        except Exception as e:
            log.error(f"Retry request failed: {e}")
            return "blocked"

    return None  # no verification detected


def safe_b64decode(data: str) -> dict:
    """Decode base64 (URL-safe) JSON payload safely from Indeed."""
    if not data:
        return {}
    data = data.replace("-", "+").replace("_", "/")
    missing_padding = len(data) % 4
    if missing_padding:
        data += "=" * (4 - missing_padding)
    try:
        decoded_bytes = base64.b64decode(data)
        decoded_str = decoded_bytes.decode("utf-8")
        return json.loads(decoded_str)
    except (base64.binascii.Error, json.JSONDecodeError) as e:
        log.error(f"Decoding error: {e}")
        return {"raw": data}


def parse_job_payload(body: dict) -> dict:
    """Parse the Indeed job payload from autoOpenTwoPaneViewjobResponse."""
    if not body:
        return {}
    base64_str = body.get("base64EncodedJson")
    return safe_b64decode(base64_str)


def build_indeed_url(keyword, location="India", start=0):
    """Builds the Indeed search URL."""
    base_url = (
        "https://in.indeed.com/jobs?"
        f"q={keyword}"
        f"&l={location}"
        f"&sc=0%3B"
        f"&radius=25"
        f"&sort=date"
        f"&fromage=1"
        f"&from=searchOnDesktopSerp"
        f"&start={start}"
    )
    return base_url


def extract_job_url(redirect_url):
    """
    Extracts the 'jk' parameter from a redirect URL and builds
    the canonical job URL.
    """
    parsed_url = urlparse(redirect_url)
    job_key = parse_qs(parsed_url.query).get('jk', [None])[0]
    if job_key:
        return f"https://in.indeed.com/viewjob?jk={job_key}"
    else:
        return None


# ========================
# Core Scraping Logic
# ========================

def collect_job_links_to_db(session, keyword_id='', page_number=0, page=''):
    """
    Fetches job links from a single Indeed page using cloudscraper and parsel,
    then recursively follows pagination.
    
    Returns True on success, "blocked" if blocked by Cloudflare, False on error.
    """
    if not session:
        log.error("Cloudscraper session not initialized.")
        return False

    keyword_doc = jc_keywords.find_one({'_id': keyword_id})
    if not keyword_doc:
        log.error(f"Keyword ID {keyword_id} not found.")
        return False
        
    keyword = keyword_doc.get('keyword', 'all')
    
    if not page:
        page_number = keyword_doc.get('indeed_page', 0)
        page = build_indeed_url(keyword, "India", page_number)
        upsert(jc_keywords, {'_id': keyword_id}, {'indeed_page': 0})

    log.info(f"Attempting to scrape page: {page}")

    try:
        # 1. Fetch the page using cloudscraper
        try:
            response = session.get(page, timeout=20)
            html = response.text
            cf_check = handle_cloudflare_verification(session, html, response.url, keyword)
            if cf_check == "blocked":
                return "blocked"
            elif isinstance(cf_check, str):  # We got fresh HTML after retry
                html = cf_check
            response.raise_for_status()
        except RequestException as e:
            log.error(f"Failed to fetch {page}: {e}")
            analyze_page_cloud(e.response.text if e.response else '', page)
            return False
        
        # 2. Parse the HTML content
        selector = Selector(text=html)

        # 3. Extract job cards
        job_cards = selector.css("td.resultContent")
        
        if not job_cards:
            log.warning("No job cards found on page.")
            analyze_page_cloud(html, response.url)
            # Check for redirection to homepage
            if response.url == 'https://in.indeed.com/':
                log.warning("Redirected to homepage. Ending scrape for this keyword.")
                return True
            # Handle auth-wall redirect
            if 'secure.indeed.com/auth' in response.url:
                log.error("Hit an auth wall. Cannot proceed without browser.")
                return "blocked"

        count = 0
        for card in job_cards:
            try:
                # Extract data using CSS selectors
                title = card.css("h2.jobTitle a span::attr(title)").get()
                if not title:
                    title = card.css("h2.jobTitle a span::text").get()
                
                company = card.css("span[data-testid='company-name']::text").get()
                location = card.css("div[data-testid='text-location']::text").get()
                
                # Get the relative redirect URL and make it absolute
                job_url_relative = card.css("h2.jobTitle a::attr(href)").get()
                redirect_url = urljoin(BASE_INDEED_URL, job_url_relative)
                
                # Use the existing helper to get the canonical URL
                job_url = extract_job_url(redirect_url)

                metadata_items = card.css("div.jobMetaDataGroup li.metadata div[data-testid='attribute_snippet_testid']::text").getall()
                metadata_texts = [item.strip() for item in metadata_items if item.strip()]
                metadata = " | ".join(metadata_texts) if metadata_texts else ''

                if not job_url:
                    continue  # Skip if we couldn't parse a valid job link

                # 4. Save to database
                job_id = safe_insert(jc_jobs_data, {'job_link': job_url, "source": "Indeed"}, {
                    "job_title": title.strip() if title else '',
                    "company": company.strip() if company else '',
                    "location": location.strip() if location else '',
                    "source": "Indeed",
                    "job_link": job_url,
                    "metadata": metadata
                })
                
                if not job_id:
                    job_id = jc_jobs_data.find_one({"job_link": job_url}).get('_id')
                
                job_alert = safe_insert(jc_job_alert, {'job': job_id, 'keyword': keyword_id}, {'job': job_id, 'keyword': keyword_id})
                
                if job_alert:
                    count += 1
            
            except Exception as e:
                log.error(f"Error parsing a job card: {e}")
                
        log.info(f"Inserted {count} new jobs for keyword '{keyword}'.")

        # 5. Handle Pagination
        next_page_link = selector.css("a[data-testid='pagination-page-next']::attr(href)").get()

        if not next_page_link:
            log.info(f"No 'next page' link found. Finished scraping for keyword '{keyword}'.")
            return True

        # Construct the next page URL
        next_page_url = urljoin(BASE_INDEED_URL, next_page_link)
        
        # Extract the 'start' param from the new URL
        try:
            parsed_next_url = urlparse(next_page_url)
            query_params = parse_qs(parsed_next_url.query)
            new_start_val = int(query_params.get('start', [0])[0])
            page_number = new_start_val
        except Exception as e:
            log.error(f"Could not parse 'start' from next page URL {next_page_url}: {e}")
            return True

        # Stop if we're finding too few jobs
        if count < 10:
            log.info(f'Count was less than 10 ({count}). Stopping pagination.')
            return True

        # 6. Recurse for the next page
        upsert(jc_keywords, {'_id': keyword_id}, {'indeed_page': int(page_number)})
        log.info(f"[+] Found next page. New 'start' is {page_number}. Continuing...")
        
        # Add a delay to be respectful to the server
        time.sleep(3) 
        
        return collect_job_links_to_db(
            session=session,
            keyword_id=keyword_id,
            page_number=page_number,
            page=next_page_url
        )

    except Exception as e:
        log.error(f"Critical error in scraping loop: {e}", exc_info=True)
        return False


def scrapper(session, keyword):
    """
    Main scraper orchestration function.
    Takes a cloudscraper session.
    
    Returns: True on success, "blocked" if blocked, False on error.
    """
    try:
        key_doc = jc_keywords.find_one({"keyword": keyword})
        if not key_doc:
            raise ValueError(f"Keyword '{keyword}' not found in keywords collection. Please insert it first.")
        
        key_id = key_doc.get("_id")
        last_page_num = key_doc.get("indeed_page", 0)
        
        log.info(f"Starting job collection for keyword: {keyword} (ID: {key_id}) from start={last_page_num}")
        
        # Start the recursive scraping process
        result = collect_job_links_to_db(session, key_id, last_page_num)
        
        return result
        
    except Exception as e:
        log.error(f"Error in scrapper: {e}", exc_info=True)
        return False


# ========================
# MESSAGE HANDLER (For rabbitmq.Consumer)
# ========================

def process_indeed_message(body, **kwargs):
    """
    Message handler for rabbitmq.Consumer.
    
    Returns: True to ACK, False to NACK.
    """
    session = None
    try:
        # Parse message
        try:
            if isinstance(body, bytes):
                message = json.loads(body.decode("utf-8"))
            else:
                message = json.loads(body)
        except json.JSONDecodeError as e:
            log.error(f"Invalid JSON in message: {e}")
            return True  # ACK invalid messages to prevent requeue

        keyword = message.get("keyword", "")
        
        if not keyword:
            log.error("No keyword provided in message")
            return True  # ACK
        
        log.info(f"[x] Received message for keyword: {keyword}")
        
        # Create a fresh session
        session = cloudscraper.CloudScraper()
        
        # Run the scraper
        result = scrapper(session, keyword)

        # Handle result
        if result == "blocked":
            log.warning("Session blocked by authwall or captcha. Restarting session and retrying once.")
            if session:
                session.close()
            time.sleep(5)
            
            # Retry once with a fresh session
            new_session = cloudscraper.CloudScraper()
            try:
                retry_result = scrapper(new_session, keyword)
                new_session.close()
                
                if retry_result == True or retry_result == "success":
                    log.info("Retry successful after session restart.")
                    return True  # ACK
                else:
                    log.error("Retry failed. Requeuing for later.")
                    return False  # NACK to requeue
            except Exception as e:
                log.error(f"Retry attempt failed: {e}")
                new_session.close()
                return False  # NACK

        elif result == True or result == "success":
            log.info(f"[✔] Successfully processed keyword: {keyword}")
            return True  # ACK

        else:
            log.error(f"Scraper returned error status for keyword: {keyword}.")
            return False  # NACK to requeue

    except Exception as e:
        log.error(f"Error processing message: {e}", exc_info=True)
        return False  # NACK to requeue

    finally:
        if session:
            try:
                session.close()
            except Exception as e:
                log.debug(f"Error closing session: {e}")


# ========================
# Test Mode
# ========================

def run_test():
    """Run the scraper for a single keyword for testing."""
    print("--- Running in Test Mode ---")
    keyword = input("Enter the keyword: ")
    if not keyword:
        keyword = "python developer"
        log.info(f"No keyword entered, using default: '{keyword}'")

    # Ensure keyword is in the DB
    key_doc = jc_keywords.find_one({'keyword': keyword})
    if not key_doc:
        log.info(f"Inserting '{keyword}' into keywords collection.")
        safe_insert(jc_keywords, {'keyword': keyword}, {'keyword': keyword, 'indeed_page': 0})
    else:
        # Reset page number for test
        upsert(jc_keywords, {'_id': key_doc['_id']}, {'indeed_page': 0})

    # Prepare fake message body
    data = {"keyword": keyword}
    json_string = json.dumps(data)
    body = json_string.encode('utf-8')
    
    # Call the handler directly for testing
    result = process_indeed_message(body=body)
    
    if result:
        print("✅ Test completed successfully")
    else:
        print("❌ Test failed")


# ========================
# Main Entry Point
# ========================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run RabbitMQ Indeed scraper consumer")
    parser.add_argument("--test", action="store_true", help="Run in local test mode without RabbitMQ")
    args = parser.parse_args()

    log.info("=" * 80)
    log.info("Starting Indeed Job Scraper - With rabbitmq.Consumer")
    log.info("=" * 80)

    if args.test:
        run_test()
    else:
        try:
            log.info("Starting RabbitMQ consumer...")
            
            # Create and run consumer
            consumer = Consumer(
                queue_name="indeed_scraper_queue",
                callable=process_indeed_message,
                manual_ack_nack=True,
                prefetch=1,
                durable=True,
                heartbeat=90,
                local_args={}
            )
            
            consumer.run()
            
        except KeyboardInterrupt:
            log.info("Consumer interrupted by user")
        except Exception as e:
            log.critical(f"Consumer failed to start: {e}")
        finally:
            log.info("Consumer shutting down.")