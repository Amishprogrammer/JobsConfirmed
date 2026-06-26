"""Standalone LinkedIn job exporter.

Self-contained one-shot: loads a cookie pickle, runs a job search for a single
keyword (optionally restricted by experience level), scrapes visible job cards
across N pages, and writes the links + metadata to an Excel file.

No project imports — only `undetected-chromedriver`, `selenium`, `openpyxl`.
Drop this file on any machine that has those three packages + Chrome and
the matching `linkedin_cookies*.pkl`, and run it directly.

Install deps:
    pip install undetected-chromedriver selenium openpyxl

Run:
    python export_jobs_by_keyword.py \
        --keyword "python developer" \
        --cookies /path/to/linkedin_cookies20.pkl \
        --output ~/Downloads/python_developer_jobs.xlsx \
        --pages 5
"""

import argparse
import logging
import os
import pickle
import platform
import random
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import undetected_chromedriver as uc
from openpyxl import Workbook
from selenium.common.exceptions import (
    NoSuchElementException,
    NoSuchWindowException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.webdriver import WebDriver as _ChromeWebDriver
from selenium.webdriver.support import expected_conditions as EC

# Chrome 149 + uc on macOS: uc.Chrome.get_wrapped does
# `execute_script("return navigator.webdriver")` after every navigation. With
# --headless=new the window handle can be invalidated mid-nav (stub-tab churn,
# LinkedIn messaging redirects), causing NoSuchWindowException to bubble out of
# every driver.get(). Cookie-cloaking is already installed via CDP in __init__,
# so swap get back to vanilla Selenium's to skip the racy post-nav probe.
uc.Chrome.get = _ChromeWebDriver.get
from selenium.webdriver.support.ui import WebDriverWait


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("jobs_exporter")


def _detect_chrome_binary() -> str | None:
    sysname = platform.system().lower()
    candidates: list[str] = []
    if "darwin" in sysname:
        candidates += [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ]
    elif "linux" in sysname:
        candidates += [
            "/usr/bin/google-chrome",
            "/usr/bin/google-chrome-stable",
            "/usr/bin/chromium-browser",
            "/usr/bin/chromium",
            "/snap/bin/chromium",
        ]
    elif "windows" in sysname:
        candidates += [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None


def _detect_chrome_major_version(binary: str | None) -> int | None:
    if not binary:
        return None
    try:
        if platform.system().lower() == "darwin":
            out = subprocess.check_output([binary, "--version"], stderr=subprocess.STDOUT, text=True)
        elif platform.system().lower() == "windows":
            out = subprocess.check_output(
                ["wmic", "datafile", "where", f"name='{binary.replace(chr(92), chr(92)*2)}'",
                 "get", "Version", "/value"],
                stderr=subprocess.STDOUT, text=True,
            )
        else:
            out = subprocess.check_output([binary, "--version"], stderr=subprocess.STDOUT, text=True)
        m = re.search(r"(\d+)\.\d+\.\d+\.\d+", out)
        return int(m.group(1)) if m else None
    except Exception as e:
        log.warning(f"could not detect Chrome version: {e}")
        return None


def human_sleep(lo: float = 1.5, hi: float = 3.5) -> None:
    t = random.uniform(lo, hi)
    time.sleep(t)


def human_scroll(driver, steps: int = 5, delay=(1.0, 2.5)) -> None:
    for _ in range(steps):
        driver.execute_script(
            "window.scrollBy({top: window.innerHeight * 0.85, left: 0, behavior: 'smooth'});"
        )
        human_sleep(*delay)


def scroll_and_click_jobs(driver, iterations: int = 5, delay=(1.0, 3.0)) -> None:
    """Basic window scroller (kept for callers that just need a few nudges)."""
    for _ in range(iterations):
        try:
            driver.execute_script(
                "window.scrollBy({top: window.innerHeight, left: 0, behavior: 'instant'});"
            )
        except Exception:
            pass
        human_sleep(*delay)


def scroll_results_list_until_loaded(driver, max_scrolls: int = 40,
                                     stable_iters: int = 4,
                                     delay=(1.2, 2.4)) -> int:
    """Scroll the search-results list until every occludable `<li>` placeholder
    has been painted into a full job card. LinkedIn virtualizes the list:
    25 `<li data-occludable-job-id>` ship per page but only ~13 inner
    `<div data-job-id>` are painted at first; the rest hydrate on viewport hit.

    We count placeholder LIs (the stable upper bound) and iterate until the
    painted-DIV count catches up — scrolling each unpainted LI into view to
    trigger its intersection-observer.

    Returns the final painted-card count.
    """
    list_container_js = """
        return document.querySelector(
            'div.scaffold-layout__list, ul.scaffold-layout__list, '
            + 'div.scaffold-layout__list-container, .jobs-search-results-list, '
            + '.jobs-search-results__list'
        );
    """
    last_painted = 0
    stable = 0
    for i in range(max_scrolls):
        lis = driver.find_elements(By.XPATH, "//li[@data-occludable-job-id]")
        cards, _ = _find_cards(driver)
        painted = len(cards)
        target = len(lis) if lis else painted
        if painted >= target > 0:
            return painted
        if painted == last_painted and painted > 0:
            stable += 1
            if stable >= stable_iters:
                break
        else:
            stable = 0
            last_painted = painted
        # 1. Scroll the first *unpainted* li into view. An li is "unpainted"
        #    when its descendant `[data-job-id]` is missing.
        try:
            driver.execute_script(
                """
                var lis = document.querySelectorAll('li[data-occludable-job-id]');
                for (var i = 0; i < lis.length; i++) {
                    if (!lis[i].querySelector('[data-job-id]')) {
                        lis[i].scrollIntoView({block:'center', behavior:'instant'});
                        return i;
                    }
                }
                // All painted — push to bottom to surface the pagination control.
                if (lis.length) lis[lis.length-1].scrollIntoView({block:'end'});
                return -1;
                """
            )
        except Exception:
            pass
        # 2. Also bump the inner list container's scrollTop. New DOM uses
        #    div.scaffold-layout__list; old ul.scaffold-layout__list and the
        #    legacy *__list-container selector are kept as fallbacks.
        try:
            driver.execute_script(
                f"var el = (function(){{ {list_container_js} }})();"
                f"if(el){{el.scrollTop = el.scrollTop + Math.floor(el.clientHeight*0.9);}}"
            )
        except Exception:
            pass
        # 3. Window scroll as a final fallback (mobile/single-pane layouts).
        try:
            driver.execute_script(
                "window.scrollBy(0, Math.floor(window.innerHeight * 0.9));"
            )
        except Exception:
            pass
        human_sleep(*delay)
    return last_painted


def click_next_page(driver) -> bool:
    """Try every known next-page button selector. Returns True if clicked."""
    selectors = [
        (By.XPATH, "//button[@aria-label='View next page']"),
        (By.XPATH, "//button[normalize-space()='Next']"),
        (By.XPATH, "//button[contains(@aria-label,'Page') and not(@disabled)]/following-sibling::button[1]"),
        (By.XPATH, "//li[contains(@class,'artdeco-pagination__indicator--number') and contains(@class,'active')]/following-sibling::li[1]/button"),
        (By.CSS_SELECTOR, "button.artdeco-pagination__button--next:not(:disabled)"),
    ]
    # Bring the pagination control into view first.
    try:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        human_sleep(1, 2)
    except Exception:
        pass
    for by, sel in selectors:
        try:
            btn = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((by, sel)))
        except TimeoutException:
            continue
        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
            human_sleep(0.5, 1.2)
            try:
                btn.click()
            except Exception:
                driver.execute_script("arguments[0].click();", btn)
            return True
        except Exception:
            continue
    return False


def _build_options_export(headless: bool, binary: str | None):
    options = uc.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--remote-debugging-port=0")
    options.add_argument("--start-maximized")
    # `--disable-gpu` + `--headless=new` crashes Chrome 148 on macOS — headful only.
    if not headless:
        options.add_argument("--disable-gpu")
    if headless:
        options.add_argument("--headless=new")
    if binary:
        options.binary_location = binary
    return options


def build_driver(headless: bool):
    binary = _detect_chrome_binary()
    if not binary:
        log.warning("No Chrome binary auto-detected; uc will try its own search.")
    major = _detect_chrome_major_version(binary) if binary else None
    if major:
        log.info(f"Detected Chrome major version: {major}")

    def _make_kwargs(include_major: bool):
        # uc forbids reusing ChromeOptions across launches — rebuild each attempt.
        kw = {"options": _build_options_export(headless, binary)}
        if binary:
            kw["browser_executable_path"] = binary
        if major and include_major:
            kw["version_main"] = major
        return kw

    try:
        driver = uc.Chrome(**_make_kwargs(include_major=True))
    except Exception as e:
        log.warning(f"Primary launch failed ({e}); retrying without version_main")
        driver = uc.Chrome(**_make_kwargs(include_major=False))
    log.info("Chrome launched")
    # LinkedIn search/job pages occasionally take >120 s to reply on a cold
    # Chrome. Bump the chromedriver client timeout so a slow page does not
    # nuke the whole run.
    try:
        driver.command_executor._client_config.timeout = 300
    except Exception:
        pass
    return driver


def login_with_cookies(driver, cookies_path: str) -> bool:
    if not os.path.exists(cookies_path):
        log.error(f"Cookies file not found: {cookies_path}")
        return False
    driver.get("https://www.linkedin.com/")
    human_sleep(2, 4)
    with open(cookies_path, "rb") as fh:
        cookies = pickle.load(fh)
    for c in cookies:
        c.pop("expiry", None)
        try:
            driver.add_cookie(c)
        except Exception as e:
            log.warning(f"skipped cookie: {e}")
    driver.refresh()
    human_sleep(8, 12)
    if any(x in driver.current_url for x in ("/feed", "/mynetwork", "/jobs")):
        log.info("Cookie login successful")
        return True
    log.error(f"Cookie login failed; landed on {driver.current_url}")
    return False


# Two URL shapes that LinkedIn currently serves:
#   /jobs/search/         — canonical list view. The left pane renders all
#                            cards in the result page and is what the project's
#                            job_scanner.py uses successfully.
#   /jobs/search-results/ — detail-first variant. Without a `currentJobId`
#                            param it's effectively empty; with one it shows
#                            only the right-pane detail.
# We use /jobs/search/ so the entire visible page IS the list.
SEARCH_URL_TMPL = (
    "https://www.linkedin.com/jobs/search/"
    "?geoId={geo_id}&{experience}{latest}{under10}"
    "keywords={kw}&origin=JOB_SEARCH_PAGE_KEYWORD_HISTORY&sortBy=DD&refresh=true"
)


def _scrape_card(card) -> dict | None:
    try:
        job_id = card.get_attribute("data-job-id")
        if not job_id or not job_id.isdigit():
            return None
        link = f"https://www.linkedin.com/jobs/view/{job_id}"
        ease_apply = "easy apply" in (card.get_attribute("innerHTML") or "").lower()
        title = company = location = "N/A"
        try:
            t_el = card.find_element(
                By.XPATH,
                ".//div[contains(@class,'artdeco-entity-lockup__title') "
                "or contains(@class,'job-card-job-posting-card-wrapper__title')]",
            )
            try:
                title = t_el.find_element(By.CSS_SELECTOR, ".visually-hidden").text.strip()
            except Exception:
                title = t_el.text.strip()
        except Exception:
            pass
        try:
            company = card.find_element(By.CSS_SELECTOR, ".artdeco-entity-lockup__subtitle").text.strip()
        except Exception:
            pass
        try:
            location = card.find_element(By.CSS_SELECTOR, ".artdeco-entity-lockup__caption").text.strip()
        except Exception:
            pass
        posted = ""
        try:
            time_el = card.find_element(By.CSS_SELECTOR, "time")
            posted = time_el.text.strip()
        except Exception:
            pass
        return {
            "job_id": job_id,
            "title": title,
            "company": company,
            "location": location,
            "posted": posted,
            "easy_apply": ease_apply,
            "url": link,
        }
    except StaleElementReferenceException:
        return None
    except Exception:
        return None


# Cascading card selectors. LinkedIn shifts these every few months; we try
# the most-recent first, then older fallbacks. First match per page wins.
CARD_SELECTORS = [
    (By.XPATH, "//div[@data-job-id]"),
    (By.XPATH, "//div[@data-occludable-job-id]"),
    (By.XPATH, "//li[@data-occludable-job-id]"),
    (By.XPATH, "//li[contains(@class,'jobs-search-results__list-item')]"),
    (By.XPATH, "//li[contains(@class,'scaffold-layout__list-item') and .//a[contains(@href,'/jobs/view/')]]"),
    (By.XPATH, "//div[contains(@class,'job-card-container')]"),
    (By.XPATH, "//a[contains(@href,'/jobs/view/')]/ancestor::*[self::li or self::div][1]"),
]


def _find_cards(driver):
    for by, sel in CARD_SELECTORS:
        try:
            els = driver.find_elements(by, sel)
        except Exception:
            els = []
        if els:
            return els, sel
    return [], None


def _wait_for_any_card(driver, timeout: float) -> str | None:
    end = time.time() + timeout
    while time.time() < end:
        els, sel = _find_cards(driver)
        if els:
            return sel
        time.sleep(0.5)
    return None


def _scrape_card_generic(card) -> dict | None:
    """Generic card scraper: try data-job-id attr first, fall back to job link href."""
    try:
        job_id = card.get_attribute("data-job-id") or card.get_attribute("data-occludable-job-id") or ""
        if not job_id or not job_id.isdigit():
            # Pull from job-view href instead.
            try:
                anchors = card.find_elements(By.XPATH, ".//a[contains(@href,'/jobs/view/')]")
                if anchors:
                    href = anchors[0].get_attribute("href") or ""
                    m = re.search(r"/jobs/view/(\d+)", href)
                    if m:
                        job_id = m.group(1)
            except Exception:
                pass
        if not job_id or not job_id.isdigit():
            return None
        link = f"https://www.linkedin.com/jobs/view/{job_id}"
        ease_apply = "easy apply" in (card.get_attribute("innerHTML") or "").lower()
        title = company = location = "N/A"
        title_xps = [
            ".//div[contains(@class,'artdeco-entity-lockup__title') "
            "or contains(@class,'job-card-job-posting-card-wrapper__title')]",
            ".//a[contains(@href,'/jobs/view/')]//span[@aria-hidden='true']",
            ".//a[contains(@href,'/jobs/view/')]",
        ]
        for xp in title_xps:
            try:
                el = card.find_element(By.XPATH, xp)
                try:
                    title = el.find_element(By.CSS_SELECTOR, ".visually-hidden").text.strip()
                except Exception:
                    title = el.text.strip()
                if title:
                    break
            except Exception:
                continue
        company_xps = [
            ".//div[contains(@class,'artdeco-entity-lockup__subtitle')]",
            ".//span[contains(@class,'job-card-container__primary-description')]",
            ".//*[contains(@class,'company-name')]",
        ]
        for xp in company_xps:
            try:
                el = card.find_element(By.XPATH, xp)
                if el.text.strip():
                    company = el.text.strip()
                    break
            except Exception:
                continue
        location_xps = [
            ".//div[contains(@class,'artdeco-entity-lockup__caption')]",
            ".//li[contains(@class,'job-card-container__metadata-item')]",
        ]
        for xp in location_xps:
            try:
                el = card.find_element(By.XPATH, xp)
                if el.text.strip():
                    location = el.text.strip()
                    break
            except Exception:
                continue
        posted = ""
        try:
            time_el = card.find_element(By.CSS_SELECTOR, "time")
            posted = time_el.text.strip()
        except Exception:
            pass
        return {
            "job_id": job_id,
            "title": title,
            "company": company,
            "location": location,
            "posted": posted,
            "easy_apply": ease_apply,
            "url": link,
        }
    except StaleElementReferenceException:
        return None
    except Exception:
        return None


def _dump_debug(driver, debug_dir: str, label: str) -> None:
    if not debug_dir:
        return
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", label)[:60]
    sub = os.path.join(debug_dir, safe)
    os.makedirs(sub, exist_ok=True)
    try:
        with open(os.path.join(sub, "url.txt"), "w") as f:
            f.write(f"URL: {driver.current_url}\nTITLE: {driver.title}\n")
    except Exception as e:
        log.warning(f"debug url.txt failed: {e}")
    try:
        with open(os.path.join(sub, "page.html"), "w", encoding="utf-8") as f:
            f.write(driver.page_source)
    except Exception as e:
        log.warning(f"debug page.html failed: {e}")
    try:
        driver.save_screenshot(os.path.join(sub, "screenshot.png"))
    except Exception as e:
        log.warning(f"debug screenshot failed: {e}")


def _parse_posted_within(spec: str) -> int:
    """Parse a window spec like '30m', '24h', '7d' into seconds. Returns 0
    when spec is empty or unrecognized.
    """
    s = (spec or "").strip().lower()
    if not s:
        return 0
    m = re.fullmatch(r"(\d+)\s*([smhd])", s)
    if not m:
        return 0
    n = int(m.group(1))
    unit = m.group(2)
    mult = {"s": 1, "m": 60, "h": 3600, "d": 86400}[unit]
    return n * mult


def collect_jobs(driver, keyword: str, geo_id: str, experience_levels: list,
                 latest: bool, under10: bool, max_pages: int,
                 debug_dir: str = "", posted_within: str = "") -> list[dict]:
    rows: list[dict] = []
    seen: set[str] = set()
    tpr_secs = _parse_posted_within(posted_within)
    if tpr_secs > 0:
        latest_flag = f"f_TPR=r{tpr_secs}&"
    elif latest:
        latest_flag = "f_TPR=r1800&"
    else:
        latest_flag = ""
    under_flag = "f_EA=true&" if under10 else ""
    kw_param = "%20".join(keyword.strip().split())

    levels = experience_levels or [None]
    for lvl in levels:
        exp_flag = f"f_E={lvl}&" if lvl else ""
        url = SEARCH_URL_TMPL.format(
            geo_id=geo_id, experience=exp_flag, latest=latest_flag,
            under10=under_flag, kw=kw_param,
        )
        log.info(f"Searching exp={lvl or 'any'}: {url}")
        driver.get(url)
        # Longer initial wait: list view (canonical /jobs/search/) does an
        # async XHR for the result set after first paint. 8-15s is the typical
        # window. If we scrape too early we only see skeleton <li> placeholders
        # with no job-view anchors.
        human_sleep(8, 15)
        log.info(f"  landed at: {driver.current_url}  | title='{driver.title}'")
        _dump_debug(driver, debug_dir, f"exp_{lvl or 'any'}_initial")
        # Nudge lazy-loader.
        scroll_and_click_jobs(driver, iterations=3, delay=(1, 2))
        matched_sel = _wait_for_any_card(driver, timeout=45)
        if not matched_sel:
            log.warning(f"No job cards detected at exp={lvl or 'any'} after 30s; skipping")
            _dump_debug(driver, debug_dir, f"exp_{lvl or 'any'}_no_cards")
            continue
        log.info(f"  card selector matched: {matched_sel}")

        page = 0
        while page < max_pages:
            page += 1
            log.info(f"[exp={lvl or 'any'}] page {page}/{max_pages} | total so far={len(rows)}")
            # Scroll the inner results list until lazy-load is exhausted on
            # this page. LinkedIn only paints ~7 cards initially; rest stream
            # in as the last card hits the viewport.
            final_count = scroll_results_list_until_loaded(driver)
            human_sleep(2, 4)
            cards, _ = _find_cards(driver)
            log.info(f"  cards visible after scroll: {len(cards)} (stable at {final_count})")
            _dump_debug(driver, debug_dir, f"exp_{lvl or 'any'}_page_{page}")
            new_on_page = 0
            for card in cards:
                row = _scrape_card_generic(card)
                if not row:
                    continue
                if row["job_id"] in seen:
                    continue
                seen.add(row["job_id"])
                rows.append(row)
                new_on_page += 1
            log.info(f"  added {new_on_page} new rows (total unique: {len(rows)})")

            if not click_next_page(driver):
                log.info("  no next page available; stopping pagination")
                break
            human_sleep(3, 6)
    return rows

def write_xlsx(rows: list[dict], path: str, keyword: str) -> None:
    path = os.path.expanduser(path)
    parent = os.path.dirname(path) or "."
    os.makedirs(parent, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = (keyword[:25] or "jobs").replace(":", "_")
    headers = ["job_id", "title", "company", "location", "posted",
               "easy_apply", "url"]
    ws.append(headers)
    for r in rows:
        ws.append([r.get(h, "") for h in headers])
    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx)
        ws.column_dimensions[cell.column_letter].width = max(12, min(60, len(h) + 18))
    wb.save(path)
    log.info(f"Wrote {len(rows)} rows → {path}")


def parse_args():
    ap = argparse.ArgumentParser(
        description="LinkedIn job exporter: cookie-login → keyword search → Excel out."
    )
    ap.add_argument("--keyword", default="",
                    help="Job search keyword (single), e.g. 'python developer'. "
                         "Use --keywords for multiple in one run.")
    ap.add_argument("--keywords", default="",
                    help="Comma-separated keyword list, e.g. 'python,python developer'. "
                         "When set, the script scrapes each keyword in one "
                         "browser session, writes one xlsx per keyword, upserts "
                         "into the jobs + jobalerts collections, and sends a "
                         "single consolidated email.")
    ap.add_argument("--cookies", required=True,
                    help="Path to a linkedin cookie pickle (e.g. linkedin_cookies20.pkl)")
    ap.add_argument("--output", default="~/Downloads/linkedin_jobs.xlsx",
                    help="Output .xlsx path")
    ap.add_argument("--pages", type=int, default=5,
                    help="Max paginated results pages per experience level")
    ap.add_argument("--geo-id", default="102713980",
                    help="LinkedIn geo id (default 102713980 = India)")
    ap.add_argument("--experience-levels", default="",
                    help="Comma-separated f_E values, e.g. '1,2'. Empty = any level.")
    ap.add_argument("--latest", action="store_true",
                    help="Restrict to jobs posted in the last 30 min (shortcut for --posted-within=30m)")
    ap.add_argument("--posted-within", default="",
                    help="Restrict to jobs posted within this window. Accepts "
                         "values like '30m', '6h', '24h', '7d'. Overrides --latest. "
                         "Maps to LinkedIn's f_TPR=r<seconds>.")
    ap.add_argument("--under10", action="store_true",
                    help="Restrict to < 10 applicants (easy apply tier)")
    ap.add_argument("--headless", action="store_true", default=False)
    ap.add_argument("--debug-dir", default="",
                    help="If set, dump page.html + screenshot + url.txt per search-results page here.")
    ap.add_argument("--email-to", default="",
                    help="Comma-separated recipient list. If set, the produced "
                         ".xlsx is emailed to these addresses as an attachment.")
    ap.add_argument("--email-subject", default="",
                    help="Override email subject. Default: auto-generated from "
                         "keyword + experience + date.")
    return ap.parse_args()


def _upsert_jobs_and_alerts(rows, search_keyword, exp_levels):
    """Upsert scraped rows into the `jobs` collection and create `jobalerts`
    tied to `search_keyword`. Idempotent (safe_insert dedupes by job_link and
    by full alert document). Returns (new_jobs, new_alerts) counts.

    Mirrors the Insthyre/Indeed scanners' DB-write contract so the product UI
    surfaces LinkedIn-sourced jobs the same way (jobs feed + per-keyword alert
    rollup in metricController).
    """
    from jc_scripts.core.db import get_jc_collection, safe_insert
    jc_jobs = get_jc_collection("jobsconfirmed", "jobs")
    jc_keywords = get_jc_collection("jobsconfirmed", "keywords")
    jc_jobs_alerts = get_jc_collection("jobsconfirmed", "jobalerts")

    kw_lower = (search_keyword or "").lower().strip()
    if not kw_lower:
        log.warning("Empty keyword passed to _upsert_jobs_and_alerts; skipping alerts")
        kid = None
    else:
        keyword_doc = jc_keywords.find_one({"keyword": kw_lower})
        kid = (keyword_doc.get("_id") if keyword_doc
               else safe_insert(jc_keywords, {"keyword": kw_lower},
                                {"keyword": kw_lower}))

    exp_for_alert = int(min(exp_levels)) if exp_levels else 0

    new_jobs = new_alerts = 0
    for r in rows:
        link = r.get("url") or r.get("job_link") or ""
        if not link:
            continue
        job_doc = {
            "job_title": r.get("title"),
            "job_link": link,
            "location": r.get("location"),
            "source": "LinkedIn",
            "company": (r.get("company") or "").lower(),
        }
        job_id = safe_insert(jc_jobs, {"job_link": link}, job_doc)
        if job_id:
            new_jobs += 1
        else:
            existing = jc_jobs.find_one({"job_link": link})
            job_id = existing.get("_id") if existing else None

        if not job_id or not kid:
            continue
        alert = {"keyword": kid, "job": job_id, "experience": exp_for_alert}
        if safe_insert(jc_jobs_alerts, alert, alert):
            new_alerts += 1
    return new_jobs, new_alerts


def _per_keyword_output(base_output: str, keyword: str) -> str:
    """Derive a per-keyword xlsx path from the user's --output template.

    Honors literal `{kw}` placeholder if present; otherwise injects the slug
    before the .xlsx extension so concurrent keywords don't overwrite each other.
    """
    kw_slug = keyword.replace(" ", "_").replace("/", "_")
    base_output = os.path.expanduser(base_output)
    if "{kw}" in base_output:
        return base_output.replace("{kw}", kw_slug)
    if base_output.lower().endswith(".xlsx"):
        root, ext = os.path.splitext(base_output)
        return f"{root}_{kw_slug}{ext}"
    return f"{base_output}_{kw_slug}.xlsx"


def main():
    args = parse_args()

    # Accept either --keyword (single) or --keywords (comma-sep). At least one
    # required; if both, --keywords wins.
    if args.keywords.strip():
        keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]
    elif args.keyword.strip():
        keywords = [args.keyword.strip()]
    else:
        log.error("Provide --keyword or --keywords")
        return

    levels = [int(x) for x in args.experience_levels.split(",") if x.strip().isdigit()] or []
    log.info("=" * 80)
    log.info(f"keywords={keywords} | cookies={args.cookies} | pages={args.pages} "
             f"| exp={levels or 'any'}")
    log.info("=" * 80)

    driver = build_driver(headless=args.headless)
    attachments: list = []
    summaries: list = []  # (keyword, scraped, new_jobs, new_alerts, out_path)
    try:
        if not login_with_cookies(driver, args.cookies):
            log.error("Login failed; abort")
            return
        for kw in keywords:
            log.info(f"=== keyword='{kw}' ===")
            rows = collect_jobs(
                driver, kw, args.geo_id, levels,
                args.latest, args.under10, args.pages,
                debug_dir=args.debug_dir,
                posted_within=args.posted_within,
            )
            out_path = _per_keyword_output(args.output, kw)
            write_xlsx(rows, out_path, kw)

            new_jobs = new_alerts = 0
            try:
                new_jobs, new_alerts = _upsert_jobs_and_alerts(rows, kw, levels)
                log.info(f"DB upsert: keyword='{kw}' new_jobs={new_jobs} "
                         f"new_alerts={new_alerts}")
            except Exception as db_e:
                log.error(f"DB upsert failed for keyword='{kw}': {db_e}")

            attachments.append(out_path)
            summaries.append((kw, len(rows), new_jobs, new_alerts, out_path))

        # Single consolidated email — one mail for all keywords run this fire.
        if args.email_to and attachments:
            recipients = [e.strip() for e in args.email_to.split(",") if e.strip()]
            if recipients:
                from datetime import datetime as _dt
                from jc_scripts.core.global_helpers.mailers import send_email_with_attachment
                today = _dt.now().strftime("%Y-%m-%d")
                exp_label = (",".join(str(x) for x in levels)) if levels else "any"
                subject = args.email_subject or (
                    f"LinkedIn jobs · {', '.join(keywords)} · exp {exp_label} · {today}"
                )
                body_lines = [
                    "Daily LinkedIn jobs export.",
                    "",
                    f"  Experience: {exp_label}",
                    f"  Window:     {args.posted_within or 'any'}",
                    f"  Date:       {today}",
                    "",
                    "Per-keyword stats:",
                ]
                for kw, scraped, nj, na, p in summaries:
                    body_lines.append(
                        f"  {kw}: scraped={scraped} new_jobs={nj} new_alerts={na}"
                    )
                body_lines.append("")
                body_lines.append("Sheets attached.")
                body = "\n".join(body_lines)

                ok = send_email_with_attachment(
                    to_emails=recipients,
                    subject=subject,
                    body=body,
                    attachments=attachments,
                )
                if ok:
                    log.info(f"Mailed {len(attachments)} sheets to: "
                             f"{', '.join(recipients)}")
                else:
                    log.error(f"Email send failed for {recipients}")
    finally:
        try:
            driver.quit()
        except Exception:
            pass


if __name__ == "__main__":
    main()
