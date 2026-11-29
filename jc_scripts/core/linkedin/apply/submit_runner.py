"""
CLI orchestrator for the submit pass -- client-side version. MANUALLY
TRIGGERED ONLY — never add this to a crontab. Queries
ApplicationDraft{status:"approved"} (set only by the student, bulk-
approving in their own review-queue after reading the LLM's answers) and,
for each, re-fills the SAME stored answers (no fresh LLM calls) and clicks
the real Submit button via submit_walker.py — the one module in apply/
allowed to do that.

Like draft_runner.py, this automates exactly ONE student's own LinkedIn
session — no shared admin_profiles account pool — and talks to the
backend only through ApiClient, authenticated as this student's own JWT.
No direct Mongo access, and no login attempt of its own: if there's no
valid local session yet, run linkedin_session_setup.py once first (see
its docstring) -- it opens a real, visible browser window and waits for
the student to log in however LinkedIn asks.

v1 scope: Easy Apply only (see submit_walker.py). An approved draft whose
job has no Easy Apply is left "approved" untouched — external-ATS submit
isn't automated yet.

Run (single draft, headful, watch it):
    python -m jc_scripts.core.linkedin.apply.submit_runner \
        --email you@example.com --only-draft-id <draft_id>

Run (small batch):
    python -m jc_scripts.core.linkedin.apply.submit_runner \
        --email you@example.com --limit 3 --headless
"""

import argparse
import getpass

from jc_scripts.core.debug import DebugRecorder, new_run
from jc_scripts.core.linkedin.apply.submit_walker import submit_easy_apply
from jc_scripts.core.linkedin.helpers.browser_helpers import create_driver, use_local_session
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.logger import log
from jc_scripts.core.platform_paths import local_profile_id
from jc_scripts.service.api_client import ApiClient, ApiError

CONSUMER_NAME = "easy_apply_submitter"


def _select_approved_drafts(api_client: ApiClient, only_draft_id: str, limit: int):
    if only_draft_id:
        try:
            resp = api_client.get_application_draft(only_draft_id)
        except ApiError as e:
            log.error(f"Could not fetch draft {only_draft_id}: {e}")
            return []
        return [resp["draft"]]

    # Note: listDrafts sorts newest-first (createdAt desc) server-side with
    # no override — the earlier direct-Mongo version submitted
    # oldest-approved-first. Order doesn't affect correctness (every
    # approved draft still gets submitted eventually), just which ones go
    # first in a given run.
    resp = api_client.list_application_drafts(status="approved", limit=limit)
    return resp.get("drafts", [])


def _save_status(api_client: ApiClient, draft: dict, status: str, draft_error: str = ""):
    job = draft.get("job") or {}
    job_id = job.get("_id") if isinstance(job, dict) else job
    try:
        api_client.create_or_update_application_draft(
            job_id=str(job_id),
            status=status,
            answers=draft.get("answers", []),
            batch_id=draft.get("batch_id", ""),
            resume_version_used=draft.get("resume_version_used", ""),
            draft_error=draft_error,
        )
    except ApiError as e:
        log.error(f"Could not save status={status} for draft {draft.get('_id')}: {e}")


def run(api_client: ApiClient, only_draft_id: str, limit: int, headless: bool, debug: bool):
    student_resp = api_client.get_student_profile()
    student = student_resp.get("student") or {}
    student_email = student.get("email")
    if not student_email:
        log.error("Could not resolve the logged-in student's own profile; aborting")
        return

    drafts = _select_approved_drafts(api_client, only_draft_id, limit)
    if not drafts:
        log.info("No approved drafts found; nothing to submit")
        return
    log.info(f"Selected {len(drafts)} approved draft(s) to submit")

    profile_id = local_profile_id(student_email)
    driver = None
    try:
        driver, options = create_driver(session_id=profile_id, headless=headless)
        if not use_local_session(driver, profile_id):
            log.error(
                f"No usable local LinkedIn session for {student_email} on this machine. Run "
                f"`python -m jc_scripts.core.linkedin.helpers.linkedin_session_setup --email {student_email}` "
                "once (it opens a visible window for you to log in) before running this headless."
            )
            return

        run_dir = new_run(CONSUMER_NAME) if debug else None
        recorder = DebugRecorder(driver, run_dir, CONSUMER_NAME) if run_dir else None

        for draft in drafts:
            job = draft.get("job") or {}
            if not job or not job.get("job_link"):
                log.warning(f"Draft {draft.get('_id')}: job no longer exists or has no job_link — skipping")
                continue
            log.info(f"--- Submitting draft {draft['_id']} for job {job['_id']}: {job.get('job_title','')} ---")

            _save_status(api_client, draft, "submitting")
            result = submit_easy_apply(driver, job, draft.get("answers", []), recorder)
            log.info(f"Result: status={result['status']} error={result.get('error','')}")
            _save_status(api_client, draft, result["status"], result.get("error", ""))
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
    ap.add_argument("--only-draft-id", default=None, help="Submit exactly one ApplicationDraft by _id")
    ap.add_argument("--limit", type=int, default=3)
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--debug", action="store_true")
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
    run(client, args.only_draft_id, args.limit, args.headless, args.debug)
