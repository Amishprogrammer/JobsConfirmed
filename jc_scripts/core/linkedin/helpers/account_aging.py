import pytz
# aria-label="React Like"

import random
import argparse
from datetime import datetime
from jc_scripts.core.logger import log
from jc_scripts.core.linkedin.helpers.browser_helpers import create_driver, use_cookies_or_login
from jc_scripts.core.db import get_jc_collection, safe_insert, upsert
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_sleep
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# --- 1. Define the list of accounts to try (Placeholder Data) ---
# NOTE: Replace this with your actual list of dictionaries

# -----------------------------------------------------------------

jc_profiles = get_jc_collection('jobsconfirmed','admin_profiles')

WAIT_TIMEOUT = 10 

def click_show_more_updates_contains(driver):
    """
    Locates and clicks the 'Show more feed updates' button using contains(text(), 'Show more').
    """
    # XPath to find a button element that contains the text "Show more feed updates"
    # We use 'Show more' as it is a unique and stable partial string.
    SHOW_MORE_BUTTON_XPATH = "//button[contains(., 'Show more feed updates')]"
    
    try:
        # Wait until the element is present in the DOM and clickable
        show_more_button = WebDriverWait(driver, WAIT_TIMEOUT).until(
            EC.element_to_be_clickable((By.XPATH, SHOW_MORE_BUTTON_XPATH))
        )
        if show_more_button:
            driver.execute_script("arguments[0].scrollIntoView(true); window.scrollBy(0, -100);", show_more_button)

            # Pause briefly to ensure the scroll action is complete before clicking
            human_sleep()
            driver.execute_script("arguments[0].click();", show_more_button)
            print("[SUCCESS] Clicked 'Show more feed updates' button using contains.")
            return True
        else:
            print("[FAILED] the button must have been changed")
            return False
    except Exception as e:
        print(f"[FAIL] Could not click 'Show more feed updates' using contains: {e}")
        return False

def click_like_button_contains(driver):
    """
    Locates and clicks the first 'Like' button using contains() on the aria-label attribute.
    """
    # XPath to find a button where the aria-label *contains* "Like"
    # This is useful if the full label changes (e.g., "React Like Post 123").
    LIKE_BUTTON_XPATH = "//button[@aria-label='React Like']"

    try:
        # Wait until the element is present and clickable
        like_button = WebDriverWait(driver, WAIT_TIMEOUT).until(
            EC.element_to_be_clickable((By.XPATH, LIKE_BUTTON_XPATH))
        )
        if like_button:
            driver.execute_script("arguments[0].scrollIntoView(true); window.scrollBy(0, -100);", like_button)

        # Pause briefly to ensure the scroll action is complete before clicking
            human_sleep()
            driver.execute_script("arguments[0].scrollIntoView(true);", like_button)
            driver.execute_script("arguments[0].click();", like_button)
            print("[SUCCESS] Clicked 'Like' button using contains.")
            return True
        else:
            print("[FAIL] no like buttons")
            return False
    except Exception as e:
        print(f"[FAIL] Could not click 'Like' button using contains: {e}")
        return False

def click_follow_button(driver):
    """
    Locates and clicks the 'Follow' button using the stable aria-label attribute.
    """
    # XPath targeting a button with the specific accessibility label
    # FOLLOW_BUTTON_XPATH = "//button[@aria-label='Follow Jobcode']"
    
    # ALTERNATE: XPath targeting the button based on the visible text "Follow"
    FOLLOW_BUTTON_TEXT_XPATH = "//button[.//span[text()='Follow']]"
    
    try:
        # Wait until the element is present and clickable
        follow_button = WebDriverWait(driver, WAIT_TIMEOUT).until(
            EC.element_to_be_clickable((By.XPATH, FOLLOW_BUTTON_TEXT_XPATH))
        )
        
        if follow_button:
        # Click the button
            driver.execute_script("arguments[0].scrollIntoView(true); window.scrollBy(0, -100);", follow_button)

            # Pause briefly to ensure the scroll action is complete before clicking
            human_sleep()
            driver.execute_script("arguments[0].click();", follow_button)
            print("[SUCCESS] Clicked the 'Follow' button.")
            return True
        else:
            print("[FAILED] not followed")
            return False
    except Exception as e:
        print(f"[FAIL] Could not click 'Follow' button: {e}")
        return False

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
# args = argparse.ArgumentParser()
# args.add_argument("--profile", type=str, help="Optional profile ID to start with")
# args.add_argument("--email", type=str, help="Optional email to start with")
# args.add_argument("--password", type=str, help="Optional password to start with")
# args = args.parse_args()


