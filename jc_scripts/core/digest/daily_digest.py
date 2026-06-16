"""
Daily Job Digest — Top-N personalized job picks per student, delivered by email.

Sources: jobalerts + jobs + keywords + students + users (+ digest_sends for dedup).

Pipeline:
  1. Resolve target students (--all / --student-id X / --email X --keywords … /
     --profiles-mode for jc_profiles test users).
  2. For each student:
       a. Pull jobalerts in window (default last 24h) matching their
          subscribed_keywords and experience bucket.
       b. Drop jobs already sent in last N days (default 7).
       c. Rank by: keyword-match count × source weight × freshness decay.
       d. Take top K (default 5).
       e. Render HTML, send.
       f. Log to digest_sends.

Run:
  # Smoke against jc_profiles (test addresses)
  python -m jc_scripts.core.digest.daily_digest --profiles-mode --dry-run

  # Real student
  python -m jc_scripts.core.digest.daily_digest --student-id <id>

  # Ad-hoc email by keyword list
  python -m jc_scripts.core.digest.daily_digest \
      --email me@x.com --keywords "python developer,backend" --dry-run

  # Production cron — all students
  python -m jc_scripts.core.digest.daily_digest --all
"""
import argparse
import sys
from datetime import datetime, timedelta, timezone
from html import escape

from bson import ObjectId

from jc_scripts.core.db import get_jc_collection
from jc_scripts.core.logger import log

jc_jobs = get_jc_collection('jobsconfirmed', 'jobs')
jc_jobalerts = get_jc_collection('jobsconfirmed', 'jobalerts')
jc_keywords = get_jc_collection('jobsconfirmed', 'keywords')
jc_students = get_jc_collection('jobsconfirmed', 'students')
jc_users = get_jc_collection('jobsconfirmed', 'users')
jc_jc_profiles = get_jc_collection('jobsconfirmed', 'jc_profiles')
jc_prof_level = get_jc_collection('jobsconfirmed', 'professional_level')
jc_digest_sends = get_jc_collection('jobsconfirmed', 'digest_sends')


SOURCE_WEIGHT = {
    "Indeed": 1.0,
    "LinkedIn": 1.2,
    "Linkedin": 1.2,
    "Instahyre": 1.1,
}
FRESHNESS_HALF_LIFE_H = 24.0   # exponential decay
DEFAULT_WINDOW_HOURS = 24
DEFAULT_DEDUP_DAYS = 7
DEFAULT_TOP_K = 5


# ----------------------------------------------------------------------
# Ranking
# ----------------------------------------------------------------------
def freshness_score(created_at, now):
    """Half-life exponential decay over hours."""
    if not created_at:
        return 0.5
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    hours_old = max(0.0, (now - created_at).total_seconds() / 3600.0)
    return 0.5 ** (hours_old / FRESHNESS_HALF_LIFE_H)


def rank_jobs(jobs_by_id, match_counts_by_job, now):
    """Return sorted list of (job_id, score, job_doc). Higher score = better."""
    scored = []
    for jid, job in jobs_by_id.items():
        match = match_counts_by_job.get(jid, 1)
        src_w = SOURCE_WEIGHT.get(job.get("source", ""), 0.9)
        fresh = freshness_score(job.get("createdAt"), now)
        score = match * src_w * fresh
        scored.append((jid, score, job))
    scored.sort(key=lambda t: t[1], reverse=True)
    return scored


# ----------------------------------------------------------------------
# Student resolution
# ----------------------------------------------------------------------
def resolve_student(student_doc):
    """
    Returns dict: {_id, name, email, keyword_ids[ObjectId], experience_value:int}
    or None if data is broken / no email.
    """
    if not student_doc:
        return None
    user = jc_users.find_one({"_id": student_doc.get("user")}) or {}
    email = user.get("email") or student_doc.get("email")
    if not email:
        log.warning(f"student {student_doc.get('_id')} has no resolvable email")
        return None

    # experience_level — look up ProfessionalLevel by ObjectId, take its `value`
    exp_value = 0
    pl_id = student_doc.get("experience_level")
    if pl_id:
        pl = jc_prof_level.find_one({"_id": pl_id}) or {}
        try:
            exp_value = int(pl.get("value", 0))
        except (TypeError, ValueError):
            exp_value = 0

    return {
        "_id": student_doc.get("_id"),
        "name": student_doc.get("name") or user.get("name") or "there",
        "email": email,
        "keyword_ids": list(student_doc.get("subscribed_keywords", []) or []),
        "experience_value": exp_value,
    }


