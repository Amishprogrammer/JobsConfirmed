"""
One-shot check: are the existing LinkedIn cookies for a profile still valid?

Deliberately does NOT fall back to password login on failure (unlike
browser_helpers.py's use_cookies_or_login) — if cookies are stale, this just
reports it and exits, so a human decides whether to re-run the interactive
cookie-creation tool (jc_scripts/core/linkedin/helpers/cookies_creation.py)
rather than have this silently attempt a password login that could trip a
captcha/verification challenge.

Does nothing beyond: load cookies, navigate to the feed, check the URL, quit.
No clicking, no messaging, no other navigation.

CLI usage:
    python -m jc_scripts.core.linkedin.apply.validate_cookies --profile 20
"""

import argparse
import pickle

from jc_scripts.core.linkedin.helpers.browser_helpers import create_driver, cleanup_driver
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.platform_paths import cookies_file
from jc_scripts.core.logger import log


def cookies_are_valid(profile, headless: bool = True) -> bool:
    cookie_file = cookies_file(profile)
    driver, _options = create_driver(session_id=f"validate-{profile}", headless=headless)
    try:
        driver.get("https://www.linkedin.com/")
        with open(cookie_file, "rb") as f:
            cookies = pickle.load(f)
        for cookie in cookies:
            cookie.pop("expiry", None)
            try:
                driver.add_cookie(cookie)
            except Exception as e:
                log.warning(f"Skipped a cookie: {e}")

        driver.get("https://www.linkedin.com/feed/")
        human_sleep(5, 8)

        logged_in = "feed" in driver.current_url or "mynetwork" in driver.current_url
        log.info(f"Post-cookie-load URL: {driver.current_url} (logged_in={logged_in})")
        return logged_in
    finally:
        cleanup_driver(driver)


def _parse_args():
    parser = argparse.ArgumentParser(description="Check whether a saved LinkedIn cookie file is still valid.")
    parser.add_argument("--profile", required=True, help="Admin profile id, e.g. 20")
    parser.add_argument("--headful", action="store_true", help="Show the browser window instead of headless")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    valid = cookies_are_valid(args.profile, headless=not args.headful)
    print("VALID" if valid else "INVALID — cookies are stale, re-run cookies_creation.py")
