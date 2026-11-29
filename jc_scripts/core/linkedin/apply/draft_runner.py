"""
CLI orchestrator for the Easy Apply drafting harness -- client-side
version, meant to run on a single student's own machine as part of the
desktop app's eventual Python sidecar.

Automates exactly ONE student's own LinkedIn session; there is no shared
"admin_profiles" account pool to claim/release here (the earlier
central-fleet version shared an account the same way referral_messenger.py
does -- a desktop install has no fleet to share, just this one student's
own browser session). All backend interaction goes through ApiClient (see
jc_scripts.service.api_client), authenticated as this student's own JWT --
no direct Mongo/MinIO access anywhere in this module.

LinkedIn session: reused from a local cookie file
(jc_scripts.core.linkedin.helpers.browser_helpers.use_local_session) keyed
by this student's own JobsConfirmed email. This module NEVER attempts a
LinkedIn login itself -- if there's no valid local session yet, run
linkedin_session_setup.py once first (it opens a real, visible browser
window and waits for the student to log in however LinkedIn asks; their
password never touches this codebase).

Job selection here is still a placeholder (most-recent-N LinkedIn jobs
matching a title filter, not yet drafted for this student) pending a
proper JobAlert/keyword-tied query -- same caveat the original version
carried, just now filtered client-side against GET /api/jobs since that
route (rightly) exposes far less querying power than a raw Mongo query
would.

First run on a machine (once, opens a visible LinkedIn login window):
    python -m jc_scripts.core.linkedin.helpers.linkedin_session_setup \
        --email you@example.com

Run (single job, headful, watch it):
    python -m jc_scripts.core.linkedin.apply.draft_runner \
        --email you@example.com --only-job-id <job_id>

Run (small batch, headless):
    python -m jc_scripts.core.linkedin.apply.draft_runner \
        --email you@example.com --limit 3 --headless
"""

import argparse
import getpass
import time
from datetime import datetime, timedelta, timezone

from jc_scripts.core.debug import DebugRecorder, is_enabled as debug_enabled, new_run
from jc_scripts.core.linkedin.apply import easy_apply_walker, resume_extractor
from jc_scripts.core.linkedin.helpers.browser_helpers import (
    cleanup_driver,
    create_driver,
    use_local_session,
)
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.logger import log
from jc_scripts.core.platform_paths import local_profile_id
from jc_scripts.service.api_client import ApiClient, ApiError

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

# Conservative ramp-up cap (plan §7) — total REAL drafts/day for this
# student, counted by ApplicationDraft.createdAt. Only statuses that
# represent an actual completed draft count against it — skipped/failed/
# manual_required are the walker correctly bailing on a dead/unfillable
# job, not a real application, and don't consume the day's budget.
DAILY_DRAFT_CAP = 5
_REAL_DRAFT_STATUSES = ["drafted", "edited", "approved", "submitting", "submitted", "submit_failed"]

# 2026-09-09: restricted to Python-based roles only for now, per explicit
# instruction — filters the batch-selection query on job_title. Only
# affects normal batch selection; --only-job-id/--only-job-link (explicit
# manual targeting) are unaffected.
PYTHON_ONLY = True

# 2026-09-10: explicit instruction — never draft internship-titled postings.
EXCLUDE_INTERNSHIPS = True

# How many pages of GET /api/jobs to scan (at 50/page) before giving up on
# finding `limit` fresh, undrafted, filter-matching candidates. GET
# /api/jobs has no createdAt-range or id-exclusion filter (unlike the old
# direct Mongo query), so freshness/dedup/internship filtering all happen
# client-side over whatever the source+q filters narrow the list to.
_MAX_SCAN_PAGES = 10
_PAGE_SIZE = 50


def _job_title_matches_filters(job_title: str) -> bool:
    title = (job_title or "").lower()
    if PYTHON_ONLY and "python" not in title:
        return False
    if EXCLUDE_INTERNSHIPS and "intern" in title:
        return False
    return True


def _already_drafted_job_ids(api_client: ApiClient) -> set:
    """Every job id this student has ANY draft record for, regardless of
    status — status="all" is the sentinel applicationDraftController.js's
    listDrafts supports specifically for this dedup check, added as part
    of this same refactor."""
    ids = set()
    page = 1
    while True:
        resp = api_client.list_application_drafts(status="all", page=page, limit=100)
        for d in resp.get("drafts", []):
            job_ref = d.get("job")
            job_id = job_ref.get("_id") if isinstance(job_ref, dict) else job_ref
            if job_id:
                ids.add(str(job_id))
        total_pages = resp.get("totalPages", 1)
        if page >= total_pages:
            break
        page += 1
    return ids