def process_login_list(login_list):
    """Iterates through a list of accounts, attempts login, and updates DB."""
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
            db_document = {
                    "profile": profile,
                    "email": email,
                    "password": password,
                    "status": "ACTIVE",
                    "last_used": datetime.now(pytz.timezone('Asia/Kolkata'))
                }
                # Safe insert/update the document
            # use_cookies_or_login handles both cookie loading and fresh login
            # It should return True/False based on whether a successful session was established
            login_successful = use_cookies_or_login(driver, profile, options)
            
            if login_successful:
                upsert(jc_profiles, {"profile": profile}, db_document)
                log.info(f"✅ Login successful for Profile: {profile}. Inserting/Updating DB.")
                for x in range(random.randint(15,20)):
                    # if click_show_more_updates_contains(driver):
                    #     print("[Scrolled]")
                    # human_sleep(5,8)
                    if click_like_button_contains(driver):
                        print("[Liked]")
                    human_sleep(5,8)
                    if x%int(random.randint(2,5)) == 0:
                        click_follow_button(driver)
            else:
                log.warning(f"❌ Login failed for Profile: {profile}. Skipping DB update.")
                
        except Exception as e:
            log.error(f"An error occurred processing profile {profile}: {e}")
            
        finally:
            # Always ensure the driver is closed
            driver.quit()


def fetch_login_profiles():
    """
    Fetches all active profiles from the 'admin_profiles' collection 
    and formats them into a list of dictionaries with profile_id, email, and password.
    """
    
    # --- 1. Get the MongoDB collection ---
    try:
        # Assuming you have a function to get the collection, modify as needed
        admin_profiles_collection = get_jc_collection('jobsconfirmed', 'admin_profiles')
    except Exception as e:
        print(f"Error connecting to or accessing collection: {e}")
        return []

    # --- 2. Query the database ---
    # Fetch only documents where 'status' is 'ACTIVE' and 'email'/'password' exist.
    # We use a projection to fetch only the required fields (_id, profile, email, password).
    query = {
        "profile": '19',
        "status": "ACTIVE",
        "email": {"$ne": None},
        "password": {"$ne": None}
        # "profile": {"$nin": ['20']}
    }
    projection = {
        "_id": 0,  # Exclude the MongoDB ObjectId
        "profile": 1,
        "email": 1,
        "password": 1
    }

    try:
        # Fetch all matching documents
        cursor = admin_profiles_collection.find(query, projection)
    except Exception as e:
        print(f"Error querying database: {e}")
        return []

    # --- 3. Format the results ---
    profile_list = []
    
    for doc in cursor:
        # Map the database keys to the desired output keys
        profile_data = {
            "profile_id": doc.get("profile"), # Maps 'profile' to 'profile_id'
            "email": doc.get("email"),
            "password": doc.get("password")
        }
        # Add to the list only if all required fields are present
        if all(profile_data.values()):
            profile_list.append(profile_data)
        else:
            print(f"Skipped profile due to missing data: {doc.get('profile')}")

    print(f"Successfully fetched {len(profile_list)} active profiles.")
    return profile_list
# --- Execution starts here ---
if __name__ == '__main__':
    process_login_list(fetch_login_profiles())
    log.info("Finished aging all login accounts.")