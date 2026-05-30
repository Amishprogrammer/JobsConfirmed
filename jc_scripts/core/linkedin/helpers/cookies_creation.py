"""
Interactive LinkedIn Cookie Creator
===================================

Lets an operator add one LinkedIn admin account at a time. Flow per account:

  1. Prompt for profile id, email, password (getpass).
  2. Launch a HEADED Chrome via undetected-chromedriver.
  3. Navigate to https://www.linkedin.com/login and auto-fill credentials.
  4. Click submit.
  5. Wait for the operator to solve any captcha / OTP / 2FA / phone check
     in the visible browser window. Operator presses Enter in the terminal
     when the page is on the feed / network home.
  6. Verify the session by checking the current URL.
  7. Persist cookies to jc_scripts/cookies/linkedin_cookies{profile}.pkl
     (the same path use_cookies_or_login expects).
  8. Upsert the admin_profiles document with email/password/status=ACTIVE.
  9. Ask whether to add another account.

Run:
    python3.11 -m jc_scripts.core.linkedin.helpers.cookies_creation

Non-interactive (single account):
    python3.11 -m jc_scripts.core.linkedin.helpers.cookies_creation \
        --profile 21 --email user@example.com
    # password is read via getpass even with flags.
"""

import argparse
import getpass
import os
import pickle
import sys
import time
from datetime import datetime
from typing import Optional

import pytz
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from jc_scripts.core.db import get_jc_collection, upsert
from jc_scripts.core.linkedin.helpers.browser_helpers import create_driver
from jc_scripts.core.logger import log
from jc_scripts.core.platform_paths import cookies_dir, cookies_file

jc_profiles = get_jc_collection("jobsconfirmed", "admin_profiles")

COOKIES_DIR = cookies_dir()
LOGGED_IN_URL_FRAGMENTS = ("/feed", "/mynetwork", "/in/", "/messaging")
CHALLENGE_URL_FRAGMENTS = (
    "/checkpoint",
    "/uas/challenge",
    "/uas/login-challenge",
    "/authwall",
)


def _cookie_path(profile_id: str) -> str:
    return cookies_file(profile_id)


def _is_logged_in(driver) -> bool:
    url = driver.current_url or ""
    return any(frag in url for frag in LOGGED_IN_URL_FRAGMENTS)


def _is_challenge(driver) -> bool:
    url = driver.current_url or ""
    return any(frag in url for frag in CHALLENGE_URL_FRAGMENTS)


def _fill_login_form(driver, email: str, password: str) -> bool:
    """Auto-fill the LinkedIn /login form and submit. Returns True on submit."""
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.ID, "username"))
        )
    except TimeoutException:
        log.warning("Username field not found within 15s; maybe already signed in")
        return False

    try:
        email_field = driver.find_element(By.ID, "username")
        email_field.clear()
        email_field.send_keys(email)
    except NoSuchElementException:
        log.warning("Username field missing")

    try:
        password_field = driver.find_element(By.ID, "password")
        password_field.clear()
        password_field.send_keys(password)
    except NoSuchElementException:
        log.warning("Password field missing")

    try:
        button = driver.find_element(By.XPATH, "//button[@type='submit']")
        button.click()
        log.info("Submitted login form; waiting for navigation...")
        return True
    except NoSuchElementException:
        log.warning("Submit button missing")
        return False


def _wait_for_human_login(driver, timeout: int = 900) -> bool:
    """Poll the URL and prompt the operator until the browser is on the feed.

    `timeout` is just a hard ceiling (default 15 min) so the script never
    hangs forever; the operator can also press Ctrl+C if they want to bail.
    """
    print("\n" + "=" * 78)
    print(" Complete any captcha / OTP / 2FA / phone verification in the Chrome")
    print(" window that just opened. The script will detect a successful login")
    print(" automatically. If detection fails, switch focus back to this")
    print(" terminal and press Enter once you are on the LinkedIn feed.")
    print("=" * 78 + "\n")

    end = time.time() + timeout
    poll_interval = 3
    last_url_logged = ""
    auto_confirmed = False

    while time.time() < end:
        try:
            url = driver.current_url or ""
        except Exception as e:
            log.warning(f"Could not read current_url: {e}")
            url = ""

        if url and url != last_url_logged:
            log.info(f"URL: {url}")
            last_url_logged = url

        if _is_logged_in(driver):
            log.info("Detected logged-in URL")
            auto_confirmed = True
            break

        if _is_challenge(driver):
            log.info("Challenge page detected — operator must complete it")

        time.sleep(poll_interval)

    if not auto_confirmed:
        # Hard timeout reached. Give the operator one explicit chance to
        # confirm manually before bailing out.
        try:
            ans = input("Auto-detect timed out. Are you logged in now? [y/N]: ").strip().lower()
        except EOFError:
            ans = "n"
        if ans != "y":
            return False

    return _is_logged_in(driver)


