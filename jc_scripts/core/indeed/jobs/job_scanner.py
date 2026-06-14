"""
Indeed Job Scraper - Integrated with rabbitmq.Consumer
======================================================

Two execution modes:

  1. Consumer (default):
        python job_scanner.py
        python job_scanner.py --once          # process one message and exit

  2. One-shot scrape (skips RabbitMQ):
        python job_scanner.py --keyword "python developer"
        python job_scanner.py --keyword "data engineer" --location "Bangalore" \\
            --fromage 7 --max-pages 5 --rate 2

The one-shot mode bypasses the queue but still upserts into MongoDB exactly
like the consumer path. Useful for backfills and local debugging.
"""

import argparse
import os
import re
import time
import json
import base64
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse, urljoin, quote_plus

import cloudscraper  # kept for fallback / compat
from parsel import Selector
from requests.exceptions import RequestException

# curl_cffi bypasses Cloudflare's TLS/JA3 fingerprint check by impersonating
# real Chrome at the TLS handshake level. cloudscraper can't do this in 2026.
try:
    from curl_cffi import requests as _curl_cffi_requests
    _HAS_CURL_CFFI = True
except ImportError:
    _curl_cffi_requests = None
    _HAS_CURL_CFFI = False


def make_indeed_session():
    """Return a session-like object that bypasses CF. Prefers curl_cffi; falls
    back to cloudscraper. Both expose `.get(url, timeout=...)` + `.close()`."""
    if _HAS_CURL_CFFI:
        return _curl_cffi_requests.Session(impersonate="chrome")
    return make_indeed_session()

from jc_scripts.core.db import get_jc_collection, safe_insert, upsert
from jc_scripts.core.logger import log
from jc_scripts.core.platform_paths import project_root
from jc_scripts.core.rabbitmq import Consumer
from jc_scripts.core.global_helpers.captcha_solver import solve_captcha

BASE_INDEED_URL = "https://in.indeed.com"
DEFAULT_BLOCK_DIR = os.path.join(project_root(), "debug", "indeed_blocks")

jc_keywords = get_jc_collection('jobsconfirmed', 'keywords')
jc_jobs_data = get_jc_collection('jobsconfirmed', 'jobs')
jc_job_alert = get_jc_collection('jobsconfirmed', 'jobalerts')


@dataclass
class ScrapeConfig:
    """Per-run scrape parameters. Defaults match the historical hardcoded values."""
    location: str = "India"
    fromage: int = 1            # last N days (Indeed `fromage` param)
    radius: int = 25            # miles
    sort: str = "date"
    max_pages: int = 0          # 0 = unlimited
    rate: float = 3.0           # seconds between pages
    block_dir: str = DEFAULT_BLOCK_DIR
    min_new_per_page: int = 10  # early-exit threshold; keeps daily reruns cheap


def analyze_page_cloud(html: str, url: str, block_dir: str = DEFAULT_BLOCK_DIR,
                       save_prefix: str = "indeed_block") -> str:
    """Persist a blocked-looking page and return a coarse classification."""
    os.makedirs(block_dir, exist_ok=True)
    ts = int(time.time())
    filename = os.path.join(block_dir, f"{save_prefix}_{ts}.html")

    try:
        with open(filename, "w", encoding="utf-8") as f:
            f.write(html)
    except Exception as e:
        log.error(f"Could not save block page HTML: {e}")

    lowered = html.lower()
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


