"""
Pick the best-matching resume (from ApplicantProfile.resumes[]) for a given
job, by simple keyword overlap against the job title + description.

Kept separate from llm_drafter.py (which drafts the actual field answers)
so the selection step stays cheap and deterministic — no LLM call needed
just to decide which resume's text to feed into the prompt.
"""


def score_resume(resume: dict, job_text: str) -> int:
    text = job_text.lower()
    return sum(1 for kw in resume.get("keywords", []) if kw.lower() in text)


def select_resume(job_title: str, job_description: str, resumes: list) -> dict:
    """Returns the best-scoring resume dict. Ties (including an all-zero
    score, i.e. no keywords matched) are broken in favor of is_primary,
    then first-in-list."""
    if not resumes:
        raise ValueError("No resumes available to select from")

    job_text = f"{job_title or ''} {job_description or ''}"
    scored = [(score_resume(r, job_text), r) for r in resumes]
    best_score = max(s for s, _ in scored)

    tied = [r for s, r in scored if s == best_score]
    return next((r for r in tied if r.get("is_primary")), tied[0])


def _parse_args():
    import argparse

    parser = argparse.ArgumentParser(description="Test resume selection against ApplicantProfile.resumes[].")
    parser.add_argument("--student-id", required=True)
    parser.add_argument("--job-title", required=True)
    parser.add_argument("--job-description", default="")
    return parser.parse_args()


if __name__ == "__main__":
    from bson import ObjectId

    from jc_scripts.core.db import get_jc_collection

    args = _parse_args()
    profiles = get_jc_collection("jobsconfirmed", "applicantprofiles")
    profile = profiles.find_one({"student": ObjectId(args.student_id)})
    if not profile:
        raise SystemExit(f"No ApplicantProfile for student {args.student_id}")

    chosen = select_resume(args.job_title, args.job_description, profile.get("resumes", []))
    print(f"Selected: {chosen['label']}")
