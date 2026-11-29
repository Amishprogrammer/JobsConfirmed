"""
Walks a LinkedIn Easy Apply modal: enumerates each step's fields, drafts
answers via the local LLM harness (llm_drafter.py) for anything not already
pre-filled, fills them in, and clicks Next — but NEVER clicks Review/Submit.

Selectors below are from live DOM reconnaissance against real Easy Apply
postings (2026-09-08), not guessed:
  - Apply button:     button.jobs-apply-button[aria-label^='Easy Apply']
  - Modal container:  div.jobs-easy-apply-modal[role='dialog']
  - Next button:      button[data-easy-apply-next-button]   (LinkedIn's own
                       test attribute — this selector inherently excludes
                       Review/Submit, which don't carry it)
  - Dismiss (X):       button[data-test-modal-close-btn]
  - Save confirm:      button[data-test-dialog-primary-btn]  ("Save")
  - Discard (NEVER):   button[data-test-dialog-secondary-btn] ("Discard")
  - Field label assoc: label.artdeco-text-input--label[for=<id>] -> #<id>
  - Custom questions:  fieldset > legend (question) + input[type=radio|checkbox] + label

Hard rule: this module must never locate or click anything resembling a
Submit/Review button. The only "advance" action it ever takes is clicking
button[data-easy-apply-next-button]; the moment that selector stops matching
a visible button, the walk stops and backs out via Dismiss -> Save (never
Discard). A text-based denylist check on every click is a second line of
defense against clicking the wrong element.

IMPORTANT (confirmed live 2026-09-08 via direct JS shadow-DOM inspection):
LinkedIn sometimes renders the ENTIRE Easy Apply modal — every field,
Next/Dismiss/Save button — inside an OPEN shadow root attached to the
[role="dialog"][data-testid="popover-floating"] wrapper div, using the
EXACT same classic selectors/attributes above. Plain Selenium
find_elements()/querySelectorAll() cannot see past a shadow boundary at
all, which looked identical to "a completely different, unknown DOM" until
inspected directly — it never was. All queries INSIDE the modal go through
_deep_find_all() (JS-based, pierces open shadow roots); only the modal
host itself and the page-level entry/apply buttons are found via plain
find_elements, since those are confirmed to live in light DOM.
"""

import time
import uuid
from datetime import datetime, timezone

from bson import ObjectId
from rapidfuzz import fuzz
from selenium.common.exceptions import ElementClickInterceptedException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.select import Select

from jc_scripts.core.db import get_jc_collection
from jc_scripts.core.linkedin.apply import job_description_fetcher, resume_selector
from jc_scripts.core.linkedin.apply.llm_drafter import draft_answer
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.logger import log


def _snap(recorder, suffix: str):
    if recorder is not None:
        recorder.snapshot(suffix)

MODAL_SELECTOR = "div.jobs-easy-apply-modal"
# Confirmed live (2026-09-08): LinkedIn also renders Easy Apply as a
# completely different component system — [role="dialog"][data-testid=
# "popover-floating"] with hashed classes, NONE of the classic
# jobs-easy-apply-modal/artdeco-modal/data-easy-apply-next-button/
# easyApplyFormElement markers present at all. The modal genuinely opens in
# this variant (confirmed via screenshot) — the bug was _modal() not
# recognizing it, not the click failing. Tried as a fallback after the
# classic selector.
MODAL_SELECTOR_FALLBACK = "[role='dialog'][data-testid='popover-floating']"
_DENYLIST_TEXT = ("submit application", "submit", "review your application")
_SELECT_PLACEHOLDER_TEXT = ("select an option", "please select", "-select-", "choose an option", "")
MAX_STEPS = 12


class SubmitClickBlocked(Exception):
    """Raised if anything tries to click a Submit/Review-labeled control."""


def _normalized_text(el) -> str:
    try:
        aria = (el.get_attribute("aria-label") or "").strip().lower()
        text = (el.text or "").strip().lower()
        return aria or text
    except Exception:
        return ""


def _assert_safe_to_click(el):
    normalized = _normalized_text(el)
    if any(bad in normalized for bad in _DENYLIST_TEXT):
        raise SubmitClickBlocked(f"Refusing to click element with text/aria-label {normalized!r}")


