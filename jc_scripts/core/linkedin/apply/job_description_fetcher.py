"""
Extract a job posting's full description text from an already-loaded job
detail page and cache it on the Job doc (`description` /
`description_fetched_at` / `description_fetch_error`).

Deliberately NOT a standalone scan-time step (would slow down the existing
job_scanner.py cron pipeline) — this is called by easy_apply_walker.py
lazily, at apply-time, reusing the driver that's already on the job page.

Confirmed selectors (live DOM recon, 2026-09-08): LinkedIn serves at least
two different DOM variants for the same job depending on how the page was
reached (via search-result click vs. direct /jobs/view/<id>/ navigation, or
simply an A/B bucket) — one has a stable `#job-details` id, the other has
NO stable id at all (only rotating atomic-CSS class names) and must be
located via the "About the job" heading text instead. Both are tried.
"""

from datetime import datetime, timezone

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from jc_scripts.core.db import get_jc_collection
from jc_scripts.core.logger import log

# Tried in order; first one that resolves to non-empty text wins.
DESCRIPTION_SELECTORS = [
    (By.CSS_SELECTOR, "#job-details"),
    # No stable id in this variant — locate via the heading text, then walk
    # up to the shared container so sibling <p> elements are included too.
    (By.XPATH, "//h2[normalize-space()='About the job']/../.."),
]


def fetch_job_description(driver, timeout: float = 15.0) -> str:
    """Assumes driver is already on a /jobs/view/... page. Returns the
    description text, or "" if none of the known selectors ever resolve."""
    for by, selector in DESCRIPTION_SELECTORS:
        try:
            el = WebDriverWait(driver, timeout).until(EC.presence_of_element_located((by, selector)))
            text = (el.text or "").strip()
            if text:
                return text
        except TimeoutException:
            continue
    log.warning("job-details not found via any known selector")
    return ""


def cache_job_description(job_id, description: str, error: str = ""):
    jobs = get_jc_collection("jobsconfirmed", "jobs")
    from bson import ObjectId

    update = {
        "description_fetched_at": datetime.now(timezone.utc),
        "description_fetch_error": error,
    }
    if description:
        update["description"] = description
    jobs.update_one({"_id": ObjectId(job_id)}, {"$set": update})


def fetch_and_cache(driver, job_id, job_link: str, force: bool = False) -> str:
    """Standalone-usable: navigates to job_link itself (for CLI testing).
    In production, easy_apply_walker.py calls fetch_job_description directly
    since it's already on the job page."""
    from bson import ObjectId

    jobs = get_jc_collection("jobsconfirmed", "jobs")
    job = jobs.find_one({"_id": ObjectId(job_id)})
    if job and not force and job.get("description"):
        return job["description"]

    driver.get(job_link)
    description = fetch_job_description(driver)
    error = "" if description else "description element not found"
    cache_job_description(job_id, description, error)
    return description


def _parse_args():
    import argparse

    parser = argparse.ArgumentParser(description="Fetch and cache one job's description (standalone test).")
    parser.add_argument("--job-id", required=True)
    parser.add_argument("--job-link", required=True)
    parser.add_argument("--profile", default="20")
    parser.add_argument("--headless", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    import pickle

    from jc_scripts.core.linkedin.helpers.browser_helpers import create_driver, cleanup_driver
    from jc_scripts.core.platform_paths import cookies_file

    args = _parse_args()
    driver, _options = create_driver(session_id=f"jdfetch-{args.profile}", headless=args.headless)
    try:
        driver.get("https://www.linkedin.com/")
        with open(cookies_file(args.profile), "rb") as f:
            cookies = pickle.load(f)
        for c in cookies:
            c.pop("expiry", None)
            try:
                driver.add_cookie(c)
            except Exception:
                pass
        description = fetch_and_cache(driver, args.job_id, args.job_link, force=True)
        print(f"--- {len(description)} chars ---")
        print(description[:1000])
    finally:
        cleanup_driver(driver)
