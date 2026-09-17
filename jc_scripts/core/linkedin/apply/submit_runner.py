"""
CLI orchestrator for the submit pass. MANUALLY TRIGGERED ONLY — never add
this to a crontab. Queries ApplicationDraft{status:"approved"} (set only by
you, bulk-approving in the review-queue dashboard after reading the LLM's
answers) and, for each, re-fills the SAME stored answers (no fresh LLM
calls) and clicks the real Submit button via submit_walker.py — the one
module in apply/ allowed to do that.

v1 scope: Easy Apply only (see submit_walker.py). An approved draft whose
job has no Easy Apply is left "approved" untouched — external-ATS submit
isn't automated yet.

Run (single draft, headful, watch it):
    python -m jc_scripts.core.linkedin.apply.submit_runner \
        --profile 20 --only-draft-id <draft_id>

Run (small batch):
    python -m jc_scripts.core.linkedin.apply.submit_runner \
        --profile 20 --limit 3 --headless
"""

import argparse
import time
from datetime import datetime, timezone

from bson import ObjectId

from jc_scripts.core.db import get_jc_collection
from jc_scripts.core.debug import DebugRecorder, new_run
from jc_scripts.core.linkedin.apply.submit_walker import submit_easy_apply
from jc_scripts.core.linkedin.helpers.browser_helpers import create_driver, use_cookies_or_login
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.logger import log

jc_jobs = get_jc_collection("jobsconfirmed", "jobs")
jc_students = get_jc_collection("jobsconfirmed", "students")
jc_application_drafts = get_jc_collection("jobsconfirmed", "applicationdrafts")
jc_admin_profiles = get_jc_collection("jobsconfirmed", "admin_profiles")

CONSUMER_NAME = "easy_apply_submitter"


def _load_student(student_email: str):
    users = get_jc_collection("jobsconfirmed", "users")
    user = users.find_one({"email": student_email.lower()})
    if not user:
        raise ValueError(f"No user found with email {student_email}")
    student = jc_students.find_one({"user": user["_id"]})
    if not student:
        raise ValueError(f"No Student record for user {student_email}")
    return student


def _select_approved_drafts(student_id, only_draft_id: str, limit: int):
    if only_draft_id:
        draft = jc_application_drafts.find_one({"_id": ObjectId(only_draft_id), "student": student_id})
        return [draft] if draft else []
    return list(
        jc_application_drafts.find({"student": student_id, "status": "approved"}).sort("_id", 1).limit(limit)
    )


def run(profile: str, student_email: str, only_draft_id: str, limit: int, headless: bool, debug: bool):
    student = _load_student(student_email)
    drafts = _select_approved_drafts(student["_id"], only_draft_id, limit)
    if not drafts:
        log.info("No approved drafts found; nothing to submit")
        return
    log.info(f"Selected {len(drafts)} approved draft(s) to submit")

    max_wait_min = 30
    waited = 0
    while waited < max_wait_min:
        claimed = jc_admin_profiles.find_one_and_update(
            {"profile": profile, "status": {"$ne": "INACTIVE"}},
            {"$set": {"status": "INACTIVE", "last_used": datetime.utcnow(), "usage_type": CONSUMER_NAME, "updatedAt": datetime.utcnow()}},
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

    driver = None
    try:
        driver, options = create_driver(session_id=profile, headless=headless)
        if not use_cookies_or_login(driver, profile, options):
            log.error("Login failed; aborting run")
            return

        run_dir = new_run(CONSUMER_NAME) if debug else None
        recorder = DebugRecorder(driver, run_dir, CONSUMER_NAME) if run_dir else None

        for draft in drafts:
            job = jc_jobs.find_one({"_id": draft["job"]})
            if not job:
                log.warning(f"Draft {draft['_id']}: job {draft['job']} no longer exists — skipping")
                continue
            log.info(f"--- Submitting draft {draft['_id']} for job {job['_id']}: {job.get('job_title','')} ---")

            jc_application_drafts.update_one({"_id": draft["_id"]}, {"$set": {"status": "submitting", "updatedAt": datetime.now(timezone.utc)}})
            result = submit_easy_apply(driver, job, draft["answers"], recorder)
            log.info(f"Result: status={result['status']} error={result.get('error','')}")
            jc_application_drafts.update_one(
                {"_id": draft["_id"]},
                {"$set": {"status": result["status"], "draft_error": result.get("error", ""), "updatedAt": datetime.now(timezone.utc)}},
            )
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
    ap.add_argument("--profile", default="20")
    ap.add_argument("--student-email", default="amishsingh1210@gmail.com")
    ap.add_argument("--only-draft-id", default=None, help="Submit exactly one ApplicationDraft by _id")
    ap.add_argument("--limit", type=int, default=3)
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--debug", action="store_true")
    return ap.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    run(args.profile, args.student_email, args.only_draft_id, args.limit, args.headless, args.debug)