def handle_cloudflare_verification(session, html: str, current_url: str,
                                   keyword: str, cfg: ScrapeConfig):
    """
    Detect Cloudflare / 'Additional Verification Required' pages and try a single
    bypass by clicking 'Return Home' then re-requesting the search.

    Returns:
        - None: no verification detected
        - "blocked": detected and bypass failed
        - <str>: fresh HTML after a successful retry
    """
    lowered = html.lower()

    if not (
        "additional verification required" in lowered
        or "cloudflare" in lowered
        or "ray id" in lowered
        or 'id="returnhome"' in lowered
    ):
        return None

    log.warning(f"[⚠] Cloudflare verification page detected at {current_url}")

    # Detect challenge type. Indeed's static-page wraps the type in a JS literal:
    #   window.INDEED_CLOUDFLARE_STATIC_PAGE={PAGE_TYPE:"captcha", ...}
    # Cloudflare managed/turnstile challenges (cType:'managed') cannot be solved
    # by OCR — they're JS-compute fingerprint challenges. ddddocr only helps if
    # the challenge embeds a static <img src="data:image/...base64,...">.
    page_type_match = re.search(r'PAGE_TYPE\s*:\s*"([^"]+)"', html)
    page_type = page_type_match.group(1) if page_type_match else "unknown"
    is_managed = "cType: 'managed'" in html or "_cf_chl_opt" in html
    log.info(f"[cf] page_type={page_type} managed={is_managed}")

    # Try image-OCR path first — cheap, may succeed on legacy text captchas.
    captcha_img = re.search(
        r'<img[^>]+src="(data:image/(?:png|jpe?g|gif);base64,[^"]+)"[^>]*'
        r'(?:id="captcha"|class="[^"]*captcha[^"]*"|alt="[^"]*captcha[^"]*")',
        html, re.IGNORECASE)
    if captcha_img:
        try:
            text = solve_captcha(captcha_img.group(1))
            if text:
                log.info(f"[cf] ddddocr solved captcha: {text!r}")
                # NB: submitting requires posting to the challenge form; many
                # CF deployments use a CSRF token + signature we don't have.
                # We still log the solve in case the caller wants to POST.
            else:
                log.warning("[cf] ddddocr returned empty result")
        except Exception as e:
            log.error(f"[cf] captcha solve failed: {e}")
    elif is_managed:
        log.warning("[cf] Managed challenge detected — ddddocr cannot solve "
                    "(JS-compute fingerprint, not OCR). Need browser-driven path.")

    home_url = "https://www.indeed.com/"
    try:
        session.get(home_url, timeout=10)
        log.info("[✔] Simulated Return Home click. Retrying search...")
    except Exception as e:
        log.error(f"Error visiting home page: {e}")
        return "blocked"

    retry_url = build_indeed_url(keyword, cfg, start=0)
    time.sleep(5)
    try:
        response = session.get(retry_url, timeout=20)
        if "additional verification required" in response.text.lower():
            log.error("[❌] Still blocked after retry. Giving up for now.")
            analyze_page_cloud(response.text, retry_url, cfg.block_dir)
            return "blocked"
        log.info("[✔] Successfully bypassed verification page. Resuming scraping.")
        return response.text
    except Exception as e:
        log.error(f"Retry request failed: {e}")
        return "blocked"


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


def build_indeed_url(keyword: str, cfg: ScrapeConfig, start: int = 0) -> str:
    """Build the Indeed search URL using a ScrapeConfig. URL-encodes user-supplied fields."""
    return (
        "https://in.indeed.com/jobs?"
        f"q={quote_plus(keyword)}"
        f"&l={quote_plus(cfg.location)}"
        f"&sc=0%3B"
        f"&radius={cfg.radius}"
        f"&sort={cfg.sort}"
        f"&fromage={cfg.fromage}"
        f"&from=searchOnDesktopSerp"
        f"&start={start}"
    )


def extract_job_url(redirect_url: str):
    """Extract the 'jk' parameter from a redirect URL and build the canonical job URL."""
    parsed_url = urlparse(redirect_url)
    job_key = parse_qs(parsed_url.query).get('jk', [None])[0]
    if job_key:
        return f"https://in.indeed.com/viewjob?jk={job_key}"
    return None


