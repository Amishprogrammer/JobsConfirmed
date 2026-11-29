"""
THROWAWAY: read-only live search to collect a handful of fresh Easy-Apply
job links + titles, then upsert them as ad-hoc Job docs so draft_runner's
normal (most-recent-by-_id) selection query picks them up in one session.
No clicking Apply, no interaction beyond scrolling a search results list.
"""

import time
from datetime import datetime

import pickle

from selenium.webdriver.common.by import By

from datetime import timezone

from jc_scripts.core.db import get_jc_collection
from jc_scripts.core.linkedin.helpers.browser_helpers import create_driver, cleanup_driver
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.platform_paths import cookies_file

PROFILE = "20"
KEYWORDS = ["devops engineer"]

jc_admin_profiles = get_jc_collection("jobsconfirmed", "admin_profiles")
jc_jobs = get_jc_collection("jobsconfirmed", "jobs")


def _upsert_adhoc_job(job_link: str, job_title: str):
    """Inlined here (was previously imported from draft_runner.py) --
    draft_runner.py no longer touches Mongo directly at all as of its
    client/API refactor, but this THROWAWAY recon script is explicitly
    central-tooling (claims the shared admin_profiles pool directly, same
    as before) and keeps its own small direct-Mongo upsert rather than
    going through the client-facing jobs/ingest endpoint."""
    now = datetime.now(timezone.utc)
    jc_jobs.update_one(
        {"job_link": job_link},
        {
            "$set": {"job_title": job_title, "source": "linkedin", "location": "unknown", "updatedAt": now},
            "$setOnInsert": {"time_posted": now, "company": "unknown", "createdAt": now},
        },
        upsert=True,
    )
    return jc_jobs.find_one({"job_link": job_link})


def _claim():
    for _ in range(5):
        claimed = jc_admin_profiles.find_one_and_update(
            {"profile": PROFILE, "status": {"$ne": "INACTIVE"}},
            {"$set": {"status": "INACTIVE", "last_used": datetime.utcnow(), "usage_type": "easy_apply_drafter", "updatedAt": datetime.utcnow()}},
        )
        if claimed:
            return True
        time.sleep(30)
    return False


def _release():
    jc_admin_profiles.update_one({"profile": PROFILE}, {"$set": {"status": "ACTIVE", "updatedAt": datetime.utcnow()}})


def main():
    if not _claim():
        print("Could not claim account, aborting")
        return
    driver, _options = create_driver(session_id=f"collect-{PROFILE}", headless=True)
    try:
        driver.get("https://www.linkedin.com/")
        with open(cookies_file(PROFILE), "rb") as f:
            cookies = pickle.load(f)
        for c in cookies:
            c.pop("expiry", None)
            try:
                driver.add_cookie(c)
            except Exception:
                pass

        collected = []
        for kw in KEYWORDS:
            url = f"https://www.linkedin.com/jobs/search/?keywords={kw.replace(' ', '%20')}&f_AL=true"
            driver.get(url)
            human_sleep(3, 4)
            cards = driver.find_elements(By.CSS_SELECTOR, "a.job-card-container__link, a.job-card-list__title")
            if not cards:
                cards = driver.find_elements(By.XPATH, "//a[contains(@href,'/jobs/view/')]")
            seen = set()
            for c in cards[:3]:
                href = (c.get_attribute("href") or "").split("?")[0]
                title = (c.text or "Untitled").strip().split("\n")[0]
                if href and href not in seen:
                    seen.add(href)
                    collected.append((href, title))
            print(f"{kw}: {len(seen)} links")

        for href, title in collected:
            job = _upsert_adhoc_job(href, title)
            print(f"upserted {job['_id']} | {title} | {href}")
    finally:
        cleanup_driver(driver)
        _release()


if __name__ == "__main__":
    main()
