"""
CLI orchestrator for the Easy Apply drafting harness. Claims profile 20 the
same way referral_messenger.py does (never a separate "personal" cookie
profile — see the plan correction of 2026-09-08: this IS the account
referral_messenger already automates daily, so it must share the same
claim/release cooldown gate rather than risk a second concurrent session).

Job selection here is a placeholder (most-recent-N scraped LinkedIn jobs not
yet drafted for this student) pending Phase 3's proper JobAlert/keyword-tied
query and daily-cap enforcement — this module's job today is proving out
easy_apply_walker.py end-to-end against real jobs, one browser session,
looping across all of them before quitting once at the end.

Run (single job, headful, watch it):
    python -m jc_scripts.core.linkedin.apply.draft_runner \
        --profile 20 --only-job-id <job_id>

Run (small batch):
    python -m jc_scripts.core.linkedin.apply.draft_runner \
        --profile 20 --limit 3 --headless
"""

import argparse
import time
from datetime import datetime, timedelta, timezone

from bson import ObjectId

from jc_scripts.core.db import get_jc_collection
from jc_scripts.core.debug import DebugRecorder, is_enabled as debug_enabled, new_run
from jc_scripts.core.linkedin.apply import easy_apply_walker
from jc_scripts.core.linkedin.helpers.browser_helpers import (
    cleanup_driver,
    create_driver,
    use_cookies_or_login,
)
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.logger import log

jc_jobs = get_jc_collection("jobsconfirmed", "jobs")
jc_students = get_jc_collection("jobsconfirmed", "students")
jc_applicant_profiles = get_jc_collection("jobsconfirmed", "applicantprofiles")
jc_application_drafts = get_jc_collection("jobsconfirmed", "applicationdrafts")
jc_admin_profiles = get_jc_collection("jobsconfirmed", "admin_profiles")

CONSUMER_NAME = "easy_apply_drafter"

# Confirmed live (2026-09-08): sorting by _id/createdAt desc with no floor let
# a 3-job batch fall through the exhausted fresh pool (all 10 undrafted
# LinkedIn jobs from the last 7 days were adhoc test docs already drafted
# today) straight to a real scraped batch from createdAt=2026-09-01 — 2/3
# were "no longer accepting applications" and 1/3 had been fully removed by
# LinkedIn. createdAt tracks real scrape time correctly (matches _id-desc
# ordering for genuine scraped batches); the missing piece was a hard floor,
# not a better sort key.
FRESHNESS_WINDOW_DAYS = 3

# Conservative ramp-up cap (plan §7) — total REAL drafts/day across ALL
# cron firings and manual runs combined, counted by ApplicationDraft.
# createdAt, not per-invocation. Only statuses that represent an actual
# completed draft count against it — skipped/failed/manual_required are the
# walker correctly bailing on a dead/unfillable job, not a real application,
# and don't consume the day's budget.
DAILY_DRAFT_CAP = 5
_REAL_DRAFT_STATUSES = ["drafted", "edited", "approved", "submitting", "submitted", "submit_failed"]

# 2026-09-09: restricted to Python-based roles only for now, per explicit
# instruction — filters the batch-selection query on job_title. Only
# affects normal batch selection; --only-job-id/--only-job-link (explicit
# manual targeting) are unaffected.
PYTHON_ONLY = True

# 2026-09-10: explicit instruction — never draft internship-titled postings.
EXCLUDE_INTERNSHIPS = True


def _load_student_and_profile(student_email: str):
    from jc_scripts.core.db import get_jc_collection as _gc

    users = _gc("jobsconfirmed", "users")
    user = users.find_one({"email": student_email.lower()})
    if not user:
        raise ValueError(f"No user found with email {student_email}")
    student = jc_students.find_one({"user": user["_id"]})
    if not student:
        raise ValueError(f"No Student record for user {student_email}")
    profile = jc_applicant_profiles.find_one({"student": student["_id"]}) or {}
    return student, profile


