from pymongo import MongoClient
from bson import ObjectId
from jc_scripts.core.db import get_jc_collection, upsert, safe_insert
import datetime

companies = get_jc_collection('jobsconfirmed', 'companies')
profiles = get_jc_collection('jobsconfirmed', 'profiles')
merge_log = get_jc_collection('jobsconfirmed', 'companies_merge_log')

def normalize_link(link: str) -> str:
    """Normalize link for comparison (ignore trailing slash & lowercase)."""
    if not link:
        return ""
    return link.strip().rstrip("/").lower()

def ensure_trailing_slash(link: str) -> str:
    """Ensure company_link ends with '/'."""
    if not link:
        return ""
    link = link.strip()
    return link if link.endswith("/") else link + "/"

def choose_best_company(duplicates):
    """
    Select the best company doc:
      1. Prefer one with trailing '/'.
      2. If multiple, pick the one with most filled fields.
    """
    with_slash = [d for d in duplicates if str(d.get("company_link", "")).endswith("/")]
    candidates = with_slash if with_slash else duplicates

    def score(doc):
        return sum(bool(v) for k, v in doc.items() if k not in ["_id", "createdAt", "updatedAt"])
    
    return max(candidates, key=score)

def add_missing_slashes():
    """Update all company_link fields to end with '/'."""
    companies_to_fix = companies.find({
        "company_link": {"$exists": True, "$not": {"$regex": "/$"}}
    })

    count = 0
    for company in companies_to_fix:
        new_link = ensure_trailing_slash(company["company_link"])
        companies.update_one(
            {"_id": company["_id"]},
            {"$set": {"company_link": new_link}}
        )
        count += 1
    print(f"✅ Updated {count} company links to include trailing '/'")

def merge_duplicate_companies():
    """Merge duplicate company records and fix profile references."""
    company_groups = {}

    # Step 1: Group by normalized link (ignoring trailing slash)
    for company in companies.find({}):
        normalized = normalize_link(company.get("company_link", ""))
        if not normalized:
            continue
        company_groups.setdefault(normalized, []).append(company)

    # Step 2: Process duplicates
    for link, group in company_groups.items():
        if len(group) <= 1:
            continue

        canonical = choose_best_company(group)
        canonical_id = canonical["_id"]
        duplicate_ids = [c["_id"] for c in group if c["_id"] != canonical_id]

        print(f"\n🧩 Merging {len(group)} duplicates for: {link}")
        print(f"✅ Keeping: {canonical.get('company_link')} ({canonical_id})")
        print(f"🗑️ Removing: {[str(x) for x in duplicate_ids]}")

        # Update profiles to point to canonical company
        update_result = profiles.update_many(
            {"company": {"$in": duplicate_ids}},
            {"$set": {"company": canonical_id}}
        )
        print(f"   ↳ Updated {update_result.modified_count} profiles")

        # Log merge operation (for rollback)
        merge_log.insert_one({
            "canonical_id": canonical_id,
            "duplicates": duplicate_ids,
            "canonical_link": canonical["company_link"],
            "normalized_link": link,
            "timestamp": datetime.datetime.utcnow()
        })

        # Delete duplicate companies
        delete_result = companies.delete_many({"_id": {"$in": duplicate_ids}})
        print(f"   🗑️ Deleted {delete_result.deleted_count} duplicates")

    print("\n✅ Deduplication complete!")

if __name__ == "__main__":
    print("---- Step 1: Ensuring trailing slashes ----")
    add_missing_slashes()

    print("\n---- Step 2: Merging duplicates ----")
    merge_duplicate_companies()