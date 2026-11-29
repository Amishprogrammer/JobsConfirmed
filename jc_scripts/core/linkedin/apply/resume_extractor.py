"""
Extract text from a student's uploaded resume(s), cached LOCALLY on the
student's own machine — the client-side counterpart of the original
backend-batch-job version of this module.

Previously this queried Mongo directly for the Student/ApplicantProfile
doc and the Document's {key, storageBucket, mimeType}, then pulled bytes
straight out of MinIO via boto3 (same MINIO_* env vars jc_backend's
uploadService.js uses) — a shortcut that only makes sense for a trusted
backend batch job. A desktop client has no business holding MONGO_URI or
MINIO_* service credentials at all (see the desktop-app plan's client API
surface principle), so this version instead:

  - Fetches resume bytes through ApiClient.fetch_resume_bytes(), which
    calls the backend's existing authenticated file proxy
    (GET /api/files/get-file/:id) with this student's own bearer token --
    the same route the web app's browser already uses to view an uploaded
    resume, just called from Python instead of a <a href>.
  - Caches extracted text to a local file under
    jc_scripts.core.platform_paths.resume_cache_dir(), keyed by the
    resume's document id, instead of writing it back onto the shared
    Student/ApplicantProfile record in Mongo. The extracted text is a
    local performance cache for this machine's own llm_drafter run, not
    state other devices or admins need to see.

CLI usage (from repo root):
    python -m jc_scripts.core.linkedin.apply.resume_extractor \\
        --email you@example.com --password 'yourpassword'
    python -m jc_scripts.core.linkedin.apply.resume_extractor \\
        --token <jwt> --profile-resumes
"""

import argparse
import getpass
import json
import os
import re
from datetime import datetime, timezone
from io import BytesIO

import pdfplumber

from jc_scripts.core.logger import log
from jc_scripts.core.platform_paths import resume_cache_dir
from jc_scripts.service.api_client import ApiClient, ApiError

_DOCUMENT_ID_RE = re.compile(r"/api/files/get-file/([0-9a-fA-F]{24})")


def _document_id_from_resume_url(resume_url: str):
    match = _DOCUMENT_ID_RE.search(resume_url)
    return match.group(1) if match else resume_url.rstrip("/").split("/")[-1]


def _cache_path(document_id: str) -> str:
    return os.path.join(resume_cache_dir(), f"{document_id}.json")


def _read_cache(document_id: str):
    path = _cache_path(document_id)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        log.warning(f"Resume cache read failed for {document_id} ({e}); re-extracting")
        return None


def _write_cache(document_id: str, resume_url: str, text: str):
    payload = {
        "resume_url": resume_url,
        "text": text,
        "extracted_at": datetime.now(timezone.utc).isoformat(),
    }
    with open(_cache_path(document_id), "w", encoding="utf-8") as f:
        json.dump(payload, f)


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    text_parts = []
    with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts).strip()


def _extract_one(client: ApiClient, resume_url: str, force: bool) -> str:
    document_id = _document_id_from_resume_url(resume_url)

    if not force:
        cached = _read_cache(document_id)
        if cached and cached.get("resume_url") == resume_url:
            log.info(f"Resume text already cached locally for document {document_id}, skipping extraction")
            return cached["text"]

    pdf_bytes = client.fetch_resume_bytes(resume_url)
    text = extract_text_from_pdf_bytes(pdf_bytes)
    _write_cache(document_id, resume_url, text)
    log.info(f"Extracted {len(text)} chars of resume text (document {document_id})")
    return text


def extract_and_cache(client: ApiClient, force: bool = False) -> str:
    """Extracts text for the logged-in student's single Student.resume_url
    (the simple/legacy upload slot) and caches it locally."""
    profile = client.get_student_profile()
    student = profile.get("student") or {}
    resume_url = student.get("resume_url") or ""
    if not resume_url:
        raise ValueError("This student has no resume_url set")
    return _extract_one(client, resume_url, force)


def extract_and_cache_profile_resumes(client: ApiClient, force: bool = False) -> list:
    """Extracts text for every resume registered on
    ApplicantProfile.resumes[] (the job-category-matched resume set -- see
    resume_selector.py), caching each one locally by its own document id."""
    resp = client.get_applicant_profile()
    profile = resp.get("data") or {}
    results = []
    for resume in profile.get("resumes", []):
        resume_url = resume.get("resume_url")
        if not resume_url:
            log.warning(f"Resume '{resume.get('label')}' has no resume_url, skipping")
            continue
        try:
            text = _extract_one(client, resume_url, force)
        except ApiError as e:
            log.warning(f"Could not fetch resume '{resume.get('label')}' ({e}), skipping")
            continue
        results.append({"label": resume.get("label"), "text": text})
    return results


def _parse_args():
    parser = argparse.ArgumentParser(
        description="Extract resume text for the logged-in student and cache it locally "
        "(or, with --profile-resumes, every ApplicantProfile.resumes[] entry)."
    )
    parser.add_argument("--token", help="Bearer JWT — skips --email/--password login")
    parser.add_argument("--email", help="Student login email (used with --password if --token is not given)")
    parser.add_argument("--password", help="Student login password (prompted if omitted and --email is given)")
    parser.add_argument("--force", action="store_true", help="Re-extract even if cached text is current")
    parser.add_argument(
        "--profile-resumes",
        action="store_true",
        help="Extract every ApplicantProfile.resumes[] entry instead of the single Student.resume_url",
    )
    return parser.parse_args()


def _client_from_args(args) -> ApiClient:
    if args.token:
        return ApiClient(token=args.token)
    if args.email:
        password = args.password or getpass.getpass("Password: ")
        return ApiClient.login(args.email, password)
    return ApiClient()  # falls back to JC_API_TOKEN env var


if __name__ == "__main__":
    args = _parse_args()
    api_client = _client_from_args(args)
    if args.profile_resumes:
        extracted = extract_and_cache_profile_resumes(api_client, force=args.force)
        for r in extracted:
            print(f"--- {r['label']}: {len(r['text'])} chars ---")
            print(r["text"][:500])
            print()
    else:
        result = extract_and_cache(api_client, force=args.force)
        print(f"--- extracted {len(result)} chars ---")
        print(result[:2000])
