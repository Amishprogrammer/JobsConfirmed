"""
Extract text from a student's uploaded resume and cache it on the Student doc
(`resume_text` / `resume_text_extracted_at` / `resume_text_source_url`).

`Student.resume_url` (set by the frontend upload flow, see
jc_backend/controllers/fileController.js:35) is actually a proxy link of the
shape `<BASE_URL>/api/files/get-file/<documentId>`, not a direct object-store
URL. Rather than round-tripping through that authenticated HTTP endpoint from
a backend batch job, we parse the document id back out, look the Document up
directly in Mongo for its {key, storageBucket, mimeType}, and fetch the bytes
straight from MinIO via boto3 (same MINIO_* env vars jc_backend's
uploadService.js uses).

CLI usage (from repo root, with MONGODB_URI/MONGODB_USER/MONGODB_PW and
MINIO_* exported — e.g. `source jc_backend/.env` first):
    python -m jc_scripts.core.linkedin.apply.resume_extractor --student-id <id>
"""

import argparse
import os
import re
from datetime import datetime, timezone
from io import BytesIO

import boto3
import pdfplumber
from bson import ObjectId

from jc_scripts.core.db import get_jc_collection
from jc_scripts.core.logger import log

_DOCUMENT_ID_RE = re.compile(r"/api/files/get-file/([0-9a-fA-F]{24})")


def _s3_client():
    return boto3.client(
        "s3",
        endpoint_url=os.environ.get("MINIO_ENDPOINT", "http://localhost:9000"),
        aws_access_key_id=os.environ.get("MINIO_ACCESS_KEY"),
        aws_secret_access_key=os.environ.get("MINIO_SECRET_KEY"),
    )


def _document_id_from_resume_url(resume_url: str):
    match = _DOCUMENT_ID_RE.search(resume_url)
    return match.group(1) if match else None


def _fetch_resume_bytes(resume_url: str):
    """Returns (bytes, mimeType) for the resume behind a resume_url proxy link."""
    doc_id = _document_id_from_resume_url(resume_url)
    if not doc_id:
        raise ValueError(f"Could not parse a document id out of resume_url: {resume_url}")

    documents = get_jc_collection("jobsconfirmed", "documents")
    doc = documents.find_one({"_id": ObjectId(doc_id)})
    if not doc:
        raise ValueError(f"No Document found for id {doc_id}")

    s3 = _s3_client()
    obj = s3.get_object(Bucket=doc["storageBucket"], Key=doc["key"])
    return obj["Body"].read(), doc.get("mimeType", "")


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    text_parts = []
    with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts).strip()


def extract_and_cache(student_id: str, force: bool = False) -> str:
    students = get_jc_collection("jobsconfirmed", "students")
    student = students.find_one({"_id": ObjectId(student_id)})
    if not student:
        raise ValueError(f"No Student found for id {student_id}")

    resume_url = student.get("resume_url") or ""
    if not resume_url:
        raise ValueError(f"Student {student_id} has no resume_url set")

    already_current = (
        not force
        and student.get("resume_text")
        and student.get("resume_text_source_url") == resume_url
    )
    if already_current:
        log.info(f"Resume text already current for student {student_id}, skipping extraction")
        return student["resume_text"]

    pdf_bytes, mime_type = _fetch_resume_bytes(resume_url)
    if "pdf" not in (mime_type or "").lower():
        raise ValueError(
            f"Resume for student {student_id} is not a PDF (mimeType={mime_type!r}); "
            "only PDF extraction is supported today, re-upload as PDF."
        )

    text = extract_text_from_pdf_bytes(pdf_bytes)

    students.update_one(
        {"_id": ObjectId(student_id)},
        {
            "$set": {
                "resume_text": text,
                "resume_text_extracted_at": datetime.now(timezone.utc),
                "resume_text_source_url": resume_url,
            }
        },
    )
    log.info(f"Extracted {len(text)} chars of resume text for student {student_id}")
    return text


def extract_and_cache_profile_resumes(student_id: str, force: bool = False) -> list:
    """Extract text for every resume registered on ApplicantProfile.resumes[]
    (the job-category-matched resume set — see resume_selector.py), caching
    each one's text back onto its own array element."""
    profiles = get_jc_collection("jobsconfirmed", "applicantprofiles")
    profile = profiles.find_one({"student": ObjectId(student_id)})
    if not profile:
        raise ValueError(f"No ApplicantProfile for student {student_id}")

    results = []
    for resume in profile.get("resumes", []):
        already_current = not force and resume.get("resume_text") and resume.get("resume_text_extracted_at")
        if already_current:
            log.info(f"Resume '{resume['label']}' already extracted, skipping")
            results.append({"label": resume["label"], "text": resume["resume_text"]})
            continue

        pdf_bytes, mime_type = _fetch_resume_bytes(resume["resume_url"])
        if "pdf" not in (mime_type or "").lower():
            log.warning(f"Resume '{resume['label']}' is not a PDF (mimeType={mime_type!r}), skipping")
            continue

        text = extract_text_from_pdf_bytes(pdf_bytes)
        profiles.update_one(
            {"_id": profile["_id"], "resumes._id": resume["_id"]},
            {
                "$set": {
                    "resumes.$.resume_text": text,
                    "resumes.$.resume_text_extracted_at": datetime.now(timezone.utc),
                }
            },
        )
        log.info(f"Extracted {len(text)} chars for resume '{resume['label']}'")
        results.append({"label": resume["label"], "text": text})

    return results


def _parse_args():
    parser = argparse.ArgumentParser(
        description="Extract resume text for a student and cache it on the Student doc "
        "(or, with --profile-resumes, on every ApplicantProfile.resumes[] entry)."
    )
    parser.add_argument("--student-id", required=True, help="Mongo _id of the Student document")
    parser.add_argument("--force", action="store_true", help="Re-extract even if cached text is current")
    parser.add_argument(
        "--profile-resumes",
        action="store_true",
        help="Extract every ApplicantProfile.resumes[] entry instead of the single Student.resume_url",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    if args.profile_resumes:
        results = extract_and_cache_profile_resumes(args.student_id, force=args.force)
        for r in results:
            print(f"--- {r['label']}: {len(r['text'])} chars ---")
            print(r["text"][:500])
            print()
    else:
        result = extract_and_cache(args.student_id, force=args.force)
        print(f"--- extracted {len(result)} chars ---")
        print(result[:2000])