def _visible(elements):
    """Deliberately does NOT use Selenium's .is_displayed() — confirmed live
    (2026-09-08) and reproduced in isolation that it unreliably reports
    False for elements using the native HTML Popover API
    (popover="manual", used by LinkedIn's newer [data-testid=
    'popover-floating'] modal) while they still carry an `inert` attribute,
    even though the element has a completely normal non-zero
    getBoundingClientRect() and visibility:visible/display:block. That bug
    caused a real modal_did_not_open false failure — the modal was open and
    on-screen the whole time, is_displayed() just said otherwise. Checking
    actual paint geometry directly via JS instead works for both the
    classic and popover-floating variants, so this is now the ONE shared
    visibility check used everywhere in this module (field enumeration,
    typeahead, Next/Dismiss/Save buttons, not just modal detection)."""
    out = []
    for el in elements:
        try:
            ok = el.parent.execute_script(
                "var r=arguments[0].getBoundingClientRect();"
                "var cs=getComputedStyle(arguments[0]);"
                "return r.width>0 && r.height>0 && cs.visibility!=='hidden' && cs.display!=='none';",
                el,
            )
            if ok:
                out.append(el)
        except Exception:
            continue
    return out


_DEEP_QUERY_JS = """
function deepQueryAll(root, selector) {
    let results = Array.from(root.querySelectorAll(selector));
    // BUG FIXED 2026-09-08: must also check root's OWN shadowRoot, not just
    // descendants' — the `modal` element passed in as root is very often
    // itself the shadow host (confirmed: this omission alone made the
    // shadow-piercing fix a no-op on the real popover-floating modal).
    if (root.shadowRoot) {
        results = results.concat(deepQueryAll(root.shadowRoot, selector));
    }
    const all = root.querySelectorAll('*');
    for (const el of all) {
        if (el.shadowRoot) {
            results = results.concat(deepQueryAll(el.shadowRoot, selector));
        }
    }
    return results;
}
return deepQueryAll(arguments[0] || document, arguments[1]);
"""


def _deep_find_all(root, selector):
    """CSS-selector find that also pierces OPEN shadow roots.

    Confirmed live (2026-09-08) via direct JS inspection, in two stages:
    (1) LinkedIn's newer popover-floating modal renders its real content in
    an open shadow root using the EXACT same classic attributes this module
    already targets (data-easy-apply-next-button, artdeco-text-input--label,
    data-test-modal-close-btn, etc.) — so it was never a different DOM, an
    invisible one. (2) That shadow host is a COMPLETELY SEPARATE element
    elsewhere in the document (a `#interop-outlet` portal container) — NOT
    a descendant of the `[role=dialog]` wrapper _modal() finds at all
    (`dialog.contains(shadowHost)` is false). This is a portal-rendering
    pattern: the dialog's visual position is independent of where its
    content actually lives in the DOM tree. Scoping a search to the modal
    element can therefore never find it, however deep the shadow-piercing
    goes — the caller must search from the whole document (pass `driver` or
    any element's `.parent`, not the modal element) for anything inside the
    portal-rendered variant; only the outer dialog-wrapper detection itself
    (_modal()) is scoped, since that IS reachable via plain find_elements.
    Regular find_elements()/
    querySelectorAll() never see past the shadow boundary at all, which is
    what caused every "different DOM variant" symptom today — it was never
    a different DOM, just an invisible one. `root` is the driver (search
    the whole document) or any WebElement (scope to it + shadow roots
    nested under it) — both work since either has/returns an executor with
    .execute_script."""
    executor = root if hasattr(root, "execute_script") else root.parent
    scope = None if root is executor else root
    try:
        return executor.execute_script(_DEEP_QUERY_JS, scope, selector)
    except Exception:
        return []


