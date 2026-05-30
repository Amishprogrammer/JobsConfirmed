"""Delete invalid LinkedIn company links from `companies` collection.

Runs ONLY when executed as `python -m ...` — importing the module no longer
deletes anything. The script asks for confirmation before deleting unless
--yes is passed.
"""

import argparse
import re
from urllib.parse import urlparse

from jc_scripts.core.db import get_jc_collection


def should_delete(link):
    """
    Returns True if the company_link should be deleted:
    - slug is all numbers
    - slug has more than 5 special characters
    - slug is >50% special characters
    """
    if not link:
        return False

    path = urlparse(link).path
    slug = path.strip("/").split("/")[-1]
    if not slug:
        return False

    special_chars_count = len(re.findall(r'[^a-zA-Z0-9&]', slug))

    if slug.isdigit() or special_chars_count > 5 or special_chars_count / len(slug) > 0.5:
        return True
    return False


def main(auto_yes: bool = False):
    jc_companies = get_jc_collection('jobsconfirmed', 'companies')

    to_delete = []
    for doc in jc_companies.find({}, {"company_link": 1}):
        link = doc.get("company_link")
        if should_delete(link):
            print(link)
            to_delete.append(doc["_id"])

    print(f"🗑️ Total records to delete: {len(to_delete)}")

    if not to_delete:
        print("Nothing to delete.")
        return

    if not auto_yes:
        try:
            ans = input("Press 'y' to delete, anything else to abort: ").strip().lower()
        except EOFError:
            ans = "n"
        if ans != "y":
            print("Aborted.")
            return

    result = jc_companies.delete_many({"_id": {"$in": to_delete}})
    print(f"✅ Deleted {result.deleted_count} invalid company links.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--yes", action="store_true", help="Skip confirmation prompt.")
    args = ap.parse_args()
    main(auto_yes=args.yes)
