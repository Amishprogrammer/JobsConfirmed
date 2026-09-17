"""
Generic (non-LinkedIn) job-application-form walker for company-owned career
pages — Greenhouse/Lever/Workday/custom ATS/anything a LinkedIn "Apply"
button redirects to off-platform. Entry point: easy_apply_walker.py hands
off here when a job has no Easy Apply button but does have a plain external
Apply link/button.

Safety model (same invariant as easy_apply_walker.py, enforced identically
regardless of who chose the target — see llm_navigator.py's docstring):
  - Every clickable candidate is denylist-filtered in CODE before gemma4
    ever sees it as an option, and re-validated again immediately before
    the actual click.
  - Any input[type=submit] is dropped outright — no LLM judgment needed,
    ATS submit controls are overwhelmingly this type.
  - If no safe candidate exists, or gemma4 can't confidently choose one,
    the walker STOPS. There is no LinkedIn-style "Save and continue later"
    on arbitrary sites, so stopping just means: stop clicking, stop typing,
    leave the tab as-is, report low confidence for the review queue.
  - Bounded to MAX_STEPS iterations as a hard loop-safety cap, since unlike
    LinkedIn's Easy Apply modal there's no reliable universal "no next
    button = done" signal across arbitrary third-party sites.
"""

from selenium.webdriver.common.by import By
from selenium.webdriver.support.select import Select

from jc_scripts.core.linkedin.apply.easy_apply_walker import _SELECT_PLACEHOLDER_TEXT, _deep_find_all
from jc_scripts.core.linkedin.apply.llm_drafter import draft_answer
from jc_scripts.core.linkedin.apply.llm_navigator import choose_next_button
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from jc_scripts.core.logger import log

# Confirmed 2026-09-09 (no live test needed — this follows directly from
# how Selenium's page_source works, not a guess): a real job on a TekWissen/
# iCIMS-style careers page showed "Apply Now"/"Easy Apply" buttons in a
# screenshot, but that text appeared ZERO times in the saved page_source —
# on an otherwise substantial 120KB real page, no iframe, no custom-element
# tag, no known-ATS-vendor script reference, and the debug recorder takes
# the HTML dump and the screenshot back-to-back with no render gap between
# them (ruling out a timing race). page_source is backed by
# documentElement.outerHTML, which by web-platform design never serializes
# an attached shadow root's content — this matches every symptom exactly.
# enumerate_fields/enumerate_safe_button_candidates used plain
# find_elements() (same blind spot querySelectorAll has), so anything
# rendered inside a shadow root was invisible to this walker the whole
# time — the identical class of bug easy_apply_walker.py hit and fixed for
# LinkedIn's own modal. Reusing that same fix here via _deep_find_all
# instead of re-deriving it.

_DENYLIST_TEXT = (
    "submit application", "submit", "apply now", "finish application",
    "complete application", "send application", "finish", "apply for this job",
)
# Confirmed live (2026-09-09): gemma4 picked "Share" over "Apply" as the
# "advance" action on a careers-page job posting — page chrome (share,
# save-job, sign-in, social/print links) was never excluded from the
# candidate list at all, so it was offered as if it were a real navigation
# control. Filtering these out in code is more reliable than prompt wording
# alone against a small model — gemma4 should never even see them.
_NON_NAV_TEXT = (
    "share", "print", "save job", "save this job", "sign in", "log in",
    "login", "follow us", "linkedin.com", "twitter", "facebook", "instagram",
    "language", "cookie", "view all jobs", "back to search", "search jobs",
)
MAX_STEPS = 6


def _normalized_text(el) -> str:
    try:
        aria = (el.get_attribute("aria-label") or "").strip().lower()
        text = (el.text or "").strip().lower()
        return f"{aria} {text}".strip()
    except Exception:
        return ""


def _is_denylisted(el) -> bool:
    return any(bad in _normalized_text(el) for bad in _DENYLIST_TEXT)


def _visible(elements):
    out = []
    for el in elements:
        try:
            if el.is_displayed() and el.is_enabled():
                out.append(el)
        except Exception:
            continue
    return out