def _parse_cards(selector: Selector, keyword_id) -> tuple:
    """Parse all job cards. Returns (parsed_count, new_alerts_count)."""
    job_cards = selector.css("td.resultContent")
    parsed = 0
    new_alerts = 0

    for card in job_cards:
        try:
            # Indeed renamed h2.jobTitle → h3.jobTitle in 2026. Try both.
            title = (card.css("h3.jobTitle a span::attr(title)").get()
                     or card.css("h3.jobTitle a span::text").get()
                     or card.css("h2.jobTitle a span::attr(title)").get()
                     or card.css("h2.jobTitle a span::text").get())
            company = card.css("span[data-testid='company-name']::text").get()
            location = card.css("div[data-testid='text-location']::text").get()

            job_url_relative = (card.css("h3.jobTitle a::attr(href)").get()
                                or card.css("h2.jobTitle a::attr(href)").get())
            redirect_url = urljoin(BASE_INDEED_URL, job_url_relative)
            job_url = extract_job_url(redirect_url)

            metadata_items = card.css(
                "div.jobMetaDataGroup li.metadata "
                "div[data-testid='attribute_snippet_testid']::text"
            ).getall()
            metadata = " | ".join(i.strip() for i in metadata_items if i.strip())

            if not job_url:
                continue
            parsed += 1

            job_id = safe_insert(jc_jobs_data, {'job_link': job_url, "source": "Indeed"}, {
                "job_title": title.strip() if title else '',
                "company": company.strip() if company else '',
                "location": location.strip() if location else '',
                "source": "Indeed",
                "job_link": job_url,
                "metadata": metadata,
            })
            if not job_id:
                existing = jc_jobs_data.find_one({"job_link": job_url})
                if not existing:
                    log.error(f"Job vanished between insert and lookup: {job_url}")
                    continue
                job_id = existing.get('_id')

            alert = safe_insert(
                jc_job_alert, {'job': job_id, 'keyword': keyword_id},
                {'job': job_id, 'keyword': keyword_id}
            )
            if alert:
                new_alerts += 1
        except Exception as e:
            log.error(f"Error parsing a job card: {e}")

    return parsed, new_alerts


def collect_job_links_to_db(session, keyword_id, cfg: ScrapeConfig,
                            start_page: int = 0, start_url: str = ""):
    """
    Iteratively walk Indeed result pages. Returns True on success,
    "blocked" if blocked, False on hard error.
    """
    if not session:
        log.error("Cloudscraper session not initialized.")
        return False

    keyword_doc = jc_keywords.find_one({'_id': keyword_id})
    if not keyword_doc:
        log.error(f"Keyword ID {keyword_id} not found.")
        return False

    keyword = keyword_doc.get('keyword', 'all')
    page_number = start_page
    page_url = start_url or build_indeed_url(keyword, cfg, page_number)

    if not start_url:
        upsert(jc_keywords, {'_id': keyword_id}, {'indeed_page': 0})

    pages_done = 0
    while True:
        log.info(f"Scraping page: {page_url}")

        try:
            try:
                response = session.get(page_url, timeout=20)
                html = response.text
                cf_check = handle_cloudflare_verification(session, html, response.url, keyword, cfg)
                if cf_check == "blocked":
                    return "blocked"
                if isinstance(cf_check, str):
                    html = cf_check
                response.raise_for_status()
            except RequestException as e:
                log.error(f"Failed to fetch {page_url}: {e}")
                analyze_page_cloud(e.response.text if e.response else '', page_url, cfg.block_dir)
                return False

            selector = Selector(text=html)
            if not selector.css("td.resultContent"):
                log.warning("No job cards found on page.")
                analyze_page_cloud(html, response.url, cfg.block_dir)
                if response.url == 'https://in.indeed.com/':
                    log.warning("Redirected to homepage. Ending scrape for this keyword.")
                    return True
                if 'secure.indeed.com/auth' in response.url:
                    log.error("Hit an auth wall. Cannot proceed without browser.")
                    return "blocked"
                return True

            parsed, new_alerts = _parse_cards(selector, keyword_id)
            log.info(f"Page parsed={parsed} new_alerts={new_alerts} keyword='{keyword}'")

            pages_done += 1
            if cfg.max_pages and pages_done >= cfg.max_pages:
                log.info(f"Reached --max-pages={cfg.max_pages}. Stopping.")
                return True

            next_link = selector.css("a[data-testid='pagination-page-next']::attr(href)").get()
            if not next_link:
                log.info(f"No 'next page' link. Done with '{keyword}'.")
                return True

            if new_alerts < cfg.min_new_per_page:
                log.info(
                    f"new_alerts={new_alerts} < min_new_per_page={cfg.min_new_per_page}. "
                    "Stopping pagination (incremental early-exit)."
                )
                return True

            next_page_url = urljoin(BASE_INDEED_URL, next_link)
            try:
                new_start = int(parse_qs(urlparse(next_page_url).query).get('start', [0])[0])
            except Exception as e:
                log.error(f"Could not parse 'start' from {next_page_url}: {e}")
                return True

            page_number = new_start
            upsert(jc_keywords, {'_id': keyword_id}, {'indeed_page': int(page_number)})
            page_url = next_page_url
            log.info(f"[+] Next page start={page_number}")
            time.sleep(cfg.rate)

        except Exception as e:
            log.error(f"Critical error in scraping loop: {e}", exc_info=True)
            return False


