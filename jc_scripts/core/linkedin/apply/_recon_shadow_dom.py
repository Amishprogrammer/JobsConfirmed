"""
THROWAWAY reconnaissance: the newer popover-floating Easy Apply modal has
ZERO matches in driver.page_source for any of its visible text/buttons
(confirmed: "Next" appears nowhere in the saved HTML despite being visibly
on screen) — strong signal its content lives in a shadow DOM, which
page_source/find_elements cannot see at all (they don't pierce shadow
boundaries). This walks the DOM via JS to find shadow roots and dump the
attributes of whatever looks like a Next/Submit button inside them.

Read-only: never clicks Next/Submit, only Continue (to reopen the
already-in-progress LogAI application) and inspects via JS.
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

SHADOW_WALK_JS = """
function walk(root, path, out) {
    const els = root.querySelectorAll('*');
    for (const el of els) {
        if (el.shadowRoot) {
            out.push({path: path + ' > ' + el.tagName + (el.id ? '#'+el.id : ''), tag: el.tagName});
            walk(el.shadowRoot, path + ' > ' + el.tagName + '::shadow', out);
        }
    }
}
const out = [];
walk(document, 'document', out);
return out;
"""

FIND_BUTTONS_IN_SHADOW_JS = """
function collectButtons(root, path, out) {
    const els = root.querySelectorAll('button, a, [role="button"]');
    for (const el of els) {
        const rect = el.getBoundingClientRect();
        if (rect.width === 0 || rect.height === 0) continue;
        out.push({
            path: path,
            tag: el.tagName,
            text: (el.textContent || '').trim().slice(0, 60),
            aria_label: el.getAttribute('aria-label'),
            id: el.id,
            class_name: el.className,
            attrs: Array.from(el.attributes).map(a => a.name + '=' + a.value).join(' | '),
        });
    }
    const withShadow = root.querySelectorAll('*');
    for (const el of withShadow) {
        if (el.shadowRoot) {
            collectButtons(el.shadowRoot, path + ' > ' + el.tagName + '::shadow', out);
        }
    }
}
const out = [];
collectButtons(document, 'document', out);
return out;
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

    driver, _options = create_driver(session_id=f"shadow-recon-{PROFILE}", headless=False)
    rec = DebugRecorder(enabled=True, run_id="recon_shadow_dom")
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

        # First: are there ANY shadow roots on this page at all?
        shadow_hosts = driver.execute_script(SHADOW_WALK_JS)
        log.info(f"Shadow roots found on job detail page (before opening modal): {len(shadow_hosts)}")
        for h in shadow_hosts:
            log.info(f"  {h['path']}")

        # Find and click the Continue/Easy Apply entry point (any tag, aria-label based).
        candidates = driver.find_elements(By.CSS_SELECTOR, "button, a")
        target = None
        for el in candidates:
            label = (el.get_attribute("aria-label") or el.text or "").strip().lower()
            if label.startswith(("easy apply", "continue")):
                try:
                    if el.is_displayed() or el.get_attribute("aria-label"):
                        target = el
                        break
                except Exception:
                    continue
        if not target:
            log.error("No Easy Apply / Continue entry point found")
            rec.snap(driver, "no_entry_point")
            return

        log.info(f"Clicking entry point: aria-label={target.get_attribute('aria-label')!r}")
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", target)
        human_sleep(0.5, 1)
        driver.execute_script("arguments[0].click();", target)
        human_sleep(3, 5)
        rec.snap(driver, "modal_open")

        shadow_hosts_after = driver.execute_script(SHADOW_WALK_JS)
        log.info(f"Shadow roots found AFTER opening modal: {len(shadow_hosts_after)}")
        for h in shadow_hosts_after:
            log.info(f"  {h['path']}")

        buttons = driver.execute_script(FIND_BUTTONS_IN_SHADOW_JS)
        log.info(f"Found {len(buttons)} visible buttons/links total (main doc + all shadow roots)")
        for b in buttons:
            log.info(json.dumps(b))

        print("=== SHADOW HOSTS AFTER MODAL OPEN ===")
        print(json.dumps(shadow_hosts_after, indent=2))
        print("=== BUTTONS (main doc + shadow) ===")
        print(json.dumps(buttons, indent=2))
    finally:
        cleanup_driver(driver)
        _release()


if __name__ == "__main__":
    main()
