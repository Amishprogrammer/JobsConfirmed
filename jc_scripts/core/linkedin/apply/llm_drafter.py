"""
Local LLM harness for drafting Easy Apply answers via Ollama (model gemma4:e4b
by default, overridable via OLLAMA_MODEL).

`draft_answer()` is the only entrypoint automation code should call. It builds
a prompt from (question, field_type, options, job_description, resume_text,
applicant_profile), calls Ollama's local HTTP API, and validates the output
before returning it — for select/radio fields the answer MUST be one of
`options`, so a fuzzy-match-or-fallback step runs after the raw model call.

Caching is job-scoped (job_id is part of the cache key) because the same
generic question ("do you have a valid driver's license?") recurs verbatim
across many jobs, but job-specific answers ("why do you want to work here?")
must never leak across jobs. The cache lives in a local JSON-file-per-key store under
jc_scripts.core.platform_paths.llm_draft_cache_dir() -- it's an internal,
per-machine memoization aid, not something the Node backend or frontend
ever reads (this used to be a shared Mongo collection; moving it local
drops a MONGO_URI dependency the client-side apply engine has no business
holding, with no externally-visible behavior change).

CLI usage (standalone, no Selenium needed — just tests Ollama connectivity
and the output-validation contract):
    python -m jc_scripts.core.linkedin.apply.llm_drafter
"""

import hashlib
import json
import os
import re

import requests
from rapidfuzz import process as fuzzy_process

from jc_scripts.core.logger import log
from jc_scripts.core.platform_paths import llm_draft_cache_dir

OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "gemma4:e4b")

_MAX_JOB_DESCRIPTION_CHARS = 3000
_MAX_RESUME_CHARS = 3000

# Voluntary demographic/EEO self-identification questions (race, gender,
# veteran/disability status, sexual orientation, etc.) and generic
# marketing-survey questions ("how did you hear about us") — these are
# opinion/identity disclosures, not screening questions the applicant has a
# factual answer to, and guessing at them is worse than leaving them for the
# applicant to fill in themselves during review. Matched case-insensitively
# against the question text; broad substrings are fine here since a false
# match just means a field gets skipped (safe) rather than answered (the
# actual risk).
_SURVEY_SKIP_PATTERNS = (
    "gender", "sex assigned", "race", "ethnicity", "ethnic origin",
    "veteran status", "veteran preference", "disability status",
    "do you have a disability", "sexual orientation", "transgender",
    "self-identif", "self identif", "voluntary self", "eeo ", "eeo-1",
    "equal employment opportunity", "how did you hear about us",
    "how did you find out about this", "referral source",
)


def _is_voluntary_survey_question(question_text: str) -> bool:
    q = (question_text or "").lower()
    return any(p in q for p in _SURVEY_SKIP_PATTERNS)


# Confirmed live (2026-09-09): a CTC field answered "5 LPA" got LinkedIn's
# own "Enter a decimal number larger than 0.0" validation error — the field
# only accepts a bare number, unit text and all. The rendered field_type we
# get from the DOM was just "text" (not "number"), so it can't be used to
# gate this; matching on the question text itself is the reliable signal.
# Confirmed consequence, not just cosmetic: LinkedIn's own "Save this
# application for later" then failed too ("Your application wasn't
# saved") because the form was left in an invalid state.
_NUMERIC_ONLY_QUESTION_PATTERNS = ("ctc", "salary", "notice period", "age")


def _sanitize_numeric_answer(question_text: str, field_type: str, answer: str) -> str:
    """Two independent signals, either one is enough: (1) the question text
    itself looks CTC/salary/notice-period/experience-shaped, or (2) the
    field's own declared type/inputmode/pattern says numeric-only —
    confirmed live (2026-09-09) that relying on question-text alone missed
    this, since the one field we actually inspected reported field_type
    "text" despite being numeric-only-validated; matching the user's own
    observation that these fields "have data type defined" even when our
    own field_type readout doesn't reflect it by name alone. The caller
    passes whatever DOM hints it can read (type/inputmode/pattern
    concatenated) as field_type — this only sanitizes, never blocks, so a
    false positive here just strips non-digit characters from an answer
    that was going to be free text anyway (harmless for a real free-text
    field, since it wouldn't have started with a bare number)."""
    q = (question_text or "").lower()
    ft = (field_type or "").lower()
    numeric_field = any(t in ft for t in ("number", "numeric", "decimal"))
    # "years"+"experience" both present, any order/wording between them
    # ("years of experience", "years of relevant experience", "relevant
    # experience in years") — an exact-phrase list was too brittle against
    # realistic wording variation (confirmed missed "years of relevant
    # experience" in testing).
    numeric_question = (
        any(p in q for p in _NUMERIC_ONLY_QUESTION_PATTERNS)
        or ("year" in q and "experience" in q)
    )
    if not (numeric_field or numeric_question):
        return answer
    match = re.search(r"\d+(\.\d+)?", answer or "")
    return match.group(0) if match else answer


def _cache_key(job_id: str, question_text: str, field_type: str) -> str:
    normalized_question = " ".join(question_text.strip().lower().split())
    raw = f"{job_id}|{normalized_question}|{field_type}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _cache_path(cache_key: str) -> str:
    return os.path.join(llm_draft_cache_dir(), f"{cache_key}.json")