def scrapper(session, keyword: str, cfg: ScrapeConfig = None):
    """Look up keyword, then walk all pages. Returns True/False/"blocked"."""
    cfg = cfg or ScrapeConfig()
    try:
        key_doc = jc_keywords.find_one({"keyword": keyword})
        if not key_doc:
            raise ValueError(
                f"Keyword '{keyword}' not found in keywords collection. Insert it first."
            )

        key_id = key_doc.get("_id")
        last_page_num = key_doc.get("indeed_page", 0)
        log.info(f"Starting collection for '{keyword}' (id={key_id}) start={last_page_num}")
        return collect_job_links_to_db(session, key_id, cfg, start_page=last_page_num)
    except Exception as e:
        log.error(f"Error in scrapper: {e}", exc_info=True)
        return False


def process_indeed_message(body, **kwargs):
    """RabbitMQ message handler. Returns True to ACK, False to NACK."""
    cfg = kwargs.get("cfg") or ScrapeConfig()
    session = None
    try:
        try:
            message = json.loads(body.decode("utf-8") if isinstance(body, bytes) else body)
        except json.JSONDecodeError as e:
            log.error(f"Invalid JSON in message: {e}")
            return True

        keyword = message.get("keyword", "")
        if not keyword:
            log.error("No keyword provided in message")
            return True

        log.info(f"[x] Received message for keyword: {keyword}")
        session = make_indeed_session()
        result = scrapper(session, keyword, cfg)

        if result == "blocked":
            log.warning("Session blocked. Restarting and retrying once.")
            try:
                session.close()
            except Exception:
                pass
            time.sleep(5)

            new_session = make_indeed_session()
            try:
                retry_result = scrapper(new_session, keyword, cfg)
                return retry_result is True or retry_result == "success"
            finally:
                try:
                    new_session.close()
                except Exception:
                    pass

        if result is True or result == "success":
            log.info(f"[✔] Successfully processed keyword: {keyword}")
            return True

        log.error(f"Scraper returned error status for keyword: {keyword}")
        return False
    except Exception as e:
        log.error(f"Error processing message: {e}", exc_info=True)
        return False
    finally:
        if session:
            try:
                session.close()
            except Exception as e:
                log.debug(f"Error closing session: {e}")