def ad_hoc_student(email, keyword_texts, experience=0):
    """Build a transient student-like dict for --email mode."""
    kw_ids = []
    for kw_text in keyword_texts:
        d = jc_keywords.find_one({"keyword": kw_text.strip().lower()})
        if d:
            kw_ids.append(d["_id"])
        else:
            log.warning(f"keyword not found: {kw_text!r}")
    return {
        "_id": None,
        "name": email.split("@")[0],
        "email": email,
        "keyword_ids": kw_ids,
        "experience_value": int(experience),
    }


# ----------------------------------------------------------------------
# Fetch + dedup
# ----------------------------------------------------------------------
def fetch_candidate_jobs(student, window_hours, dedup_days):
    """
    Returns (jobs_by_id, match_counts_by_job, kw_text_by_job).

    jobs_by_id: {ObjectId: job_doc}
    match_counts_by_job: {ObjectId: int}  # how many of student's keywords matched
    kw_text_by_job: {ObjectId: [kw_text, ...]}  # for "matched on …" UI
    """
    if not student["keyword_ids"]:
        return {}, {}, {}

    now = datetime.now(timezone.utc)
    cutoff_alerts = now - timedelta(hours=window_hours)

    # Pull recent alerts for any of the student's keywords.
    # NB: in this schema alerts inherit experience from the source-side
    # scrape (insthyre/linkedin_api). Filter by exact match when available.
    query = {
        "keyword": {"$in": student["keyword_ids"]},
        "createdAt": {"$gte": cutoff_alerts},
    }
    # Indeed alerts don't carry experience — relax when student bucket=0
    # (typical fresh-grad default) by NOT filtering on experience.
    if student["experience_value"]:
        query["$or"] = [
            {"experience": student["experience_value"]},
            {"experience": {"$exists": False}},
        ]

    alerts = list(jc_jobalerts.find(query).limit(2000))
    if not alerts:
        return {}, {}, {}

    # Dedup vs prior sends to this student
    cutoff_sends = now - timedelta(days=dedup_days)
    already_sent = set()
    if student["_id"]:
        for d in jc_digest_sends.find({
            "student": student["_id"],
            "sentAt": {"$gte": cutoff_sends},
        }, {"job": 1}):
            already_sent.add(d["job"])
    elif student["email"]:
        for d in jc_digest_sends.find({
            "email": student["email"],
            "sentAt": {"$gte": cutoff_sends},
        }, {"job": 1}):
            already_sent.add(d["job"])

    # Group: job_id -> set of matching keyword_ids
    job_to_kws = {}
    for a in alerts:
        jid = a["job"]
        if jid in already_sent:
            continue
        job_to_kws.setdefault(jid, set()).add(a["keyword"])

    if not job_to_kws:
        return {}, {}, {}

    # Hydrate jobs in one round-trip
    jobs_by_id = {
        j["_id"]: j for j in jc_jobs.find({"_id": {"$in": list(job_to_kws.keys())}})
    }

    # Resolve keyword text for "matched on" UI
    kw_text_cache = {}
    kw_text_by_job = {}
    for jid, kw_ids in job_to_kws.items():
        labels = []
        for kid in kw_ids:
            if kid not in kw_text_cache:
                kd = jc_keywords.find_one({"_id": kid}, {"keyword": 1})
                kw_text_cache[kid] = (kd or {}).get("keyword", "")
            labels.append(kw_text_cache[kid])
        kw_text_by_job[jid] = labels

    match_counts = {jid: len(kws) for jid, kws in job_to_kws.items()}
    return jobs_by_id, match_counts, kw_text_by_job


