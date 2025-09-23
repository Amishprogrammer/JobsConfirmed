import argparse
from jc_scripts.core.logger import log
from jc_scripts.core.linkedin.helpers.browser_helpers import create_driver, use_cookies_or_login, linkedin_login
from jc_scripts.core.db import get_jc_collection, safe_insert, check_duplicate

jc_profiles = get_jc_collection('jobs_confirmed','jc_profiles')

"""
jc_profiles document structure:
{
    "_id": ObjectId,
    "profile": "1",
    "email": "email@address.com"
    "password": "password",
    "status": "ACTIVE" / "INACTIVE",
    "last_used": datetime,
    "createdAt": datetime
}
"""
args = argparse.ArgumentParser()
args.add_argument("--profile", type=str, required=True, help="Profile ID to use")
args.add_argument("--email", type=str, help="Email to use")
args.add_argument("--password", type=str, help="Password to use")
args = args.parse_args()
profile = args.profile
email = args.email
password = args.password
driver, options = create_driver(session_id = profile, headless=False)
profile_data = jc_profiles.find_one({"profile": profile, "status": "ACTIVE", "email": {"$ne": None}, "password": {"$ne": None}})
if profile_data:
    if not email:
        email = profile_data.get("email")
    if not password:
        password = profile_data.get("password")
use_cookies_or_login(driver, email, password, profile, options)
driver.quit()
safe_insert(jc_profiles, {"profile": profile}, {"profile": profile, "email": email, "password": password, "status": "ACTIVE"})