def _fill_typeahead(driver, target_el, value: str) -> bool:
    """Handles LinkedIn's location/company typeahead fields, confirmed live
    (2026-09-10) via a real DOM dump on a "Location (city)" field: the input
    carries role="combobox" from the start, and typing a plain value renders
    a role="listbox" of role="option" suggestions (e.g. "Pune City,
    Maharashtra, India") — but LinkedIn's own validation rejects the typed
    text unless one of those suggestions is actually clicked ("Please enter
    a valid answer" on Next, looping until max steps). The listbox is
    portal-rendered outside the modal subtree (same pattern as the modal's
    own shadow-DOM content), so it's searched for from `driver`, not the
    field itself.

    Returns True if this field is a typeahead and was handled (suggestion
    clicked, or no usable match found) — the caller should NOT also do a
    plain send_keys fill. Returns False if the field isn't a typeahead at
    all, so the caller's normal text-fill path should run instead.
    """
    if (target_el.get_attribute("role") or "").strip().lower() != "combobox":
        return False

    target_el.click()
    target_el.clear()
    target_el.send_keys(value)

    def _safe_text(el) -> str:
        try:
            return (el.text or "").strip()
        except Exception:
            return ""

    # Confirmed live (2026-09-10): this listbox re-renders continuously as
    # results refine (options render with empty text first, then real text,
    # then get replaced by new elements entirely) — any WebElement reference
    # held across even a few hundred ms is liable to go stale, on a .text
    # read as much as on .click(). So every attempt below does a completely
    # fresh fetch-score-click in one breath, rather than fetching once and
    # reusing a reference (or even a matched-by-text lookup) later.
    best_score_seen = 0
    end = time.time() + 6.0
    while time.time() < end:
        candidates = _visible(_deep_find_all(driver, "[role='listbox'] [role='option']"))
        scored = []
        for opt in candidates:
            text = _safe_text(opt)
            if not text:
                continue
            scored.append((fuzz.partial_ratio(value.strip().lower(), text.lower()), text, opt))
        if not scored:
            time.sleep(0.4)
            continue

        scored.sort(key=lambda t: t[0], reverse=True)
        score, text, opt = scored[0]
        best_score_seen = max(best_score_seen, score)
        if score < 60:
            time.sleep(0.4)
            continue

        try:
            opt.click()
        except Exception:
            try:
                driver.execute_script("arguments[0].click();", opt)
            except Exception:
                time.sleep(0.3)
                continue
        log.info(f"[typeahead] {value!r} -> {text!r} (score={score})")
        return True

    log.warning(f"[typeahead] {value!r}: no confident/clickable suggestion within timeout (best_score_seen={best_score_seen}) — left as typed text")
    return True


def _modal(driver):
    modals = _visible(driver.find_elements(By.CSS_SELECTOR, MODAL_SELECTOR))
    if modals:
        return modals[0]
    modals = _visible(driver.find_elements(By.CSS_SELECTOR, MODAL_SELECTOR_FALLBACK))
    return modals[0] if modals else None


def is_recognized_modal_variant(modal) -> bool:
    """The newer popover-floating variant renders its shadow-DOM content
    asynchronously — confirmed live (2026-09-08) via a poll-and-log
    instrumented run: the outer dialog wrapper is visible immediately after
    click, but button[data-easy-apply-next-button]/label.artdeco-text-input--label
    stayed at 0 for ~1.6s before appearing (next_btns=1 labels=1 at
    attempt 4). A single instant check right after the modal wrapper
    appears is a real race, not a permanently-unsupported DOM — so this
    polls for up to 5s before concluding the variant is genuinely
    unrecognized."""
    try:
        end = time.time() + 5.0
        while True:
            next_btns = _deep_find_all(modal.parent, "button[data-easy-apply-next-button]")
            labels = _deep_find_all(modal.parent, "label.artdeco-text-input--label")
            if next_btns or labels:
                return True
            if time.time() >= end:
                return False
            time.sleep(0.5)
    except Exception as e:
        log.info(f"is_recognized_modal_variant exception: {e}")
        return False


def job_closed_for_applications(driver) -> bool:
    """Best-effort text match for LinkedIn's own "No longer accepting
    applications" banner, so skip reasons in the review queue are accurate
    rather than a generic "button missing" (which could also mean a selector
    broke). Falls back gracefully — the caller already treats "button
    missing" as skip-worthy regardless of this returning True or False."""
    try:
        hits = driver.find_elements(By.XPATH, "//*[contains(text(), 'No longer accepting applications')]")
        return any(h.is_displayed() for h in hits)
    except Exception:
        return False


def _apply_candidates(driver):
    """Every visible button/link whose aria-label or text looks like an
    apply control, tag/class agnostic.

    Confirmed live (2026-09-08): LinkedIn renders the SAME "Easy Apply to
    this job" entry point as at least three different DOM shapes across
    requests for the same account —
      1. <button class="jobs-apply-button" aria-label="Easy Apply...">
      2. <a class="jobs-apply-button" href=".../apply/?openSDUIApplyFlow=..." componentkey="...">
      3. <button type="button" componentkey="..." aria-label="Easy Apply to this job"> — NO class at all
    Matching on class or tag caused real skip/failure bugs each time a new
    shape showed up. aria-label is the one signal that held across all
    three, so both this and find_easy_apply_button match on that alone,
    tag/class agnostic. role='radio' is excluded because it also matches
    the unrelated "Easy Apply filter." toggle pill on search-results pages
    (not usually reachable from here since we navigate straight to
    /jobs/view/<id>/, but excluded defensively anyway)."""
    candidates = driver.find_elements(By.CSS_SELECTOR, "button, a")
    out = []
    for el in candidates:
        try:
            if (el.get_attribute("role") or "").lower() == "radio":
                continue
            label = (el.get_attribute("aria-label") or el.text or "").strip()
            if label:
                out.append((el, label))
        except Exception:
            continue
    return out


