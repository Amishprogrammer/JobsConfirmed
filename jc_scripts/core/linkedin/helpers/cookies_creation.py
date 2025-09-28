import argparse
from datetime import datetime
from jc_scripts.core.logger import log
from jc_scripts.core.linkedin.helpers.browser_helpers import create_driver, use_cookies_or_login
from jc_scripts.core.db import get_jc_collection, safe_insert

# --- 1. Define the list of accounts to try (Placeholder Data) ---
# NOTE: Replace this with your actual list of dictionaries
LOGIN_ACCOUNTS = [
    {"profile_id": "1", "email": "notesrepo.notehub@gmail.com", "password": "Unpxvat@12"},
    {"profile_id": "2", "email": "videos.directory447@gmail.com", "password": "Unpxvat@12"},
    {"profile_id": "3", "email": "videos.directory013@gmail.com", "password": "Unpxvat@12"}
]
# -----------------------------------------------------------------

jc_profiles = get_jc_collection('jobsconfirmed','admin_profiles')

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

# Argument parsing remains, but it's now optional to pass profile/email/password,
# as the script will primarily use the LOGIN_ACCOUNTS list.
args = argparse.ArgumentParser()
args.add_argument("--profile", type=str, help="Optional profile ID to start with")
args.add_argument("--email", type=str, help="Optional email to start with")
args.add_argument("--password", type=str, help="Optional password to start with")
args = args.parse_args()


def process_login_list(login_list):
    """Iterates through a list of accounts, attempts login, and updates DB."""
    
    # Check for command-line arguments and prioritize them if present
    if args.email and args.password:
        log.info("Using command line arguments for a single login attempt.")
        single_account = {
            "profile_id": args.profile if args.profile else 0,
            "email": args.email,
            "password": args.password
        }
        login_list = [single_account]
        
    for account in login_list:
        profile = account.get("profile_id")
        email = account.get("email")
        password = account.get("password")
        
        if not email or not password or not profile:
            log.warning(f"Skipping account due to missing data: {account}")
            continue

        log.info(f"--- Attempting login for Profile: {profile} ({email}) ---")

        # Create driver session for the specific profile ID
        driver, options = create_driver(session_id=profile, headless=False)
        
        try:
            # Check DB for existing data (cookies)
            profile_data = jc_profiles.find_one({
                "profile": profile, 
                "status": "ACTIVE", 
                "email": email, 
                "password": password
            })
            
            # use_cookies_or_login handles both cookie loading and fresh login
            # It should return True/False based on whether a successful session was established
            login_successful = use_cookies_or_login(driver, email, password, profile, options)
            
            if login_successful:
                log.info(f"✅ Login successful for Profile: {profile}. Inserting/Updating DB.")
                
                # --- Safe Insert Logic ---
                # Define the document structure for safe_insert
                db_document = {
                    "profile": profile,
                    "email": email,
                    "password": password,
                    "status": "ACTIVE",
                    "last_used": datetime.utcnow(),
                    "createdAt": datetime.utcnow() # Keep original createdAt if it exists
                }
                
                # Safe insert/update the document
                safe_insert(jc_profiles, {"profile": profile}, db_document)
                
            else:
                log.warning(f"❌ Login failed for Profile: {profile}. Skipping DB update.")
                
        except Exception as e:
            log.error(f"An error occurred processing profile {profile}: {e}")
            
        finally:
            # Always ensure the driver is closed
            driver.quit()

# --- Execution starts here ---
process_login_list(LOGIN_ACCOUNTS)
log.info("Finished processing all login accounts.")