def _count_todays_real_drafts(api_client: ApiClient) -> int:
    start_of_day = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    count = 0
    page = 1
    while True:
        resp = api_client.list_application_drafts(status="all", page=page, limit=100)
        drafts = resp.get("drafts", [])
        for d in drafts:
            created_at = d.get("createdAt")
            if not created_at or d.get("status") not in _REAL_DRAFT_STATUSES:
                continue
            try:
                created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                continue
            if created >= start_of_day:
                count += 1
        total_pages = resp.get("totalPages", 1)
        if page >= total_pages:
            break
        page += 1
    return count


def _select_jobs(api_client: ApiClient, only_job_id: str, limit: int,
                  only_job_link: str = None, only_job_title: str = None):
    if only_job_link:
        ingest_result = api_client.ingest_jobs([{
            "job_title": only_job_title or "Untitled",
            "source": "linkedin",
            "company": "unknown",
            "location": "unknown",
            "job_link": only_job_link,
            "time_posted": datetime.now(timezone.utc).isoformat(),
        }])
        results = ingest_result.get("results") or []
        if not results:
            log.error(f"Could not ingest adhoc job {only_job_link}: {ingest_result}")
            return []
        return [api_client.get_job(results[0]["id"])["job"]]

    if only_job_id:
        try:
            return [api_client.get_job(only_job_id)["job"]]
        except ApiError as e:
            log.error(f"Could not fetch job {only_job_id}: {e}")
            return []

    already_drafted = _already_drafted_job_ids(api_client)
    cutoff = datetime.now(timezone.utc) - timedelta(days=FRESHNESS_WINDOW_DAYS)

    selected = []
    page = 1
    while len(selected) < limit and page <= _MAX_SCAN_PAGES:
        resp = api_client.get_jobs(
            page=page, limit=_PAGE_SIZE, source="linkedin",
            q="python" if PYTHON_ONLY else None,
        )
        jobs = resp.get("jobs", [])
        if not jobs:
            break
        for job in jobs:
            if len(selected) >= limit:
                break
            if str(job.get("_id")) in already_drafted:
                continue
            if not _job_title_matches_filters(job.get("job_title", "")):
                continue
            created_at = job.get("createdAt")
            try:
                created = datetime.fromisoformat(created_at.replace("Z", "+00:00")) if created_at else None
            except (ValueError, AttributeError):
                created = None
            if created is not None and created < cutoff:
                # Jobs are returned newest-first (_id desc), so once we hit
                # one older than the freshness window, everything after it
                # on this and later pages is older still — stop scanning.
                jobs = []
                break
            selected.append(job)
        if not jobs or page >= resp.get("totalPages", 1):
            break
        page += 1

    if not selected:
        log.warning(
            f"No undrafted LinkedIn jobs scraped in the last {FRESHNESS_WINDOW_DAYS}d matching filters — "
            "run the job aggregation step before retrying instead of falling back to older "
            "postings likely to be closed or removed by now."
        )
    return selected


def _resumes_with_local_text(api_client: ApiClient) -> list:
    """ApplicantProfile.resumes[] no longer carries resume_text centrally
    (see resume_extractor.py's client-side rewrite: extracted text is
    cached locally, not synced back to the shared record) — so merge in
    this machine's own local cache by label before handing resumes to
    easy_apply_walker.walk_job(), which reads resume_text off whichever
    entry resume_selector.select_resume() picks."""
    profile_resp = api_client.get_applicant_profile()
    applicant_profile = profile_resp.get("data") or {}
    resumes = applicant_profile.get("resumes", [])
    if not resumes:
        return applicant_profile, resumes

    extracted = resume_extractor.extract_and_cache_profile_resumes(api_client)
    text_by_label = {r["label"]: r["text"] for r in extracted}
    for resume in resumes:
        resume["resume_text"] = text_by_label.get(resume.get("label"), resume.get("resume_text", ""))
    return applicant_profile, resumes


