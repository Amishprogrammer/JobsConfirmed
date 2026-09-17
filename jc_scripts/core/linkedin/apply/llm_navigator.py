"""
LLM-driven navigation decision for arbitrary (non-LinkedIn) application forms
— company career pages (Greenhouse/Lever/Workday/custom ATS/etc) that a
LinkedIn "Apply" button redirects to off-platform, where DOM selectors can't
be pre-verified the way they were for easy_apply_walker.py.

CRITICAL SAFETY MODEL: gemma4 proposes, code disposes.
  - The caller (external_ats_walker.py) pre-filters candidate buttons to
    EXCLUDE anything matching the submit/apply-final denylist BEFORE this
    module ever sees them — gemma4 is never offered a submit button as an
    option.
  - This module's output is a plain index into that pre-filtered list; the
    caller re-validates the chosen element against the same denylist again
    right before clicking (defense in depth against a stale reference).
  - gemma4 never decides what counts as "safe to click" — only which of the
    already-safe candidates looks like "next".
"""

import json

from jc_scripts.core.linkedin.apply.llm_drafter import _call_ollama
from jc_scripts.core.logger import log


def choose_next_button(candidate_buttons: list, form_entered: bool = True):
    """candidate_buttons: [{"index": i, "text": str, "aria_label": str}, ...]
    — already pre-filtered by the caller. Returns the chosen index, or None
    if there's no candidate or gemma4 can't confidently choose.

    form_entered: False only for the very first step, before any real form
    field has ever been seen. Confirmed live (2026-09-09): the original
    blanket "never pick Apply" rule was written to stop gemma4 restarting
    an application already in progress (the "Share" mistake happened
    mid-form) — but it just as surely blocked the FIRST click needed to
    even reach the form on a site that lands on a plain job-posting page
    first (a real, distinct case from "Share"): a bare "Apply" was the
    only candidate and the only correct next click, and gemma4 correctly
    refused it, landing the whole job in manual_required for nothing.
    Once real fields have actually been filled, the strict rule applies
    again — that mid-form state is exactly what caused the original bug."""
    if not candidate_buttons:
        return None
    if len(candidate_buttons) == 1:
        return candidate_buttons[0]["index"]

    if form_entered:
        apply_guidance = (
            'In particular, NEVER pick: "Share", "Apply" (starting a fresh application, not '
            'continuing this one), "Save job", "Sign in"/"Log in", social media links '
            '(LinkedIn/Twitter/Facebook), "View all jobs", "Back to search", print/download '
            "links, or language/cookie selectors — none of these advance the form you are filling in."
        )
    else:
        apply_guidance = (
            "You have NOT reached the application form yet — this is a job-posting/landing page. "
            'A plain "Apply"/"Apply Now" button IS the correct next click here if present (it opens '
            "the actual application). Still NEVER pick: \"Share\", \"Save job\", \"Sign in\"/\"Log in\", "
            'social media links, "View all jobs", "Back to search", print/download links, or '
            "language/cookie selectors."
        )

    prompt = f"""You are navigating a job application FORM on a company careers page. Below are the ONLY buttons you are allowed to consider — anything resembling "Submit"/"Apply now"/"Finish"/"Send application" has already been removed from this list for safety, so do not look for those.

Pick the ONE button most likely to advance toward/through this specific job's application (e.g. "Apply", "Next", "Continue", "Save and continue", "Proceed"). These are typically primary/highlighted buttons, not incidental page chrome.

Do NOT pick a button just because it is present on the page. {apply_guidance}

If NO button in the list is clearly the right advance action, respond with exactly: NONE. It is always safer to say NONE than to guess.

BUTTONS:
{json.dumps(candidate_buttons, indent=2)}

Respond with ONLY the index number of your choice, or the word NONE. No explanation.
"""
    raw = _call_ollama(prompt).strip()
    if raw.upper().startswith("NONE"):
        return None
    try:
        chosen_index = int("".join(ch for ch in raw.split()[0] if ch.isdigit() or ch == "-"))
    except (ValueError, IndexError):
        log.warning(f"llm_navigator: unparseable response {raw!r}")
        return None
    valid_indices = {b["index"] for b in candidate_buttons}
    if chosen_index not in valid_indices:
        log.warning(f"llm_navigator: chose out-of-range index {chosen_index} (valid: {valid_indices})")
        return None
    return chosen_index