def _get_cached(cache_key: str):
    path = _cache_path(cache_key)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        log.warning(f"LLM draft cache read failed for {cache_key} ({e}); re-drafting")
        return None


def _set_cached(cache_key: str, result: dict):
    try:
        with open(_cache_path(cache_key), "w", encoding="utf-8") as f:
            json.dump(result, f)
    except OSError as e:
        log.warning(f"LLM draft cache write failed for {cache_key} ({e}); continuing uncached")


def _format_applicant_profile(applicant_profile: dict, question_text: str) -> str:
    lines = []
    for key in (
        "work_authorization",
        "notice_period_days",
        "expected_ctc_lpa",
        "years_experience",
        "willing_to_relocate",
        "current_location",
        "phone",
    ):
        value = applicant_profile.get(key)
        if value not in (None, ""):
            lines.append(f"{key}: {value}")

    qa_pairs = applicant_profile.get("qa_pairs") or []
    if qa_pairs:
        patterns = [qa.get("question_pattern", "") for qa in qa_pairs]
        match = fuzzy_process.extractOne(question_text.lower(), patterns, score_cutoff=70)
        if match:
            _matched_pattern, _score, idx = match
            lines.append(f"known_answer_for_similar_question: {qa_pairs[idx].get('answer', '')}")

    return "\n".join(lines)


def _build_prompt(question_text, field_type, options, job_description, resume_text, applicant_profile):
    options_block = (
        f"Allowed options (answer must be exactly one of these): {options}" if options else ""
    )
    return f"""You are drafting an answer to a job application screening question, on behalf of the applicant described below. Be concise and factual. Never invent facts not supported by the resume or profile.

If this is a select/radio question, your answer MUST be exactly one of the allowed options, verbatim.

QUESTION: {question_text}
FIELD TYPE: {field_type}
{options_block}

JOB DESCRIPTION (truncated):
{job_description[:_MAX_JOB_DESCRIPTION_CHARS]}

APPLICANT RESUME (truncated):
{resume_text[:_MAX_RESUME_CHARS]}

APPLICANT PROFILE:
{_format_applicant_profile(applicant_profile, question_text)}

Respond with ONLY the answer text, no preamble, no explanation.
""".strip()


def _call_ollama(prompt: str) -> str:
    response = requests.post(
        f"{OLLAMA_BASE_URL}/api/generate",
        json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
        # Generous timeout: a cold model load (no recent requests, Ollama's
        # keep_alive window expired) can take well over a minute before the
        # first token even starts generating.
        timeout=300,
    )
    response.raise_for_status()
    return response.json().get("response", "").strip()


def _validate_choice(raw_answer: str, options: list):
    if not options:
        return raw_answer, "high"

    if raw_answer in options:
        return raw_answer, "high"

    match = fuzzy_process.extractOne(raw_answer, options, score_cutoff=60)
    if match:
        matched_option, score, _idx = match
        return matched_option, "high" if score >= 85 else "low"

    return options[0], "low"


def draft_answer(
    job_id: str,
    question_text: str,
    field_type: str,
    options: list,
    job_description: str,
    resume_text: str,
    applicant_profile: dict,
) -> dict:
    """Returns {"answer": str, "confidence": "high"|"low"|"skipped", "raw_model_output": str}.
    "skipped" means the caller should leave the field untouched (e.g. a
    voluntary EEO/demographic survey question) rather than fill in an
    answer — the LLM is never even called for these."""
    if _is_voluntary_survey_question(question_text):
        log.info(f"Skipping voluntary survey question (not drafting): {question_text!r}")
        return {"answer": "", "confidence": "skipped", "raw_model_output": ""}

    cache_key = _cache_key(job_id, question_text, field_type)
    cached = _get_cached(cache_key)
    if cached:
        log.info(f"LLM drafter cache hit for job={job_id} question={question_text!r}")
        return cached

    prompt = _build_prompt(
        question_text, field_type, options, job_description, resume_text, applicant_profile
    )
    raw_answer = _call_ollama(prompt)

    if field_type in ("select", "radio"):
        answer, confidence = _validate_choice(raw_answer, options)
    else:
        answer, confidence = _sanitize_numeric_answer(question_text, field_type, raw_answer), ("high" if raw_answer else "low")

    result = {"answer": answer, "confidence": confidence, "raw_model_output": raw_answer}
    _set_cached(cache_key, result)
    log.info(f"Drafted answer (confidence={confidence}) for question={question_text!r}")
    return result


def _parse_args():
    import argparse

    parser = argparse.ArgumentParser(
        description="Standalone test of the LLM drafting harness against Ollama."
    )
    parser.add_argument("--question", default="Do you have a valid driver's license?")
    parser.add_argument("--field-type", default="radio")
    parser.add_argument("--options", nargs="*", default=["Yes", "No"])
    parser.add_argument(
        "--job-description", default="We are hiring a Software Engineer to build backend services."
    )
    parser.add_argument(
        "--resume-text",
        default="Experienced backend engineer, 5 years, no driving required in past roles.",
    )
    parser.add_argument("--job-id", default="cli-test")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    result = draft_answer(
        job_id=args.job_id,
        question_text=args.question,
        field_type=args.field_type,
        options=args.options,
        job_description=args.job_description,
        resume_text=args.resume_text,
        applicant_profile={},
    )
    print(json.dumps(result, indent=2))