def run_one_shot(keyword: str, cfg: ScrapeConfig):
    """Scrape a single keyword end-to-end without RabbitMQ. Auto-inserts keyword if missing."""
    log.info(f"=== One-shot scrape: keyword='{keyword}' cfg={cfg} ===")

    key_doc = jc_keywords.find_one({'keyword': keyword})
    if not key_doc:
        log.info(f"Inserting '{keyword}' into keywords collection.")
        safe_insert(jc_keywords, {'keyword': keyword}, {'keyword': keyword, 'indeed_page': 0})
    else:
        upsert(jc_keywords, {'_id': key_doc['_id']}, {'indeed_page': 0})

    session = make_indeed_session()
    try:
        result = scrapper(session, keyword, cfg)
    finally:
        try:
            session.close()
        except Exception:
            pass

    if result is True or result == "success":
        log.info("✅ One-shot scrape completed successfully")
        return 0
    log.error(f"❌ One-shot scrape failed: result={result}")
    return 1


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Indeed job scraper — consumer + one-shot CLI")
    p.add_argument("--keyword", help="Scrape this keyword once and exit (skips RabbitMQ)")
    p.add_argument("--location", default="India", help="Indeed `l` param (default: India)")
    p.add_argument("--fromage", type=int, default=1,
                   help="Indeed `fromage` (last N days; default 1)")
    p.add_argument("--radius", type=int, default=25, help="Search radius in miles (default 25)")
    p.add_argument("--sort", default="date", choices=["date", "relevance"], help="Sort order")
    p.add_argument("--max-pages", type=int, default=0,
                   help="Stop after N pages (0 = unlimited)")
    p.add_argument("--rate", type=float, default=3.0,
                   help="Seconds between pages (default 3)")
    p.add_argument("--min-new-per-page", type=int, default=10,
                   help="Stop paginating once a page yields fewer than N new alerts. "
                        "Set to 0 to disable early-exit.")
    p.add_argument("--block-dir", default=DEFAULT_BLOCK_DIR,
                   help=f"Dir for blocked-page HTML dumps (default: {DEFAULT_BLOCK_DIR})")
    p.add_argument("--once", action="store_true",
                   help="Consumer mode: process exactly one message then exit")
    p.add_argument("--test", action="store_true",
                   help="[deprecated] Interactive prompt for a keyword. Prefer --keyword.")
    return p


def _cfg_from_args(args) -> ScrapeConfig:
    return ScrapeConfig(
        location=args.location,
        fromage=args.fromage,
        radius=args.radius,
        sort=args.sort,
        max_pages=args.max_pages,
        rate=args.rate,
        block_dir=args.block_dir,
        min_new_per_page=args.min_new_per_page,
    )


def _run_once(cfg: ScrapeConfig) -> int:
    """Pull exactly one message off the queue (sync basic_get), process, then exit."""
    import pika
    from jc_scripts.core.indeed.queue_helpers import connection_params

    log.info("--once: fetching a single message from indeed_scraper_queue")
    conn = pika.BlockingConnection(pika.ConnectionParameters(**connection_params))
    try:
        ch = conn.channel()
        ch.queue_declare(queue="indeed_scraper_queue", durable=True)
        method, _props, body = ch.basic_get(queue="indeed_scraper_queue", auto_ack=False)
        if method is None:
            log.info("Queue is empty. Nothing to do.")
            return 0

        ok = process_indeed_message(body, cfg=cfg)
        if ok:
            ch.basic_ack(delivery_tag=method.delivery_tag)
            log.info("[✔] ACKed message")
            return 0
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
        log.warning("[!] NACKed message (requeued)")
        return 1
    finally:
        try:
            conn.close()
        except Exception:
            pass


def _run_consumer(cfg: ScrapeConfig):
    log.info("Starting RabbitMQ consumer (long-running)...")

    def _handler(body, **kw):
        return process_indeed_message(body, cfg=cfg, **kw)

    consumer = Consumer(
        queue_name="indeed_scraper_queue",
        callable=_handler,
        manual_ack_nack=True,
        prefetch=1,
        durable=True,
        heartbeat=90,
        local_args={},
    )
    consumer.run()


if __name__ == "__main__":
    args = _build_parser().parse_args()
    cfg = _cfg_from_args(args)

    log.info("=" * 80)
    log.info("Indeed Job Scraper")
    log.info("=" * 80)

    if args.keyword:
        raise SystemExit(run_one_shot(args.keyword, cfg))

    if args.test:
        kw = input("Enter the keyword: ").strip() or "python developer"
        raise SystemExit(run_one_shot(kw, cfg))

    if args.once:
        raise SystemExit(_run_once(cfg))

    try:
        _run_consumer(cfg)
    except KeyboardInterrupt:
        log.info("Consumer interrupted by user")
    except Exception as e:
        log.critical(f"Consumer failed: {e}", exc_info=True)
    finally:
        log.info("Consumer shutting down.")