def find_external_apply_button(driver):
    """A plain (non-Easy-Apply) 'Apply' button — redirects off-LinkedIn to
    the company's own careers page."""
    candidates = [
        el
        for el, label in _apply_candidates(driver)
        if label.lower().startswith("apply") and not label.lower().startswith(("easy apply", "continue"))
    ]
    candidates = _visible(candidates)
    return candidates[0] if candidates else None


def open_external_application(driver, button) -> bool:
    """Clicks a plain Apply button and switches to wherever it leads
    (LinkedIn commonly opens these in a new tab). Returns True if we ended
    up on a non-LinkedIn page.

    Confirmed live (2026-09-09): the real element here is a plain
    <a target="_blank" href="https://www.linkedin.com/safety/go/?url=...">
    (verified in saved HTML — not a wrong/nested element). A prior
    execute_script("arguments[0].click()") registered with LinkedIn's
    backend (profile-shared toast, job moved to "In progress" — proving the
    componentkey'd onClick handler DID run) but never opened a new tab or
    navigated (window_handles stayed at 1, current_url never left the job
    page — logged directly, not inferred). That handler almost certainly
    calls preventDefault() and does its own window.open(), which Chrome's
    popup blocker silently drops for a script-dispatched click because it
    carries no trusted user-activation — unlike passive anchor-href
    navigation. A real WebDriver click (button.click(), native input via
    the driver, not DOM-level execute_script) carries that activation."""
    _assert_safe_to_click(button)
    original_handles = set(driver.window_handles)
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", button)
    human_sleep(0.5, 1)
    button.click()
    human_sleep(2.5, 4)

    new_handles = set(driver.window_handles) - original_handles
    if new_handles:
        driver.switch_to.window(new_handles.pop())
        human_sleep(1.5, 2.5)

    return "linkedin.com" not in (driver.current_url or "")


def find_easy_apply_button(driver):
    """Matches both a fresh 'Easy Apply to X at Y' button AND a 'Continue
    applying to X at Y' button (shown when a Save'd draft already exists on
    LinkedIn's side, e.g. from an earlier run of this same walker) — both
    open the identical Easy Apply modal, just resuming at a different step.

    Also matches LinkedIn's newer entry-point rendering as `<a
    componentkey="..." href=".../apply/?openSDUIApplyFlow=true...">` instead
    of `<button class="jobs-apply-button">`, AND a THIRD variant — a plain
    `<button type="button" componentkey="...">` with NO class at all
    (confirmed live 2026-09-08 on a different job). Tag and class have
    proven unreliable across LinkedIn's own A/B variants; aria-label is the
    one signal that held in all three, so this matches on that alone via
    _apply_candidates() (tag/class agnostic) rather than a specific
    selector. Earlier code treated any openSDUIApplyFlow link as
    unsupported, which was a false positive — the modal is identical, only
    the entry-point tag/class differs."""
    matches = [
        el
        for el, label in _apply_candidates(driver)
        if label.lower().startswith(("easy apply", "continue applying", "continue"))
    ]
    matches = _visible(matches)
    return matches[0] if matches else None


def click_easy_apply_button(driver, button, timeout: float = 10.0) -> bool:
    """Clicks the entry point, then POLLS for the modal rather than a single
    flat sleep+check — confirmed live (2026-09-08) that the modal can take
    a second or two longer than the sleep to actually render, especially
    for the <a>-tag entry-point variant, causing a false 'didn't open'."""
    _assert_safe_to_click(button)
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", button)
    human_sleep(0.5, 1)
    driver.execute_script("arguments[0].click();", button)

    end = time.time() + timeout
    while time.time() < end:
        if _modal(driver) is not None:
            return True
        time.sleep(0.4)
    return False


def _commit_open_typeahead(modal):
    """LinkedIn sometimes pre-fills a typeahead field (e.g. Location) with a
    partial value and an open suggestion list; the field isn't considered
    valid until a suggestion is explicitly clicked. Best-effort: commit the
    first visible suggestion, if any."""
    hits = _visible(_deep_find_all(modal.parent, ".search-typeahead-v2__hit"))
    if hits:
        log.info(f"Committing open typeahead suggestion: {hits[0].text!r}")
        hits[0].click()
        human_sleep(0.8, 1.3)


def _target_element_for_label(modal, label_el):
    target_id = label_el.get_attribute("for")
    if not target_id:
        return None
    matches = _deep_find_all(modal.parent, f'[id="{target_id}"]')
    return matches[0] if matches else None