def _upsert_adhoc_job(job_link: str, job_title: str):
    """For testing against a job pulled straight from a live search, not yet
    in our scraped `jobs` collection. Upserts a minimal Job doc keyed by
    job_link so re-running doesn't create duplicates."""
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


def _select_jobs(student_id, only_job_id: str, limit: int, only_job_link: str = None, only_job_title: str = None):
    if only_job_link:
        return [_upsert_adhoc_job(only_job_link, only_job_title or "Untitled")]

    if only_job_id:
        job = jc_jobs.find_one({"_id": ObjectId(only_job_id)})
        return [job] if job else []

    already_drafted_job_ids = [
        d["job"] for d in jc_application_drafts.find({"student": student_id}, {"job": 1})
    ]
    cutoff = datetime.now(timezone.utc) - timedelta(days=FRESHNESS_WINDOW_DAYS)
    query = {
        "source": {"$regex": "linkedin", "$options": "i"},
        "_id": {"$nin": already_drafted_job_ids},
        "createdAt": {"$gte": cutoff},
    }
    title_conditions = []
    if PYTHON_ONLY:
        title_conditions.append({"job_title": {"$regex": "python", "$options": "i"}})
    if EXCLUDE_INTERNSHIPS:
        title_conditions.append({"job_title": {"$not": {"$regex": "intern", "$options": "i"}}})
    if title_conditions:
        query["$and"] = title_conditions
    jobs = list(jc_jobs.find(query).sort("_id", -1).limit(limit))
    if not jobs:
        log.warning(
            f"No undrafted LinkedIn jobs scraped in the last {FRESHNESS_WINDOW_DAYS}d — "
            "run the LinkedIn job fetch before retrying instead of falling back to older "
            "postings likely to be closed or removed by now."
        )
    return jobs