def _label_for_field(driver, field_el) -> str:
    field_id = field_el.get_attribute("id")
    if field_id:
        try:
            labels = _deep_find_all(driver, f"label[for='{field_id}']")
            if labels and labels[0].text.strip():
                return labels[0].text.strip()
        except Exception:
            pass
    aria = field_el.get_attribute("aria-label")
    if aria and aria.strip():
        return aria.strip()
    placeholder = field_el.get_attribute("placeholder")
    if placeholder and placeholder.strip():
        return placeholder.strip()
    try:
        # Last-resort fallback only (no id/aria-label/placeholder). XPath's
        # relative-parent lookup on a shadow-DOM-sourced element is
        # unverified — if it fails, this degrades safely to "" (the field
        # is then skipped by enumerate_fields' `if label:` check, not
        # filled blind), not a crash.
        parent_text = field_el.find_element(By.XPATH, "./..").text.strip()
        return parent_text.split("\n")[0][:120]
    except Exception:
        return ""


def enumerate_fields(driver):
    els = _visible(
        _deep_find_all(
            driver,
            "input:not([type=hidden]):not([type=submit]):not([type=button]):not([type=checkbox]):not([type=radio]), textarea, select",
        )
    )
    out = []
    for el in els:
        label = _label_for_field(driver, el)
        if label:
            out.append({"el": el, "label": label, "tag": el.tag_name.lower()})
    log.info(f"[external_ats] enumerated {len(out)} fillable field(s): {[f['label'] for f in out]}")
    return out


def enumerate_safe_button_candidates(driver):
    """Every visible, enabled button/link EXCEPT anything denylisted or
    input[type=submit]. gemma4 only ever sees this pre-filtered list.

    Matches plain <a> tags too, not just a[role='button'] — confirmed live
    (2026-09-08, easy_apply_walker.py's _apply_candidates) that real "Apply"
    controls are frequently styled buttons implemented as bare anchor tags
    with no button role at all; scoping to role='button' silently missed
    those the same way the original Easy Apply entry-point bug did."""
    raw = _visible(_deep_find_all(driver, "button, a, input[type='submit']"))
    candidates = []
    for i, el in enumerate(raw):
        try:
            if (el.get_attribute("type") or "").lower() == "submit":
                continue
        except Exception:
            pass
        if _is_denylisted(el):
            continue
        if any(t in _normalized_text(el) for t in _NON_NAV_TEXT):
            continue
        if not _normalized_text(el):
            continue  # no text, no aria-label — gemma4 has nothing to judge it by
        candidates.append(
            {"index": i, "el": el, "text": (el.text or "").strip(), "aria_label": el.get_attribute("aria-label") or ""}
        )
    return candidates


_COOKIE_DECLINE_TEXT = ("decline", "reject all", "reject", "necessary only", "essential only")
_COOKIE_ACCEPT_TEXT = ("accept all", "accept cookies", "accept", "allow", "i agree", "got it")


def _dismiss_cookie_banner(driver) -> None:
    """Confirmed live (2026-09-09): a fixed cookie-consent banner on a
    company careers page (Warner Bros. Discovery's Workday-hosted posting)
    blocked a real form field click ("element not clickable") before the
    walker ever got a chance to fill anything, landing the whole job in
    manual_required. Best-effort, run once before the first field
    enumeration. Prefers Decline/Reject (this session's standing privacy
    default: most privacy-preserving option unless told otherwise) and only
    falls back to Accept if no decline-style control exists — banners some
    sites use to gate real content behind consent."""
    try:
        buttons = _visible(_deep_find_all(driver, "button, a, a[role='button']"))
    except Exception:
        return
    for wanted in (_COOKIE_DECLINE_TEXT, _COOKIE_ACCEPT_TEXT):
        for el in buttons:
            label = _normalized_text(el)
            if any(t in label for t in wanted):
                try:
                    el.click()
                    log.info(f"[external_ats] dismissed cookie banner via {label!r}")
                    human_sleep(0.5, 1)
                    return
                except Exception:
                    continue