def enumerate_labelled_fields(modal):
    """Returns a list of {label_el, target_el, question_text, tag} for every
    label[for]-associated field on the current step. Does not include
    fieldset/radio-group questions — see enumerate_fieldsets."""
    out = []
    labels = _deep_find_all(modal.parent, "label.artdeco-text-input--label, label.fb-dash-form-element__label")
    try:
        log.info(f"[easy_apply] enumerate_labelled_fields: {len(labels)} label(s) matched selector: {[l.text.strip() for l in labels]}")
    except Exception:
        pass
    for label_el in labels:
        target_el = _target_element_for_label(modal, label_el)
        if not target_el:
            # Confirmed live (2026-09-09): this branch drops a label with
            # zero trace — a real occurrence (a submit-retry visit to a
            # question that DID resolve fine at draft-time) left no
            # evidence at all of whether the label was even found, or found
            # but its `for` target didn't resolve (stale/regenerated id?).
            try:
                log.warning(f"[easy_apply] label {label_el.text.strip()!r} has no resolvable target element (for={label_el.get_attribute('for')!r}) — dropped")
            except Exception:
                log.warning("[easy_apply] an unreadable label has no resolvable target element — dropped")
            continue
        try:
            question_text = label_el.text.strip().rstrip("*").strip()
            tag = target_el.tag_name.lower()
            out.append({"label_el": label_el, "target_el": target_el, "question_text": question_text, "tag": tag})
        except Exception as e:
            log.warning(f"Skipping unreadable field: {e}")
    return out


def enumerate_fieldsets(modal):
    """Returns a list of {fieldset_el, question_text, field_type, options:
    [{label_text, input_el}]} for every radio/checkbox question group on the
    current step."""
    out = []
    for fs in _deep_find_all(modal.parent, "fieldset"):
        try:
            legend_els = _deep_find_all(fs, "legend")
            question_text = legend_els[0].text.strip() if legend_els else ""
            inputs = _deep_find_all(fs, "input[type='radio'], input[type='checkbox']")
            if not inputs:
                continue
            field_type = inputs[0].get_attribute("type")
            options = []
            for inp in inputs:
                input_id = inp.get_attribute("id")
                option_label = ""
                if input_id:
                    lbl = _deep_find_all(fs, f'label[for="{input_id}"]')
                    if lbl:
                        option_label = lbl[0].text.strip()
                options.append({"label_text": option_label, "input_el": inp})
            out.append(
                {"fieldset_el": fs, "question_text": question_text, "field_type": field_type, "options": options}
            )
        except Exception as e:
            log.warning(f"Skipping unreadable fieldset: {e}")
    return out


