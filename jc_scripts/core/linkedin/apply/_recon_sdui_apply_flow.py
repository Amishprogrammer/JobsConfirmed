"""
THROWAWAY reconnaissance script — investigates LinkedIn's newer "SDUI"
(server-driven-UI) apply flow, confirmed live 2026-09-08 on several fresh
job postings (see easy_apply_walker.is_unsupported_sdui_apply_flow). Opens
one such job, clicks the SDUI apply/continue control, and snapshots
whatever appears — modal, new tab, or full navigation — WITHOUT clicking
any further Next/Submit-equivalent. Claims/releases profile 20 like every
other live script here.
"""

import pickle
import time
from datetime import datetime

from selenium.webdriver.common.by import By

from jc_scripts.core.db import get_jc_collection
from jc_scripts.core.linkedin.helpers.browser_helpers import create_driver, cleanup_driver
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.linkedin.peoples.referral_messenger import DebugRecorder
from jc_scripts.core.platform_paths import cookies_file
from jc_scripts.core.logger import log

PROFILE = "20"
JOB_URL = "https://www.linkedin.com/jobs/view/4456208456/"  # Generative AI Engineer — confirmed SDUI

jc_admin_profiles = get_jc_collection("jobsconfirmed", "admin_profiles")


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

    driver, _options = create_driver(session_id=f"sdui-recon-{PROFILE}", headless=False)
    rec = DebugRecorder(enabled=True, run_id="recon_sdui_flow")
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

        driver.get(JOB_URL)
        human_sleep(4, 6)
        rec.snap(driver, "00_job_detail")

        sdui_candidates = [
            el
            for el in driver.find_elements(
                By.CSS_SELECTOR, "a[componentkey*='continue-button'], a[componentkey*='easy-apply'], a[href*='openSDUIApplyFlow']"
            )
            if el.is_displayed()
        ]
        log.info(f"Found {len(sdui_candidates)} SDUI apply/continue candidates")
        if not sdui_candidates:
            rec.snap(driver, "no_sdui_candidate_found")
            return

        el = sdui_candidates[0]
        log.info(f"Candidate: tag={el.tag_name} componentkey={el.get_attribute('componentkey')!r} href={(el.get_attribute('href') or '')[:150]!r} text={el.text!r}")

        original_handles = set(driver.window_handles)
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
        human_sleep(0.5, 1)
        driver.execute_script("arguments[0].click();", el)
        human_sleep(3, 5)

        new_handles = set(driver.window_handles) - original_handles
        if new_handles:
            log.info("New tab/window opened — switching to it")
            driver.switch_to.window(new_handles.pop())
            human_sleep(1.5, 2.5)

        log.info(f"Post-click URL: {driver.current_url}")
        rec.snap(driver, "01_after_sdui_click")

        # Dump whatever modal/dialog-like container appears, generically.
        dialogs = driver.find_elements(By.CSS_SELECTOR, "[role='dialog'], .artdeco-modal")
        log.info(f"Found {len(dialogs)} dialog-like containers post-click")
        for i, d in enumerate(dialogs):
            try:
                log.info(f"  dialog[{i}] displayed={d.is_displayed()} class={d.get_attribute('class')!r}")
            except Exception:
                pass

        print("Done. Inspect debug/run_recon_sdui_flow/ for full HTML/screenshot.")
        human_sleep(3, 3)
    finally:
        cleanup_driver(driver)
        _release()


if __name__ == "__main__":
    main()
