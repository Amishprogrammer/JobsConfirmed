"""
THROWAWAY: two fix attempts at shadow-piercing still failed. Precise
diagnostic — what is the EXACT relationship between the
[role=dialog][data-testid=popover-floating] element _modal() finds and
whatever element actually hosts the shadow root containing the Next
button? Read-only, never clicks Next/Submit.
"""

import json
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
JOB_URL = "https://www.linkedin.com/jobs/view/4463506663/"  # SDE - JR @ LogAI

jc_admin_profiles = get_jc_collection("jobsconfirmed", "admin_profiles")

DIAGNOSTIC_JS = """
const result = {};
const dialog = document.querySelector('[role="dialog"][data-testid="popover-floating"]');
result.dialog_found = !!dialog;
if (dialog) {
    result.dialog_has_own_shadow = !!dialog.shadowRoot;
    result.dialog_tag = dialog.tagName;
    result.dialog_id = dialog.id;
    result.dialog_outerHTML_start = dialog.outerHTML.slice(0, 300);
    // Does the dialog's OWN light-DOM subtree contain the Next button directly?
    result.next_in_dialog_lightdom = dialog.querySelectorAll('button[data-easy-apply-next-button]').length;
    // Walk ALL shadow roots in the whole document, and for each, check if
    // it's found INSIDE the dialog's subtree or somewhere else entirely.
}

function findShadowHosts(root, path, out) {
    const all = root.querySelectorAll('*');
    for (const el of all) {
        if (el.shadowRoot) {
            const hasNext = el.shadowRoot.querySelectorAll('button[data-easy-apply-next-button]').length;
            out.push({
                path: path + ' > ' + el.tagName + (el.id ? '#'+el.id : '') + (el.className ? '.'+String(el.className).split(' ')[0] : ''),
                is_inside_dialog: dialog ? dialog.contains(el) : false,
                is_dialog_itself: dialog === el,
                has_next_button: hasNext > 0,
            });
            findShadowHosts(el.shadowRoot, path + ' > shadow', out);
        }
    }
}
const hosts = [];
findShadowHosts(document, 'document', hosts);
result.shadow_hosts = hosts;
return result;
"""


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

    driver, _options = create_driver(session_id=f"shadow-recon2-{PROFILE}", headless=False)
    rec = DebugRecorder(enabled=True, run_id="recon_shadow_dom2")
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
        human_sleep(3, 4)

        candidates = driver.find_elements(By.CSS_SELECTOR, "button, a")
        target = None
        for el in candidates:
            label = (el.get_attribute("aria-label") or el.text or "").strip().lower()
            if label.startswith(("easy apply", "continue")):
                target = el
                break
        if not target:
            log.error("No entry point found")
            return

        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", target)
        human_sleep(0.5, 1)
        driver.execute_script("arguments[0].click();", target)
        human_sleep(3, 5)
        rec.snap(driver, "modal_open")

        result = driver.execute_script(DIAGNOSTIC_JS)
        print(json.dumps(result, indent=2))
    finally:
        cleanup_driver(driver)
        _release()


if __name__ == "__main__":
    main()
