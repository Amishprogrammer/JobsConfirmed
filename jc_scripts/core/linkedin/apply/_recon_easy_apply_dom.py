"""
THROWAWAY reconnaissance script — NOT part of the shipped feature.

Opens several real Easy-Apply jobs in turn, walks each one forward via the
Next button (never Review/Submit), snapshotting every step's field markup,
so we can see real custom screening-question DOM (radio/select/checkbox)
before writing easy_apply_walker.py. Always backs out via Dismiss -> Save
(never Discard) once Next disappears or a step cap is hit.
"""

import pickle

from selenium.webdriver.common.by import By

from jc_scripts.core.linkedin.helpers.browser_helpers import create_driver, cleanup_driver
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.linkedin.peoples.referral_messenger import DebugRecorder
from jc_scripts.core.platform_paths import cookies_file
from jc_scripts.core.logger import log

PROFILE = "20"
MAX_STEPS = 5


def close_via_save(driver, rec):
    dismiss = driver.find_elements(By.CSS_SELECTOR, "button[data-test-modal-close-btn]")
    visible_dismiss = [b for b in dismiss if b.is_displayed()]
    if not visible_dismiss:
        return
    visible_dismiss[0].click()
    human_sleep(1.5, 2.5)
    save_btn = driver.find_elements(By.CSS_SELECTOR, "button[data-test-dialog-primary-btn]")
    if save_btn:
        save_btn[0].click()
        human_sleep(1.5, 2.5)
    rec.snap(driver, "closed_via_save")


MODAL_SELECTOR = "div.jobs-easy-apply-modal"


def _modal(driver):
    modals = [m for m in driver.find_elements(By.CSS_SELECTOR, MODAL_SELECTOR) if m.is_displayed()]
    return modals[0] if modals else None


def walk_one_job(driver, rec, job_index):
    easy_apply_candidates = [
        el for el in driver.find_elements(By.CSS_SELECTOR, "button.jobs-apply-button[aria-label^='Easy Apply']")
        if el.is_displayed()
    ]
    if not easy_apply_candidates:
        log.info(f"[job {job_index}] no Easy Apply button, skipping")
        return False

    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", easy_apply_candidates[0])
    human_sleep(0.5, 1)
    driver.execute_script("arguments[0].click();", easy_apply_candidates[0])
    human_sleep(3, 4)
    rec.snap(driver, f"job{job_index}_step0")

    for step in range(1, MAX_STEPS + 1):
        modal = _modal(driver)
        if not modal:
            log.info(f"[job {job_index}] modal gone at step {step}, stopping")
            break

        # Any open typeahead suggestion list MUST be committed (click first
        # hit) before Next will accept the field as valid.
        typeahead_hits = modal.find_elements(By.CSS_SELECTOR, ".search-typeahead-v2__hit")
        visible_hits = [h for h in typeahead_hits if h.is_displayed()]
        if visible_hits:
            log.info(f"[job {job_index}] step {step}: committing open typeahead suggestion: {visible_hits[0].text!r}")
            visible_hits[0].click()
            human_sleep(1, 1.5)

        # Dump every label + its associated field's tag/type, and every fieldset's
        # legend + option labels, for the CURRENT step only — scoped to the modal.
        labels = modal.find_elements(By.CSS_SELECTOR, "label.artdeco-text-input--label, label.fb-dash-form-element__label")
        log.info(f"[job {job_index}] step {step}: {len(labels)} labelled text-ish fields")
        for lbl in labels:
            try:
                log.info(f"    label for={lbl.get_attribute('for')!r} text={lbl.text!r}")
            except Exception:
                pass

        fieldsets = modal.find_elements(By.CSS_SELECTOR, "fieldset")
        log.info(f"[job {job_index}] step {step}: {len(fieldsets)} fieldsets")
        for fs in fieldsets:
            try:
                legend = fs.find_elements(By.TAG_NAME, "legend")
                legend_text = legend[0].text if legend else "(no legend)"
                inputs = fs.find_elements(By.CSS_SELECTOR, "input")
                option_labels = fs.find_elements(By.TAG_NAME, "label")
                log.info(
                    f"    fieldset legend={legend_text!r} "
                    f"inputs={[(i.get_attribute('type'), i.get_attribute('value')) for i in inputs]} "
                    f"option_labels={[l.text for l in option_labels]}"
                )
            except Exception as e:
                log.info(f"    fieldset dump failed: {e}")

        selects = modal.find_elements(By.CSS_SELECTOR, "select")
        for sel in selects:
            try:
                sel_label = sel.get_attribute("id")
                log.info(f"    select id={sel_label!r}")
            except Exception:
                pass

        rec.snap(driver, f"job{job_index}_step{step}")

        next_btns = [b for b in modal.find_elements(By.CSS_SELECTOR, "button[data-easy-apply-next-button]") if b.is_displayed()]
        if not next_btns:
            log.info(f"[job {job_index}] no Next button at step {step} -> stopping (Review/Submit zone)")
            break
        try:
            next_btns[0].click()
        except Exception as e:
            log.info(f"[job {job_index}] Next click intercepted ({e}); retrying once after Escape")
            from selenium.webdriver.common.keys import Keys
            driver.switch_to.active_element.send_keys(Keys.ESCAPE)
            human_sleep(0.5, 1)
            next_btns = [b for b in modal.find_elements(By.CSS_SELECTOR, "button[data-easy-apply-next-button]") if b.is_displayed()]
            if next_btns:
                driver.execute_script("arguments[0].click();", next_btns[0])
        human_sleep(2, 3)

    close_via_save(driver, rec)
    return True


def main():
    driver, options = create_driver(session_id=f"recon2-{PROFILE}", headless=False)
    rec = DebugRecorder(enabled=True, run_id="recon_easy_apply_steps")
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
        driver.get("https://www.linkedin.com/jobs/search/?keywords=python%20developer&f_AL=true")
        human_sleep(4, 6)

        cards = driver.find_elements(By.XPATH, "//a[contains(@href,'/jobs/view/')]")
        log.info(f"Found {len(cards)} job cards")
        seen_hrefs = set()
        unique_cards = []
        for c in cards:
            href = c.get_attribute("href")
            if href and href not in seen_hrefs:
                seen_hrefs.add(href)
                unique_cards.append(c)

        for i, card in enumerate(unique_cards[:5]):
            try:
                card.click()
            except Exception as e:
                log.info(f"[job {i}] click failed: {e}")
                continue
            human_sleep(2, 4)
            walk_one_job(driver, rec, i)
    finally:
        cleanup_driver(driver)


if __name__ == "__main__":
    main()