# ----------------------------------------------------------------------
# Render
# ----------------------------------------------------------------------
HTML_TEMPLATE = """\
<!doctype html>
<html><head><meta charset="utf-8"></head><body style="margin:0;padding:0;background:#f5f7fa;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif;color:#222;">
<table role="presentation" cellspacing="0" cellpadding="0" border="0" width="100%" style="background:#f5f7fa;padding:24px 0;">
<tr><td align="center">
  <table role="presentation" cellspacing="0" cellpadding="0" border="0" width="600" style="background:#ffffff;border-radius:8px;overflow:hidden;box-shadow:0 1px 4px rgba(0,0,0,.06);">
    <tr><td style="padding:24px 28px 8px 28px;">
      <h1 style="margin:0;font-size:22px;color:#0d2d5e;">Hi {name}, your jobs for today</h1>
      <p style="margin:6px 0 0 0;color:#6b7280;font-size:14px;">
        {count} fresh picks from the last {window_h}h, ranked just for you.
      </p>
    </td></tr>
    {rows}
    <tr><td style="padding:18px 28px 28px 28px;border-top:1px solid #eee;color:#6b7280;font-size:12px;">
      You're getting this because you subscribed to keywords: {kw_summary}.<br>
      Reply STOP to pause this digest. — JobsConfirmed
    </td></tr>
  </table>
</td></tr></table></body></html>
"""

ROW_TEMPLATE = """\
<tr><td style="padding:14px 28px;border-top:1px solid #eee;">
  <div style="font-size:16px;font-weight:600;">
    <a href="{link}" style="color:#0d4fa3;text-decoration:none;">{title}</a>
  </div>
  <div style="margin-top:4px;color:#444;font-size:14px;">{company}</div>
  <div style="margin-top:2px;color:#6b7280;font-size:13px;">{location}{meta_sep}{meta}</div>
  <div style="margin-top:6px;color:#0d4fa3;font-size:12px;">
    {source} · matched: {matched_kws}
  </div>
</td></tr>
"""


def render_digest(student, top_jobs, kw_text_by_job, window_hours):
    rows = []
    for jid, score, job in top_jobs:
        labels = kw_text_by_job.get(jid, [])
        meta = job.get("metadata") or ""
        loc = job.get("location") or ""
        if isinstance(loc, list):
            loc = ", ".join(str(x) for x in loc if x)
        rows.append(ROW_TEMPLATE.format(
            link=escape(job.get("job_link") or "#"),
            title=escape(job.get("job_title") or "Untitled role"),
            company=escape(job.get("company") or "Unknown company"),
            location=escape(loc),
            meta_sep=" · " if loc and meta else "",
            meta=escape(meta),
            source=escape(job.get("source") or ""),
            matched_kws=escape(", ".join(labels[:3]) or "—"),
        ))

    student_kws = []
    for kid in student["keyword_ids"][:6]:
        kd = jc_keywords.find_one({"_id": kid}, {"keyword": 1})
        if kd:
            student_kws.append(kd.get("keyword", ""))
    kw_summary = escape(", ".join(k for k in student_kws if k) or "your saved keywords")

    return HTML_TEMPLATE.format(
        name=escape(student["name"]),
        count=len(top_jobs),
        window_h=window_hours,
        rows="".join(rows),
        kw_summary=kw_summary,
    )


# ----------------------------------------------------------------------
# Send + log
# ----------------------------------------------------------------------
def record_sends(student, sent_job_ids, now):
    """Idempotent log of (student/email, job, sentAt) for dedup."""
    if not sent_job_ids:
        return
    docs = []
    for jid in sent_job_ids:
        d = {"job": jid, "sentAt": now}
        if student["_id"]:
            d["student"] = student["_id"]
        if student["email"]:
            d["email"] = student["email"]
        docs.append(d)
    try:
        jc_digest_sends.insert_many(docs, ordered=False)
    except Exception as e:
        log.error(f"failed to record digest_sends: {e}")