def run(profile: str, student_email: str, only_job_id: str, limit: int, headless: bool, debug: bool,
        only_job_link: str = None, only_job_title: str = None, override_daily_cap: bool = False):
    student, applicant_profile = _load_student_and_profile(student_email)
    resumes = applicant_profile.get("resumes", [])
    if not resumes:
        log.error(f"No resumes registered on ApplicantProfile for {student_email}; aborting")
        return

    # Hard-cap in code, not just the CLI --limit flag — per the original
    # plan's own stated safety principle, now actually enforced since this
    # runs unattended via cron 4x/day rather than only ever a
    # manually-watched one-off. Cheapest early-out: check before launching
    # Chrome at all. --only-job-id/--only-job-link (explicit manual single
    # tests) bypass this — the cap is for the automated batch-selection
    # path. --override-daily-cap is an explicit one-off manual override
    # (2026-09-10) — it does NOT change DAILY_DRAFT_CAP itself, so the
    # unattended cron keeps enforcing the standing 5/day limit regardless.
    if not only_job_id and not only_job_link and not override_daily_cap:
        start_of_day = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        today_count = jc_application_drafts.count_documents(
            {"student": student["_id"], "status": {"$in": _REAL_DRAFT_STATUSES}, "createdAt": {"$gte": start_of_day}}
        )
        if today_count >= DAILY_DRAFT_CAP:
            log.info(f"Daily draft cap ({DAILY_DRAFT_CAP}) already reached today ({today_count}); nothing to do")
            return
        limit = min(limit, DAILY_DRAFT_CAP - today_count)
    elif override_daily_cap:
        log.warning(f"Daily draft cap OVERRIDDEN for this manual run (requested limit={limit})")

    jobs = _select_jobs(student["_id"], only_job_id, limit, only_job_link, only_job_title)
    if not jobs:
        log.info("No candidate jobs found; nothing to do")
        return
    log.info(f"Selected {len(jobs)} candidate job(s)")

    max_wait_min = 30
    waited = 0
    while waited < max_wait_min:
        claimed = jc_admin_profiles.find_one_and_update(
            {"profile": profile, "status": {"$ne": "INACTIVE"}},
            {
                "$set": {
                    "status": "INACTIVE",
                    "last_used": datetime.utcnow(),
                    "usage_type": CONSUMER_NAME,
                    "updatedAt": datetime.utcnow(),
                }
            },
        )
        if claimed:
            log.info(f"Claimed account {profile} for {CONSUMER_NAME}")
            break
        log.warning(f"Account {profile} held by another consumer; waiting 1 min ({waited}/{max_wait_min})")
        time.sleep(60)
        waited += 1
    else:
        log.error(f"Could not claim account {profile} after {max_wait_min} min; abort")
        return

    batch_id = datetime.now(timezone.utc).strftime("batch_%Y%m%dT%H%M%S")
    driver = None
    max_launch_attempts = 5
    try:
        for attempt in range(1, max_launch_attempts + 1):
            try:
                driver, options = create_driver(session_id=profile, headless=headless)
                ok = use_cookies_or_login(driver, profile, options)
                if ok:
                    break
                log.warning(f"Login attempt {attempt}/{max_launch_attempts} returned False")
            except Exception as e:
                log.warning(f"Launch attempt {attempt}/{max_launch_attempts} failed: {e}")
            try:
                if driver is not None:
                    driver.quit()
            except Exception:
                pass
            driver = None
            if attempt < max_launch_attempts:
                backoff = 10 * (2 ** (attempt - 1))
                log.info(f"Backoff {backoff}s before next launch attempt")
                time.sleep(backoff)

        if driver is None:
            log.error("Could not launch/login after retries; aborting run")
            return

        run_dir = new_run(CONSUMER_NAME) if debug else None
        recorder = DebugRecorder(driver, run_dir, CONSUMER_NAME) if run_dir else None

        for job in jobs:
            job_title = job.get("job_title", "")
            log.info(f"--- Job {job['_id']}: {job_title} ---")
            result = easy_apply_walker.walk_job(driver, job, str(student["_id"]), applicant_profile, resumes, recorder)
            answer_summary = [
                f"{a.get('question_text','')!r}={a.get('drafted_answer','')!r}(conf={a.get('confidence','')})"
                for a in result.get("answers", [])
            ]
            log.info(
                f"Result: status={result['status']} answers={len(result.get('answers', []))} "
                f"error={result.get('error', '')} | {answer_summary}"
            )
            # Persist every outcome, including skips — otherwise a stale/closed
            # job with no ApplicationDraft doc gets re-selected and re-visited
            # by _select_jobs() on every future run.
            easy_apply_walker.save_application_draft(str(student["_id"]), str(job["_id"]), batch_id, result)
            human_sleep(120, 240)
    finally:
        if driver is not None:
            try:
                driver.quit()
            except Exception:
                pass
        jc_admin_profiles.update_one({"profile": profile}, {"$set": {"status": "ACTIVE", "updatedAt": datetime.utcnow()}})
        log.info(f"Released account {profile}")


def _parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="20", help="admin_profiles.profile id to use (shared with referral_messenger)")
    ap.add_argument("--student-email", default="amishsingh1210@gmail.com")
    ap.add_argument("--only-job-id", default=None, help="Draft exactly one job by Mongo _id")
    ap.add_argument("--only-job-link", default=None, help="Draft exactly one job by raw LinkedIn URL (not yet in our jobs collection)")
    ap.add_argument("--only-job-title", default=None, help="Title to store for --only-job-link (cosmetic)")
    ap.add_argument("--limit", type=int, default=3)
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--override-daily-cap", action="store_true",
                     help="Explicit manual override — bypasses DAILY_DRAFT_CAP for this run only")
    return ap.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    run(
        args.profile, args.student_email, args.only_job_id, args.limit, args.headless, args.debug,
        only_job_link=args.only_job_link, only_job_title=args.only_job_title,
        override_daily_cap=args.override_daily_cap,
    )