def _fill_labelled_field(driver, field, job_id, job_description, resume_text, applicant_profile, answers_out):
    target_el = field["target_el"]
    tag = field["tag"]
    question_text = field["question_text"]
    if not question_text:
        return

    try:
        current_value = target_el.get_attribute("value") or ""
    except Exception:
        current_value = ""

    if tag == "select":
        select = Select(target_el)
        current_selected = (select.first_selected_option.text or "").strip()
        # Confirmed live (2026-09-09): a "work from office?" select's
        # drafted_answer ended up literally "Select an option" — the
        # placeholder <option> was included in option_texts, so when
        # nothing matched well enough, the fallback-to-first-option logic
        # fell back to the placeholder itself, leaving the field
        # effectively unanswered. Excluding placeholder-like option text
        # from the candidate list up front fixes both the LLM's choices
        # and that fallback.
        option_texts = [
            o.text.strip() for o in select.options
            if o.text.strip() and o.text.strip().lower() not in _SELECT_PLACEHOLDER_TEXT
        ]
        # A real (non-placeholder) value is already chosen — leave it.
        if current_selected and current_selected.lower() not in _SELECT_PLACEHOLDER_TEXT:
            log.info(f"[easy_apply] select {question_text!r} already has value {current_selected!r} — leaving as-is")
            return
        result = draft_answer(job_id, question_text, "select", option_texts, job_description, resume_text, applicant_profile)
        if result["confidence"] == "skipped":
            log.info(f"[easy_apply] select {question_text!r} skipped (voluntary/survey question)")
        else:
            for opt in select.options:
                if opt.text.strip().lower() == result["answer"].strip().lower():
                    select.select_by_visible_text(opt.text)
                    log.info(f"[easy_apply] select {question_text!r} -> {opt.text!r} (confidence={result['confidence']})")
                    break
            else:
                # _validate_choice() should have already guaranteed
                # result["answer"] is one of option_texts — reaching here
                # means a mismatch slipped through (whitespace/case?) worth
                # knowing about, not a silent success.
                if option_texts:
                    select.select_by_visible_text(option_texts[0])
                    result["confidence"] = "low"
                    log.warning(
                        f"[easy_apply] select {question_text!r}: LLM answer {result['answer']!r} matched no "
                        f"option (options={option_texts}) — fell back to first option, confidence forced low"
                    )
        answers_out.append(
            {
                "question_text": question_text,
                "field_type": "select",
                "options": option_texts,
                "drafted_answer": result["answer"],
                "confidence": result["confidence"],
                "source": "llm",
            }
        )
        return

    # text / textarea / numeric inputs
    if current_value.strip():
        log.info(f"[easy_apply] field {question_text!r} already has value {current_value!r} — leaving as-is")
        return  # already pre-filled by LinkedIn (name/phone/email/etc) — leave it
    field_type = target_el.get_attribute("type") or "text"
    # Confirmed live (2026-09-09): a CTC field's reported `type` was plain
    # "text" despite LinkedIn client-side-validating it as decimal-only
    # ("Enter a decimal number larger than 0.0") — `type` alone isn't a
    # reliable numeric signal. `inputmode`/`pattern` are additional real
    # DOM hints some fields DO carry even when `type` doesn't; folded into
    # what's passed to the LLM for sanitization purposes only — the stored
    # answers_out field_type below stays the plain, clean value.
    inputmode = target_el.get_attribute("inputmode") or ""
    pattern = target_el.get_attribute("pattern") or ""
    field_type_hint = " ".join(filter(None, [field_type, inputmode, pattern]))
    result = draft_answer(job_id, question_text, field_type_hint, None, job_description, resume_text, applicant_profile)
    if result["confidence"] == "skipped":
        log.info(f"[easy_apply] field {question_text!r} skipped (voluntary/survey question)")
    else:
        try:
            if not _fill_typeahead(driver, target_el, result["answer"]):
                target_el.click()
                human_sleep(0.2, 0.4)
                target_el.clear()
                for chunk in result["answer"].split(" "):
                    target_el.send_keys(chunk + " ")
            log.info(f"[easy_apply] filled {question_text!r} (type={field_type}, confidence={result['confidence']}) = {result['answer']!r}")
        except Exception as e:
            # Not recorded as an answer below — a failed DOM write must
            # never show up in the review queue as if it succeeded.
            log.warning(f"[easy_apply] could NOT fill field {question_text!r} ({field_type}): {type(e).__name__}: {e}")
            return
    answers_out.append(
        {
            "question_text": question_text,
            "field_type": field_type,
            "drafted_answer": result["answer"],
            "confidence": result["confidence"],
            "source": "llm",
        }
    )


def _fill_fieldset(driver, fieldset, job_id, job_description, resume_text, applicant_profile, answers_out):
    already_checked = any(o["input_el"].is_selected() for o in fieldset["options"])
    if already_checked:
        log.info(f"[easy_apply] fieldset {fieldset['question_text']!r} already has a selection — leaving as-is")
        return

    question_text = fieldset["question_text"]
    option_texts = [o["label_text"] for o in fieldset["options"] if o["label_text"]]
    result = draft_answer(
        job_id, question_text, fieldset["field_type"], option_texts, job_description, resume_text, applicant_profile
    )
    if result["confidence"] == "skipped":
        log.info(f"[easy_apply] fieldset {question_text!r} skipped (voluntary/survey question)")
    else:
        chosen = result["answer"].strip().lower()
        clicked_any = False
        try:
            for opt in fieldset["options"]:
                if opt["label_text"].strip().lower() == chosen:
                    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", opt["input_el"])
                    opt["input_el"].click()
                    clicked_any = True
                    log.info(f"[easy_apply] fieldset {question_text!r} -> {opt['label_text']!r} (confidence={result['confidence']})")
                    break
            if not clicked_any and fieldset["options"]:
                fieldset["options"][0]["input_el"].click()
                result["confidence"] = "low"
                log.warning(
                    f"[easy_apply] fieldset {question_text!r}: LLM answer {result['answer']!r} matched no "
                    f"option (options={option_texts}) — fell back to first option, confidence forced low"
                )
        except Exception as e:
            log.warning(f"[easy_apply] could NOT select fieldset option for {question_text!r}: {type(e).__name__}: {e}")
            return

    answers_out.append(
        {
            "question_text": question_text,
            "field_type": fieldset["field_type"],
            "options": option_texts,
            "drafted_answer": result["answer"],
            "confidence": result["confidence"],
            "source": "llm",
        }
    )