def process_one(student, args, now):
    """Run pipeline for one student. Returns dict of stats."""
    stats = {"email": student["email"], "candidates": 0, "sent": 0,
             "dry_run": args.dry_run}
    jobs_by_id, match_counts, kw_text_by_job = fetch_candidate_jobs(
        student, args.window_hours, args.dedup_days)
    stats["candidates"] = len(jobs_by_id)
    if not jobs_by_id:
        log.info(f"[{student['email']}] no candidate jobs in window")
        return stats

    ranked = rank_jobs(jobs_by_id, match_counts, now)
    top = ranked[:args.top_k]
    if args.dry_run:
        log.info(f"[{student['email']}] DRY top {len(top)}:")
        for jid, score_val, j in top:
            log.info(f"  score={score_val:.3f} | {j.get('job_title')!r} @ "
                     f"{j.get('company')!r} | {j.get('source')}")
        stats["sent"] = 0
        return stats

    html = render_digest(student, top, kw_text_by_job, args.window_hours)
    from jc_scripts.core.global_helpers.mailers import send_html_email
    ok = send_html_email(
        to_emails=student["email"],
        subject=f"{len(top)} new jobs picked for you · {now.strftime('%b %d')}",
        html_body=html,
    )
    if ok:
        record_sends(student, [jid for jid, _, _ in top], now)
        stats["sent"] = len(top)
    else:
        log.error(f"[{student['email']}] send failed")
    return stats


# ----------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------
def _parser():
    p = argparse.ArgumentParser(description="Daily personalized job digest")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--all", action="store_true",
                     help="Loop every student in `students` collection")
    src.add_argument("--student-id", help="Single student ObjectId")
    src.add_argument("--email", help="Ad-hoc mode (requires --keywords)")
    src.add_argument("--profiles-mode", action="store_true",
                     help="Use jc_profiles collection (smoke-test addresses)")

    p.add_argument("--keywords", help="Comma-separated keywords (ad-hoc mode)")
    p.add_argument("--experience", type=int, default=0,
                   help="Experience bucket 0..6 (ad-hoc mode)")
    p.add_argument("--top-k", type=int, default=DEFAULT_TOP_K,
                   help=f"Jobs per digest (default {DEFAULT_TOP_K})")
    p.add_argument("--window-hours", type=int, default=DEFAULT_WINDOW_HOURS,
                   help=f"Freshness window (default {DEFAULT_WINDOW_HOURS}h)")
    p.add_argument("--dedup-days", type=int, default=DEFAULT_DEDUP_DAYS,
                   help=f"Don't re-send same job for N days (default {DEFAULT_DEDUP_DAYS})")
    p.add_argument("--dry-run", action="store_true",
                   help="Print ranking, don't email or record sends")
    p.add_argument("--limit", type=int, default=0,
                   help="Cap total students processed (0 = no cap)")
    return p


def main():
    args = _parser().parse_args()
    now = datetime.now(timezone.utc)
    log.info(f"=== Daily Digest run: now={now.isoformat()} dry_run={args.dry_run} ===")

    students = []

    if args.all:
        for s in jc_students.find():
            r = resolve_student(s)
            if r:
                students.append(r)

    elif args.student_id:
        sid = ObjectId(args.student_id) if not isinstance(args.student_id, ObjectId) else args.student_id
        s = jc_students.find_one({"_id": sid})
        r = resolve_student(s)
        if r:
            students.append(r)
        else:
            log.error(f"student {args.student_id} unresolvable")
            sys.exit(1)

    elif args.email:
        if not args.keywords:
            log.error("--email requires --keywords")
            sys.exit(2)
        kws = [k for k in args.keywords.split(",") if k.strip()]
        students.append(ad_hoc_student(args.email, kws, args.experience))

    elif args.profiles_mode:
        # smoke-test mode: use jc_profiles emails + ALL keywords (since these
        # test users have no subscribed_keywords).
        kw_ids = [d["_id"] for d in jc_keywords.find({}, {"_id": 1}).limit(50)]
        for p in jc_jc_profiles.find():
            if not p.get("email"):
                continue
            students.append({
                "_id": None,
                "name": p.get("email", "test").split("@")[0],
                "email": p["email"],
                "keyword_ids": kw_ids,
                "experience_value": 0,
            })

    if args.limit:
        students = students[:args.limit]

    log.info(f"Target students: {len(students)}")

    totals = {"students": len(students), "sent": 0, "candidates": 0, "errors": 0}
    for s in students:
        try:
            stats = process_one(s, args, now)
            totals["sent"] += stats["sent"]
            totals["candidates"] += stats["candidates"]
        except Exception as e:
            log.error(f"[{s.get('email')}] error: {e}", exc_info=True)
            totals["errors"] += 1

    log.info(f"=== Digest summary: {totals} ===")
    print(f"\nDigest run complete: {totals}")


if __name__ == "__main__":
    main()