def run(api_client: ApiClient, only_job_id: str, limit: int, headless: bool, debug: bool,
        only_job_link: str = None, only_job_title: str = None, override_daily_cap: bool = False):
    student_resp = api_client.get_student_profile()
    student = student_resp.get("student") or {}
    student_email = student.get("email")
    if not student_email:
        log.error("Could not resolve the logged-in student's own profile; aborting")
        return

    applicant_profile, resumes = _resumes_with_local_text(api_client)
    if not resumes:
        log.error(f"No resumes registered on ApplicantProfile for {student_email}; aborting")
        return

    # Hard-cap in code, not just the CLI --limit flag — per the original
    # plan's own stated safety principle. --only-job-id/--only-job-link
    # (explicit manual single tests) bypass this — the cap is for the
    # automated batch-selection path. --override-daily-cap is an explicit
    # one-off manual override; it does NOT change DAILY_DRAFT_CAP itself.
    if not only_job_id and not only_job_link and not override_daily_cap:
        today_count = _count_todays_real_drafts(api_client)
        if today_count >= DAILY_DRAFT_CAP:
            log.info(f"Daily draft cap ({DAILY_DRAFT_CAP}) already reached today ({today_count}); nothing to do")
            return
        limit = min(limit, DAILY_DRAFT_CAP - today_count)
    elif override_daily_cap:
        log.warning(f"Daily draft cap OVERRIDDEN for this manual run (requested limit={limit})")

    jobs = _select_jobs(api_client, only_job_id, limit, only_job_link, only_job_title)
    if not jobs:
        log.info("No candidate jobs found; nothing to do")
        return
    log.info(f"Selected {len(jobs)} candidate job(s)")

    profile_id = local_profile_id(student_email)
    batch_id = datetime.now(timezone.utc).strftime("batch_%Y%m%dT%H%M%S")
    driver = None
    max_launch_attempts = 3
    try:
        for attempt in range(1, max_launch_attempts + 1):
            try:
                driver, options = create_driver(session_id=profile_id, headless=headless)
                break
            except Exception as e:
                log.warning(f"Browser launch attempt {attempt}/{max_launch_attempts} failed: {e}")
                driver = None
                if attempt < max_launch_attempts:
                    backoff = 10 * attempt
                    log.info(f"Backoff {backoff}s before next launch attempt")
                    time.sleep(backoff)

        if driver is None:
            log.error("Could not launch a browser after retries; aborting run")
            return

        if not use_local_session(driver, profile_id):
            log.error(
                f"No usable local LinkedIn session for {student_email} on this machine. Run "
                f"`python -m jc_scripts.core.linkedin.helpers.linkedin_session_setup --email {student_email}` "
                "once (it opens a visible window for you to log in) before running this headless."
            )
            return

        run_dir = new_run(CONSUMER_NAME) if debug else None
        recorder = DebugRecorder(driver, run_dir, CONSUMER_NAME) if run_dir else None

        for job in jobs:
            job_title = job.get("job_title", "")
            job_id = str(job["_id"])
            log.info(f"--- Job {job_id}: {job_title} ---")
            result = easy_apply_walker.walk_job(
                driver, job, student.get("_id", ""), applicant_profile, resumes, recorder, api_client=api_client
            )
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
            try:
                api_client.create_or_update_application_draft(
                    job_id=job_id,
                    status=result["status"],
                    answers=result.get("answers", []),
                    batch_id=batch_id,
                    resume_version_used=result.get("resume_version_used", ""),
                    draft_error=result.get("error", "") or result.get("reason", ""),
                    debug_run_id=result.get("debug_run_id", ""),
                )
            except ApiError as e:
                log.error(f"Could not save draft for job {job_id} to the backend: {e}")
            human_sleep(120, 240)
    finally:
        if driver is not None:
            try:
                driver.quit()
            except Exception:
                pass


def _parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--token", help="JobsConfirmed bearer JWT — skips --email/--password login")
    ap.add_argument("--email", help="JobsConfirmed student login email (used with --password if --token is not given)")
    ap.add_argument("--password", help="JobsConfirmed login password (prompted if omitted and --email is given)")
    ap.add_argument("--only-job-id", default=None, help="Draft exactly one job by Mongo _id")
    ap.add_argument("--only-job-link", default=None, help="Draft exactly one job by raw LinkedIn URL (not yet in our jobs collection)")
    ap.add_argument("--only-job-title", default=None, help="Title to store for --only-job-link (cosmetic)")
    ap.add_argument("--limit", type=int, default=3)
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--override-daily-cap", action="store_true",
                     help="Explicit manual override — bypasses DAILY_DRAFT_CAP for this run only")
    return ap.parse_args()


def _client_from_args(args) -> ApiClient:
    if args.token:
        return ApiClient(token=args.token)
    if args.email:
        password = args.password or getpass.getpass("JobsConfirmed password: ")
        return ApiClient.login(args.email, password)
    return ApiClient()  # falls back to JC_API_TOKEN env var


if __name__ == "__main__":
    args = _parse_args()
    client = _client_from_args(args)
    run(
        client, args.only_job_id, args.limit, args.headless, args.debug,
        only_job_link=args.only_job_link, only_job_title=args.only_job_title,
        override_daily_cap=args.override_daily_cap,
    )
