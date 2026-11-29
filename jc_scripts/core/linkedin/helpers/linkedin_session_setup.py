"""
First-run LinkedIn session setup -- Option B ("let them log in
themselves"). Opens a real, visible Chrome window on LinkedIn's own login
page and waits for the student to finish logging in however LinkedIn asks
(password, 2FA, a passkey, an email code, a "verify it's you" challenge --
whatever). Their password never touches this codebase; it goes straight
from their keyboard into LinkedIn's own page.

Run this once per machine (and again any time the session expires or
LinkedIn signs it out) BEFORE draft_runner.py / submit_runner.py / the
sidecar's /draft and /submit routes will work -- none of those ever
attempt a login themselves anymore; they only reuse whatever cookie file
this leaves behind (see browser_helpers.use_local_session /
capture_first_run_session).

CLI usage:
    python -m jc_scripts.core.linkedin.helpers.linkedin_session_setup \
        --email you@example.com
"""

import argparse

from jc_scripts.core.linkedin.helpers.browser_helpers import (
    capture_first_run_session,
    cleanup_driver,
    create_driver,
)
from jc_scripts.core.logger import log
from jc_scripts.core.platform_paths import local_profile_id


def run(student_email: str, timeout_seconds: int = 300) -> bool:
    profile_id = local_profile_id(student_email)
    driver, _options = create_driver(session_id=profile_id, headless=False)
    try:
        ok = capture_first_run_session(driver, profile_id, timeout_seconds=timeout_seconds)
        if ok:
            log.info(
                f"LinkedIn session captured for {student_email} -- "
                "draft_runner.py / submit_runner.py can now run headless on this machine."
            )
        else:
            log.error("Login was not completed in time -- run this again and finish logging in before it times out.")
        return ok
    finally:
        cleanup_driver(driver)


def _parse_args():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--email", required=True,
        help="JobsConfirmed student email -- used only to key the local cookie file (same value draft_runner.py/submit_runner.py derive it from)",
    )
    ap.add_argument("--timeout", type=int, default=300, help="Seconds to wait for login before giving up (default 300)")
    return ap.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    run(args.email, timeout_seconds=args.timeout)