def _find_next_button(modal):
    buttons = _visible(_deep_find_all(modal.parent, "button[data-easy-apply-next-button]"))
    return buttons[0] if buttons else None


def click_next(driver, modal) -> bool:
    button = _find_next_button(modal)
    if not button:
        return False
    _assert_safe_to_click(button)
    try:
        button.click()
    except ElementClickInterceptedException:
        # An open typeahead/dropdown is likely covering it — dismiss and retry once.
        driver.switch_to.active_element.send_keys(Keys.ESCAPE)
        human_sleep(0.5, 1)
        button = _find_next_button(modal)
        if not button:
            return False
        _assert_safe_to_click(button)
        driver.execute_script("arguments[0].click();", button)
    human_sleep(2, 3)
    return True


def close_via_save(driver, recorder=None):
    """The ONLY way this module ever backs out of an in-progress
    application: click Dismiss, then Save (never Discard)."""
    dismiss = _visible(_deep_find_all(driver, "button[data-test-modal-close-btn]"))
    if not dismiss:
        return
    _assert_safe_to_click(dismiss[0])
    dismiss[0].click()
    human_sleep(1.5, 2.5)

    save_btn = _visible(_deep_find_all(driver, "button[data-test-dialog-primary-btn]"))
    if save_btn:
        _assert_safe_to_click(save_btn[0])
        save_btn[0].click()
        human_sleep(1.5, 2.5)
    if recorder:
        _snap(recorder, "closed_via_save")


