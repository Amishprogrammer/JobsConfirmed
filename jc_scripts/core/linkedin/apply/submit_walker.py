"""
The ONLY module in apply/ that ever clicks a real "Submit application"
button. Manually-triggered only (via submit_runner.py's CLI) — never on a
cron, never invoked from draft_runner.py or easy_apply_walker.py.

Operates strictly on ApplicationDraft rows the user has already reviewed
and flipped to status="approved" via the review-queue dashboard. Re-opens
the job, re-fills each field with the STORED value (edited_answer if the
user edited it, else drafted_answer) — no fresh LLM calls, nothing here
ever second-guesses what the user approved — then clicks Submit for real.

If a rendered field can't be matched to a stored answer (the DOM changed
since drafting, or a genuinely new required field appeared), the job
aborts as submit_failed rather than guessing. An answer the user never
reviewed silently reaching a real employer is exactly the failure mode the
review step exists to prevent.

v1 scope: Easy Apply only. External-ATS applications (arbitrary
third-party forms) are not auto-submitted — too varied/risky for a first
version; those stay manual.
"""

from rapidfuzz import fuzz
from selenium.webdriver.common.by import By
from selenium.webdriver.support.select import Select

from jc_scripts.core.linkedin.apply.easy_apply_walker import (
    MAX_STEPS,
    _SELECT_PLACEHOLDER_TEXT,
    _deep_find_all,
    _fill_typeahead,
    _modal,
    _snap,
    _visible,
    click_easy_apply_button,
    click_next,
    enumerate_fieldsets,
    enumerate_labelled_fields,
    find_easy_apply_button,
    is_recognized_modal_variant,
    job_closed_for_applications,
)
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.logger import log

_SUBMIT_TEXT = ("submit application", "submit")
# Confirmed live (2026-09-09): a real multi-step Easy Apply flow ended
# Next→Next→Next→"Review" (67% progress) — a genuinely different button
# from both "Next" (data-easy-apply-next-button) and "Submit application",
# never seen or handled before. It only shows a summary page, doesn't
# submit anything, so it's safe to click as another "advance" step.
_REVIEW_TEXT = ("review",)


class UnmatchedRequiredField(Exception):
    """A rendered field has no corresponding stored answer — abort rather
    than guess on a field the user never reviewed."""


def _match_stored_answer(question_text: str, stored_answers: list, threshold: int = 85):
    best, best_score = None, 0
    for a in stored_answers:
        score = fuzz.ratio((question_text or "").strip().lower(), (a.get("question_text") or "").strip().lower())
        if score > best_score:
            best, best_score = a, score
    return best if best_score >= threshold else None


def _value_for(stored_answer: dict) -> str:
    edited = stored_answer.get("edited_answer")
    return edited if edited not in (None, "") else stored_answer.get("drafted_answer", "")


def _fill_labelled_field_from_stored(driver, field, stored_answers):
    # Confirmed live (2026-09-09): the "already pre-filled, leave it" check
    # must come BEFORE the stored-answer match, not after. Draft-time
    # (_fill_labelled_field) never records an answer for a field LinkedIn
    # already pre-fills (Email, First name, Phone, etc.) — it just returns
    # early. With the checks in the other order, submit-time saw no stored
    # answer for those same always-pre-filled fields and aborted the whole
    # job as an unmatched required field, on the very first two real
    # submit attempts — a field that needed zero action was treated as
    # unsafe to proceed past.
    target_el = field["target_el"]

    if field["tag"] == "select":
        # Confirmed live (2026-09-10), via real dumped markup: LinkedIn's
        # placeholder <option> carries value="Select an option" — a
        # non-empty string. get_attribute("value") on an unanswered select
        # returns exactly that, so the naive "current_value is truthy"
        # check (correct for text inputs) was a false positive here: it
        # read the placeholder's own value as if the user had answered.
        # Checking the SELECTED OPTION'S TEXT against the same placeholder
        # list easy_apply_walker.py's drafting code already uses for this
        # exact reason, instead of raw value truthiness.
        try:
            current_selected = (Select(target_el).first_selected_option.text or "").strip()
        except Exception:
            current_selected = ""
        if current_selected and current_selected.lower() not in _SELECT_PLACEHOLDER_TEXT:
            return  # a real (non-placeholder) option is already chosen — leave it
    else:
        try:
            current_value = target_el.get_attribute("value") or ""
        except Exception:
            current_value = ""
        if current_value.strip():
            return  # already pre-filled (name/phone/email/etc) — leave it

    stored = _match_stored_answer(field["question_text"], stored_answers)
    if stored is None:
        raise UnmatchedRequiredField(field["question_text"])
    if stored.get("confidence") == "skipped":
        return

    value = _value_for(stored)
    if field["tag"] == "select":
        select = Select(target_el)
        for opt in select.options:
            if opt.text.strip().lower() == value.strip().lower():
                select.select_by_visible_text(opt.text)
                return
        # Confirmed live (2026-09-09): this branch silently left a select
        # unfilled with zero log trace — logging exactly what was compared
        # so a future mismatch is diagnosable instead of another blind guess.
        log.warning(
            f"[submit] select {field['question_text']!r}: stored value {value!r} matched no live option "
            f"(live options={[o.text for o in select.options]!r}) — left unfilled"
        )
        return  # no matching option — leave as-is rather than guess
    if not _fill_typeahead(driver, target_el, value):
        target_el.click()
        human_sleep(0.2, 0.4)
        target_el.clear()
        for chunk in value.split(" "):
            target_el.send_keys(chunk + " ")


