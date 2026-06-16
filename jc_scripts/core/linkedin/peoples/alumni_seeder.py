"""
Alumni Seeder — Bulk-mark profiles as alumni of a college so referral_messenger
prioritizes them.

Reasoning
---------
TPO has a list of alumni LinkedIn URLs (export from College alumni directory,
LinkedIn Sales Navigator search, etc.). This script ingests that list, upserts
each into `profiles`, sets `priority_target=True`, and tags `alumni_of` with
the college ObjectId. Existing referral_messenger sort already orders by
`priority_target` desc → alumni surface first with zero code change downstream.

Inputs
------
Either:
  - --csv  path  (cols: linkedin_url, name?  — first column is URL)
  - --urls path  (one LinkedIn URL per line)
  - --url  https://... (single profile, repeat the flag)

Required:
  --college <ObjectId>   the college these alumni belong to

Optional:
  --reason "Class of 2018 IIT-B"
  --dry-run

Usage
-----
  python -m jc_scripts.core.linkedin.peoples.alumni_seeder \
      --college 67f12a... --csv ./iitb_alumni.csv --reason "IIT-B"

  python -m jc_scripts.core.linkedin.peoples.alumni_seeder \
      --college 67f12a... --urls ./urls.txt --dry-run
"""
import argparse
import csv
import sys
from datetime import datetime

import pytz
from bson import ObjectId

from jc_scripts.core.db import get_jc_collection, upsert
from jc_scripts.core.logger import log

jc_profiles = get_jc_collection('jobsconfirmed', 'profiles')
jc_colleges = get_jc_collection('jobsconfirmed', 'colleges')


LINKEDIN_HOST_HINTS = ("linkedin.com/in/", "linkedin.com/pub/")


def normalize_linkedin_url(url: str) -> str:
    """Strip query params, fragments, trailing slash. Return canonical form."""
    if not url:
        return ""
    u = url.strip()
    if "?" in u:
        u = u.split("?", 1)[0]
    if "#" in u:
        u = u.split("#", 1)[0]
    u = u.rstrip("/")
    # ensure scheme
    if u.startswith("//"):
        u = "https:" + u
    elif u.startswith("linkedin.com"):
        u = "https://www." + u
    elif u.startswith("www.linkedin.com"):
        u = "https://" + u
    return u


def is_linkedin_url(url: str) -> bool:
    return any(h in (url or "") for h in LINKEDIN_HOST_HINTS)


def read_inputs(args) -> list:
    rows = []  # list of (url, name_or_None)
    if args.csv:
        with open(args.csv, newline="") as f:
            reader = csv.reader(f)
            header = next(reader, None)
            # Best-effort header detection
            url_idx, name_idx = 0, None
            if header:
                for i, col in enumerate(header):
                    c = col.lower().strip()
                    if c in ("url", "linkedin_url", "linkedin", "profile_url", "link"):
                        url_idx = i
                    if c in ("name", "full_name"):
                        name_idx = i
                if not is_linkedin_url(header[url_idx] or ""):
                    pass  # was a real header, skip
                else:
                    # First row IS data — no header. If we didn't find a name
                    # column from labels, default to col 1 when ≥2 cols exist.
                    if name_idx is None and len(header) >= 2:
                        name_idx = 1 if url_idx == 0 else 0
                    rows.append((
                        header[url_idx],
                        header[name_idx] if (name_idx is not None
                                              and name_idx < len(header)) else None
                    ))
            for row in reader:
                if not row:
                    continue
                u = row[url_idx] if url_idx < len(row) else ""
                n = row[name_idx] if (name_idx is not None and name_idx < len(row)) else None
                if u:
                    rows.append((u, n))

    if args.urls:
        with open(args.urls) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    rows.append((line, None))

    if args.url:
        for u in args.url:
            rows.append((u, None))

    return rows


def seed_profile(url: str, name: str, college_id, reason: str, dry_run: bool):
    """Upsert one profile and mark as alumni. Returns dict of action taken."""
    normalized = normalize_linkedin_url(url)
    if not is_linkedin_url(normalized):
        return {"url": url, "action": "skipped_invalid_url"}

    handle = normalized.rstrip("/").split("/")[-1]
    derived_name = name or handle

    set_fields = {
        "link": normalized,
        "name": derived_name,
        "priority_target": True,
        "alumni_of": college_id,
        "alumni_reason": reason or "seeded",
        "updatedAt": datetime.now(pytz.timezone("Asia/Kolkata")),
    }

    existing = jc_profiles.find_one({"link": normalized}, {"_id": 1, "priority_target": 1, "alumni_of": 1})

    if dry_run:
        action = "would_update" if existing else "would_insert"
        return {"url": normalized, "action": action, "name": derived_name,
                "was_priority": bool(existing and existing.get("priority_target"))}

    upsert(jc_profiles, {"link": normalized}, set_fields)
    if existing:
        return {"url": normalized, "action": "updated", "name": derived_name}
    return {"url": normalized, "action": "inserted", "name": derived_name}


def _parser():
    p = argparse.ArgumentParser(description="Seed alumni profiles for a college")
    src = p.add_argument_group("inputs (any combination)")
    src.add_argument("--csv", help="CSV with columns: url[,name]")
    src.add_argument("--urls", help="Text file, one URL per line")
    src.add_argument("--url", action="append", help="Single URL (repeatable)")
    p.add_argument("--college", required=True, help="College ObjectId")
    p.add_argument("--reason", default="",
                   help="Free-text tag (e.g. 'IIT-Bombay CSE 2018')")
    p.add_argument("--dry-run", action="store_true")
    return p


def main():
    args = _parser().parse_args()
    if not (args.csv or args.urls or args.url):
        log.error("Provide at least one of --csv / --urls / --url")
        sys.exit(2)

    try:
        college_id = ObjectId(args.college)
    except Exception:
        log.error(f"Invalid --college ObjectId: {args.college}")
        sys.exit(2)

    college_doc = jc_colleges.find_one({"_id": college_id})
    if college_doc:
        log.info(f"College: {college_doc.get('name', '<unnamed>')} (id={college_id})")
    else:
        log.warning(f"College {college_id} not found in `colleges` "
                    "collection. Continuing anyway — profiles will still tag.")

    rows = read_inputs(args)
    log.info(f"Parsed {len(rows)} input rows")

    stats = {"inserted": 0, "updated": 0, "skipped_invalid_url": 0,
             "would_insert": 0, "would_update": 0}
    for url, name in rows:
        try:
            result = seed_profile(url, name, college_id, args.reason, args.dry_run)
            stats[result["action"]] = stats.get(result["action"], 0) + 1
            log.info(f"  {result['action']:<20} {result.get('name','?'):<30} {result['url']}")
        except Exception as e:
            log.error(f"  error on {url}: {e}")

    log.info(f"=== Alumni Seeder summary: {stats} ===")
    print(f"\nDone: {stats}")


if __name__ == "__main__":
    main()