def walk_job(driver, job_doc: dict, student_id: str, applicant_profile: dict, resumes: list, recorder=None, api_client=None) -> dict:
    """Returns {"status": "drafted"|"skipped"|"failed", "answers": [...],
    "error": str, "debug_run_id": str}. Never clicks Submit/Review."""
    job_id = str(job_doc["_id"])
    job_link = job_doc["job_link"]
    debug_run_id = str(uuid.uuid4())[:8]
    answers: list = []

    try:
        driver.get(job_link)
        human_sleep(2, 3.5)
        _snap(recorder, "job_detail")

        # Click the entry point FIRST, before any other driver interaction.
        # Confirmed live (2026-09-08): fetching the job description first
        # (job_description_fetcher polls up to 15-30s when the newer DOM
        # variant lacks #job-details) delayed the click long enough that it
        # reliably failed to open the modal on every job in a 6-job batch —
        # the <a href="...&trackingId=..."> entry point's click handler (or
        # the tracking token itself) appears to go stale if the page sits
        # too long before the click. Description-fetch + resume selection
        # now happen AFTER the click succeeds, only when actually needed for
        # filling fields.
        apply_button = find_easy_apply_button(driver)
        if not apply_button:
            if job_closed_for_applications(driver):
                return {"status": "skipped", "reason": "no_longer_accepting_applications", "answers": [], "debug_run_id": debug_run_id}

            # NOTE: previously also checked is_unsupported_sdui_apply_flow()
            # here — removed 2026-09-08 after live recon showed that link
            # (a[href*='openSDUIApplyFlow']) opens the IDENTICAL classic Easy
            # Apply modal, just via an <a> entry point instead of a <button>.
            # find_easy_apply_button() now matches that <a> directly, so
            # reaching this branch means no known entry point exists at all.

            external_button = find_external_apply_button(driver)
            if not external_button:
                return {"status": "skipped", "reason": "no_easy_apply_button", "answers": [], "debug_run_id": debug_run_id}

            log.info(f"Job {job_id}: no Easy Apply, found external Apply button — handing off to external_ats_walker")
            if not open_external_application(driver, external_button):
                # 2026-09-08: two live jobs in a row failed this check with no
                # post-click evidence captured (only pre-click job_detail
                # snapshots existed), so the real cause (never left LinkedIn
                # vs. new tab still mid-redirect when checked) couldn't be
                # determined. Capture the actual landed state here so the
                # next occurrence gives real evidence instead of a guess.
                log.info(
                    f"Job {job_id}: external apply check failed — "
                    f"current_url={driver.current_url!r} window_handles={len(driver.window_handles)}"
                )
                _snap(recorder, "external_apply_did_not_leave_linkedin")
                return {"status": "skipped", "reason": "external_apply_did_not_leave_linkedin", "answers": [], "debug_run_id": debug_run_id}

            _snap(recorder, "external_ats_landing")
            from jc_scripts.core.linkedin.apply.external_ats_walker import walk_external_application

            description = job_description_fetcher.fetch_job_description(driver)
            job_description_fetcher.cache_job_description(api_client, job_doc, description)
            chosen_resume = resume_selector.select_resume(job_doc.get("job_title", ""), description, resumes)
            ext_result = walk_external_application(
                driver, job_id, description, chosen_resume.get("resume_text", ""), applicant_profile, recorder
            )
            ext_result["debug_run_id"] = debug_run_id
            ext_result.setdefault("resume_version_used", chosen_resume.get("resume_url", ""))
            return ext_result

        if not click_easy_apply_button(driver, apply_button):
            _snap(recorder, "modal_did_not_open")
            return {"status": "failed", "error": "modal_did_not_open", "answers": [], "debug_run_id": debug_run_id}

        opened_modal = _modal(driver)
        if opened_modal is not None and not is_recognized_modal_variant(opened_modal):
            _snap(recorder, "unrecognized_modal_variant")
            log.warning(f"Job {job_id}: modal opened but uses an unrecognized field/button DOM — leaving untouched")
            return {
                "status": "manual_required",
                "error": "unrecognized_modal_variant",
                "answers": [],
                "debug_run_id": debug_run_id,
            }

        # Modal is open — now safe to spend time fetching description/resume.
        description = job_description_fetcher.fetch_job_description(driver)
        job_description_fetcher.cache_job_description(api_client, job_doc, description)
        chosen_resume = resume_selector.select_resume(job_doc.get("job_title", ""), description, resumes)
        resume_text = chosen_resume.get("resume_text", "")

        for step in range(1, MAX_STEPS + 1):
            modal = _modal(driver)
            if not modal:
                break
            _snap(recorder, f"step{step}_open")

            _commit_open_typeahead(modal)

            labelled_fields = enumerate_labelled_fields(modal)
            fieldsets = enumerate_fieldsets(modal)
            log.info(
                f"[easy_apply] job {job_id} step {step}: "
                f"{len(labelled_fields)} labelled field(s) {[f['question_text'] for f in labelled_fields]}, "
                f"{len(fieldsets)} fieldset(s) {[fs['question_text'] for fs in fieldsets]}"
            )
            for field in labelled_fields:
                _fill_labelled_field(driver, field, job_id, description, resume_text, applicant_profile, answers)
            for fieldset in fieldsets:
                _fill_fieldset(driver, fieldset, job_id, description, resume_text, applicant_profile, answers)

            _snap(recorder, f"step{step}_filled")

            if not click_next(driver, modal):
                log.info(f"No Next button at step {step} for job {job_id} — stopping (Review/Submit zone), {len(answers)} answer(s) so far")
                break
        else:
            log.warning(f"Hit MAX_STEPS={MAX_STEPS} for job {job_id} without reaching a stop point")

        close_via_save(driver, recorder)

        return {
            "status": "drafted",
            "answers": answers,
            "resume_label": chosen_resume.get("label", ""),
            "resume_version_used": chosen_resume.get("resume_url", ""),
            "debug_run_id": debug_run_id,
        }

    except SubmitClickBlocked as e:
        log.error(f"SAFETY STOP for job {job_id}: {e}")
        return {"status": "failed", "error": str(e), "answers": answers, "debug_run_id": debug_run_id}
    except Exception as e:
        log.error(f"walk_job crashed for job {job_id}: {type(e).__name__}: {e}")
        try:
            close_via_save(driver, recorder)
        except Exception:
            pass
        return {"status": "failed", "error": f"{type(e).__name__}: {e}", "answers": answers, "debug_run_id": debug_run_id}


def save_application_draft(student_id: str, job_id: str, batch_id: str, result: dict):
    drafts = get_jc_collection("jobsconfirmed", "applicationdrafts")
    now = datetime.now(timezone.utc)
    doc = {
        "student": ObjectId(student_id),
        "job": ObjectId(job_id),
        "status": result.get("status", "drafted"),
        "batch_id": batch_id,
        "answers": [
            {
                "question_text": a["question_text"],
                "field_type": a["field_type"],
                "drafted_answer": a["drafted_answer"],
                "edited_answer": None,
                "confidence": a.get("confidence", "high"),
                "source": a.get("source", "llm"),
            }
            for a in result.get("answers", [])
        ],
        "resume_version_used": result.get("resume_version_used", ""),
        "draft_error": result.get("error", "") or result.get("reason", ""),
        "debug_run_id": result.get("debug_run_id", ""),
        "updatedAt": now,
    }
    drafts.update_one(
        {"student": ObjectId(student_id), "job": ObjectId(job_id)},
        {"$set": doc, "$setOnInsert": {"createdAt": now}},
        upsert=True,
    )