def walk_external_application(driver, job_id: str, job_description: str, resume_text: str, applicant_profile: dict, recorder=None) -> dict:
    """Never clicks anything denylisted, regardless of which side (code
    pre-filter or gemma4's own judgment) would have picked it. Returns
    {"status": "drafted"|"manual_required", "answers": [...]}"""
    answers = []
    form_entered = False
    _dismiss_cookie_banner(driver)

    for step in range(1, MAX_STEPS + 1):
        if recorder:
            recorder.snapshot(f"ext_step{step}_open")

        fields = enumerate_fields(driver)
        if fields:
            form_entered = True
        for field in fields:
            try:
                current_value = field["el"].get_attribute("value") or ""
            except Exception:
                current_value = ""
            if current_value.strip():
                log.info(f"[external_ats] step {step}: field {field['label']!r} already has a value — leaving as-is")
                continue  # already filled — leave it, don't overwrite

            # Confirmed bug (2026-09-09, fixed here): a <select> was never
            # special-cased — .clear() is not a valid operation on a select
            # element, so every dropdown on an external ATS form silently
            # failed into the except block below, every time, forever.
            option_texts = []
            if field["tag"] == "select":
                try:
                    option_texts = [
                        o.text.strip() for o in Select(field["el"]).options
                        if o.text.strip() and o.text.strip().lower() not in _SELECT_PLACEHOLDER_TEXT
                    ]
                except Exception:
                    pass

            result = draft_answer(job_id, field["label"], field["tag"], option_texts or None, job_description, resume_text, applicant_profile)
            if result["confidence"] == "skipped":
                log.info(f"[external_ats] step {step}: field {field['label']!r} skipped (voluntary/survey question)")
                answers.append(
                    {
                        "question_text": field["label"],
                        "field_type": field["tag"],
                        "options": option_texts,
                        "drafted_answer": "",
                        "confidence": "skipped",
                        "source": "llm",
                    }
                )
                continue
            try:
                if field["tag"] == "select":
                    select = Select(field["el"])
                    for opt in select.options:
                        if opt.text.strip().lower() == result["answer"].strip().lower():
                            select.select_by_visible_text(opt.text)
                            break
                    else:
                        if option_texts:
                            select.select_by_visible_text(option_texts[0])
                            result["confidence"] = "low"
                else:
                    field["el"].click()
                    field["el"].clear()
                    for chunk in result["answer"].split(" "):
                        field["el"].send_keys(chunk + " ")
                log.info(
                    f"[external_ats] step {step}: filled field {field['label']!r} "
                    f"(tag={field['tag']}, confidence={result['confidence']}) = {result['answer']!r}"
                )
                answers.append(
                    {
                        "question_text": field["label"],
                        "field_type": field["tag"],
                        "options": option_texts,
                        "drafted_answer": result["answer"],
                        "confidence": result["confidence"],
                        "source": "llm",
                    }
                )
            except Exception as e:
                log.warning(f"[external_ats] step {step}: could NOT fill field {field['label']!r} ({field['tag']}): {type(e).__name__}: {e}")

        if recorder:
            recorder.snapshot(f"ext_step{step}_filled")

        candidates = enumerate_safe_button_candidates(driver)
        if not candidates:
            log.info(f"[external_ats] No safe 'next' candidates at step {step} — stopping (final/submit zone)")
            break

        log.info(f"[external_ats] step {step} candidates (form_entered={form_entered}): {[(c['index'], c['text'] or c['aria_label']) for c in candidates]}")
        chosen_index = choose_next_button(
            [{"index": c["index"], "text": c["text"], "aria_label": c["aria_label"]} for c in candidates],
            form_entered=form_entered,
        )
        if chosen_index is None:
            log.info(f"[external_ats] gemma4 found no confident 'next' choice at step {step} — stopping")
            break

        chosen_el = next((c["el"] for c in candidates if c["index"] == chosen_index), None)
        if chosen_el is None or _is_denylisted(chosen_el):
            log.error(f"[external_ats] SAFETY STOP: chosen button missing or re-failed denylist at step {step}")
            break
        log.info(f"[external_ats] step {step}: gemma4 chose index={chosen_index} text={(chosen_el.text or chosen_el.get_attribute('aria-label') or '')!r}")

        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", chosen_el)
        human_sleep(0.5, 1)
        # Confirmed live (2026-09-09): a synthetic execute_script click on a
        # componentkey'd LinkedIn "Apply" anchor registered with the site's
        # backend but never fired the click handler's window.open() (no
        # trusted user-activation on a script-dispatched click) — a real
        # WebDriver click carries that activation. Using it here too rather
        # than wait for the identical failure mode on a step-advance button.
        try:
            chosen_el.click()
        except Exception as e:
            log.warning(f"[external_ats] step {step}: native click failed ({e}), falling back to JS click")
            driver.execute_script("arguments[0].click();", chosen_el)
        human_sleep(2, 3)

    status = "drafted" if answers else "manual_required"
    return {"status": status, "answers": answers, "error": "" if answers else "no_fields_filled_manual_review_needed"}