def _fill_fieldset_from_stored(driver, fieldset, stored_answers):
    already_checked = any(o["input_el"].is_selected() for o in fieldset["options"])
    if already_checked:
        return
    stored = _match_stored_answer(fieldset["question_text"], stored_answers)
    if stored is None:
        raise UnmatchedRequiredField(fieldset["question_text"])
    if stored.get("confidence") == "skipped":
        return

    value = _value_for(stored).strip().lower()
    for opt in fieldset["options"]:
        if opt["label_text"].strip().lower() == value:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", opt["input_el"])
            opt["input_el"].click()
            return
    # No exact option match — leave unselected rather than guess; a form
    # that then blocks Next on this is the safe failure mode.


def _find_submit_button(modal):
    for el in _visible(_deep_find_all(modal.parent, "button")):
        label = (el.get_attribute("aria-label") or el.text or "").strip().lower()
        if any(t in label for t in _SUBMIT_TEXT):
            return el
    return None


def _find_review_button(modal):
    for el in _visible(_deep_find_all(modal.parent, "button")):
        label = (el.get_attribute("aria-label") or el.text or "").strip().lower()
        if any(t in label for t in _REVIEW_TEXT) and not any(t in label for t in _SUBMIT_TEXT):
            return el
    return None


def submit_easy_apply(driver, job_doc: dict, stored_answers: list, recorder=None) -> dict:
    """Returns {"status": "submitted"|"submit_failed", "error": str}."""
    job_id = str(job_doc["_id"])
    try:
        driver.get(job_doc["job_link"])
        human_sleep(2, 3.5)
        _snap(recorder, "submit_job_detail")

        apply_button = find_easy_apply_button(driver)
        if not apply_button:
            if job_closed_for_applications(driver):
                return {"status": "submit_failed", "error": "job_closed_for_applications"}
            return {"status": "submit_failed", "error": "no_easy_apply_button"}

        if not click_easy_apply_button(driver, apply_button):
            return {"status": "submit_failed", "error": "modal_did_not_open"}

        modal = _modal(driver)
        if modal is None or not is_recognized_modal_variant(modal):
            # Confirmed live (2026-09-09): this exact branch fired with no
            # snapshot ever taken on it — the first real occurrence left
            # zero visual evidence of what LinkedIn actually showed.
            _snap(recorder, "unrecognized_modal_variant")
            return {"status": "submit_failed", "error": "unrecognized_modal_variant"}

        for step in range(1, MAX_STEPS + 1):
            modal = _modal(driver)
            if not modal:
                break
            _snap(recorder, f"submit_step{step}_open")

            for field in enumerate_labelled_fields(modal):
                _fill_labelled_field_from_stored(driver, field, stored_answers)
            for fieldset in enumerate_fieldsets(modal):
                _fill_fieldset_from_stored(driver, fieldset, stored_answers)

            _snap(recorder, f"submit_step{step}_filled")

            submit_btn = _find_submit_button(modal)
            if submit_btn:
                submit_btn.click()
                human_sleep(2, 3.5)
                _snap(recorder, "submitted")
                return {"status": "submitted", "error": ""}

            review_btn = _find_review_button(modal)
            if review_btn:
                log.info(f"[submit] step {step}: clicking Review (advance, not submit)")
                try:
                    review_btn.click()
                except Exception:
                    driver.execute_script("arguments[0].click();", review_btn)
                human_sleep(2, 3.5)
                continue

            if not click_next(driver, modal):
                all_buttons = [
                    (el.text or el.get_attribute("aria-label") or "").strip()
                    for el in _visible(_deep_find_all(modal.parent, "button"))
                ]
                log.warning(f"[submit] step {step}: no Next/Review/Submit found — all visible buttons: {all_buttons}")
                return {"status": "submit_failed", "error": "no_next_no_submit_found"}

        return {"status": "submit_failed", "error": "max_steps_exceeded"}

    except UnmatchedRequiredField as e:
        _snap(recorder, "unmatched_required_field")
        return {"status": "submit_failed", "error": f"unmatched_required_field: {e}"}
    except Exception as e:
        log.error(f"submit_easy_apply crashed for job {job_id}: {type(e).__name__}: {e}")
        _snap(recorder, "submit_crashed")
        return {"status": "submit_failed", "error": f"{type(e).__name__}: {e}"}