def _save_cookies(driver, profile_id: str) -> Optional[str]:
    path = _cookie_path(profile_id)
    try:
        with open(path, "wb") as f:
            pickle.dump(driver.get_cookies(), f)
        log.info(f"Cookies saved: {path}")
        return path
    except Exception as e:
        log.error(f"Failed to save cookies for profile {profile_id}: {e}")
        return None


def _upsert_admin_profile(profile_id: str, email: str, password: str,
                          cookie_path: Optional[str]):
    doc = {
        "profile": profile_id,
        "email": email,
        "password": password,
        "status": "ACTIVE",
        "last_used": datetime.now(pytz.timezone("Asia/Kolkata")),
        "usage_type": "manual_cookie_creation",
    }
    if cookie_path:
        doc["cookie_file"] = cookie_path
    upsert(jc_profiles, {"profile": profile_id}, doc)
    log.info(f"admin_profiles upserted for profile={profile_id}")


def create_for_account(profile_id: str, email: str, password: str) -> bool:
    """End-to-end cookie creation for one account. Returns True on success."""
    log.info("-" * 78)
    log.info(f"Starting cookie creation: profile={profile_id} email={email}")
    log.info("-" * 78)

    driver = None
    try:
        driver, _options = create_driver(session_id=profile_id, headless=False)
        driver.get("https://www.linkedin.com/login")
        time.sleep(2)

        if _is_logged_in(driver):
            log.info("Already logged in (cookies still valid)")
        else:
            submitted = _fill_login_form(driver, email, password)
            if not submitted:
                log.warning("Auto-fill could not submit; operator may need to log in manually")

            if not _wait_for_human_login(driver):
                log.error(f"Login NOT confirmed for profile={profile_id}; cookies will not be saved")
                return False

        cookie_path = _save_cookies(driver, profile_id)
        _upsert_admin_profile(profile_id, email, password, cookie_path)
        log.info(f"✅ Done for profile={profile_id}")
        return True

    except KeyboardInterrupt:
        log.warning("Aborted by operator (Ctrl+C); cookies for this account were NOT saved")
        return False
    except Exception as e:
        log.error(f"Unexpected error for profile={profile_id}: {e}")
        return False
    finally:
        if driver is not None:
            try:
                driver.quit()
            except Exception as e:
                log.warning(f"driver.quit() failed: {e}")


def _prompt_for_account(default_profile: Optional[str] = None,
                        default_email: Optional[str] = None) -> Optional[dict]:
    """Interactive prompt for one account. Returns None if operator skips."""
    try:
        profile = default_profile or input("Profile id (e.g. 21): ").strip()
        if not profile:
            return None
        email = default_email or input("Email: ").strip()
        if not email:
            return None
        password = getpass.getpass("Password (hidden): ")
        if not password:
            return None
    except (EOFError, KeyboardInterrupt):
        return None
    return {"profile": profile, "email": email, "password": password}


def interactive_loop():
    print("\nInteractive LinkedIn cookie creator. Ctrl+C to quit.\n")
    while True:
        acct = _prompt_for_account()
        if not acct:
            print("No account provided; exiting.")
            return
        ok = create_for_account(acct["profile"], acct["email"], acct["password"])
        status = "succeeded" if ok else "FAILED"
        print(f"\nAccount {acct['profile']} ({acct['email']}): {status}\n")
        try:
            again = input("Add another account? [y/N]: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            again = "n"
        if again != "y":
            return


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", help="admin_profiles.profile id (string)")
    ap.add_argument("--email", help="LinkedIn email")
    ap.add_argument(
        "--password",
        help="LinkedIn password. WARNING: visible in shell history; prefer interactive prompt.",
    )
    ap.add_argument(
        "--no-prompt-loop",
        action="store_true",
        help="After completing one account (with --profile/--email), exit instead of asking for another.",
    )
    return ap.parse_args()


def main():
    args = parse_args()
    # Single-shot path: flags supplied
    if args.profile and args.email:
        password = args.password or getpass.getpass(f"Password for {args.email} (hidden): ")
        ok = create_for_account(args.profile, args.email, password)
        if args.no_prompt_loop:
            sys.exit(0 if ok else 1)
        try:
            again = input("Add another account interactively? [y/N]: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            again = "n"
        if again == "y":
            interactive_loop()
        sys.exit(0 if ok else 1)

    # Default: interactive loop
    interactive_loop()


if __name__ == "__main__":
    main()
