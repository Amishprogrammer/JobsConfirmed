"""
Extract a job posting's full description text from an already-loaded job
detail page and cache it back onto the shared Job doc's `description`
field, via the same POST /api/client/jobs/ingest upsert the client's own
job-aggregation ingest already uses (it already accepts an optional
`description` field alongside the required job identity fields -- see
clientController.js's ingestJobs). No direct Mongo write from this
client-side module.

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


def cache_job_description(api_client, job_doc: dict, description: str, error: str = ""):
    """job_doc needs job_link/source/job_title/company/location/time_posted
    -- exactly the shape already passed around walk_job(), whether it came
    from GET /api/jobs or the local adhoc-job path. A blank description is
    still worth round-tripping (error is informational only; ingest_jobs
    has no separate error field, so it's just logged here) -- skips a
    write entirely if api_client is None (e.g. offline/standalone runs)."""
    if api_client is None:
        log.info("No api_client provided; skipping central description cache")
        return
    if error:
        log.warning(f"Job {job_doc.get('_id')}: description fetch error: {error}")
    if not description:
        return
    try:
        api_client.ingest_jobs([{
            "job_link": job_doc["job_link"],
            "source": job_doc.get("source", "linkedin"),
            "job_title": job_doc.get("job_title", ""),
            "company": job_doc.get("company", "unknown"),
            "location": job_doc.get("location", "unknown"),
            "time_posted": job_doc.get("time_posted") or datetime.now(timezone.utc).isoformat(),
            "description": description,
        }])
    except Exception as e:
        log.warning(f"Could not cache job description centrally for {job_doc.get('job_link')}: {e}")


def fetch_and_cache(api_client, driver, job_doc: dict, force: bool = False) -> str:
    """Standalone-usable: navigates to job_doc['job_link'] itself (for CLI
    testing). In production, easy_apply_walker.py calls
    fetch_job_description directly since it's already on the job page."""
    if not force and job_doc.get("description"):
        return job_doc["description"]

    driver.get(job_doc["job_link"])
    description = fetch_job_description(driver)
    error = "" if description else "description element not found"
    cache_job_description(api_client, job_doc, description, error)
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
        job_doc = {"_id": args.job_id, "job_link": args.job_link, "source": "linkedin"}
        description = fetch_and_cache(None, driver, job_doc, force=True)
        print(f"--- {len(description)} chars (central cache skipped -- no api_client in this standalone test) ---")
        print(description[:1000])
    finally:
        cleanup_driver(driver)
