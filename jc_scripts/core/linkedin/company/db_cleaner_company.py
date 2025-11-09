from jc_scripts.core.db import get_jc_collection
import re
from urllib.parse import urlparse

jc_companies = get_jc_collection('jobsconfirmed', 'companies')

def should_delete(link):
    """
    Returns True if the company_link should be deleted:
    - slug is all numbers
    - slug has more than 5 special characters
    """
    if not link:
        return False

    path = urlparse(link).path  # '/company/101037116/' or '/company/%D0%BC%D0%BE.../'
    slug = path.strip("/").split("/")[-1]  # '101037116' or '%D0%BC%D0%BE...'

    # Count special characters
    special_chars_count = len(re.findall(r'[^a-zA-Z0-9&]', slug))

    # Conditions
    if slug.isdigit() or special_chars_count > 5 or special_chars_count/len(slug)>0.5:
        return True
    return False

# Find all links that match the criteria
to_delete = []
for doc in jc_companies.find({}, {"company_link": 1}):
    link = doc.get("company_link")
    if should_delete(link):
        print(link)
        to_delete.append(doc["_id"])

print(f"🗑️ Total records to delete: {len(to_delete)}")

input("Press something to delete else stop the code")
# Delete
if to_delete:
    result = jc_companies.delete_many({"_id": {"$in": to_delete}})
    print(f"✅ Deleted {result.deleted_count} invalid company links.")
