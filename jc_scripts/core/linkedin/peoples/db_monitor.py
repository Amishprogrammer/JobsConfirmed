from jc_scripts.core.db import get_jc_collection
import time
import traceback
from jc_scripts.core.global_helpers.mailers import send_email, send_web_push_notification
import json
# --- Mongo Collection ---
profiles = get_jc_collection('jobsconfirmed', 'profiles')

# --- DB Monitor Loop ---
def monitor_db():
    previous_count = 0
    while True:
        try:
            total_count = profiles.count_documents({})
            count = profiles.count_documents({"resume_found": True})

            print(f"[INFO] Total: {total_count}, Resumes Found: {count}")

            # Send alert if increase >= 100 since last alert
            if count - previous_count >= 100:
                send_email(
                    to_emails=["amishsingh1210@gmail.com","013pavanjain@gmail.com", "adityasharma9828sharma@gmail.com"],
                    subject="DB Monitoring Alert",
                    message=(
                        f"Database Update:\n\n"
                        f"Potential Referrals Found: {count}\n\n"
                        f"Total Profiles: {total_count}\n"
                        f"Increase detected of +{count - previous_count} potential referrals."
                    )
                )
                # send_web_push_notification(payload= json.dumps({
                #     "title": "Referral DB",
                #     "body": f"Potential Referrals Found: {count}/{total_count}"
                # }))
                previous_count = count  # Update threshold

            # Wait 1 hour before next check
            time.sleep(3600)

        except Exception:
            print("❌ Error in monitoring loop:\n", traceback.format_exc())
            time.sleep(600)  # Retry after 10 minutes on failure

if __name__ == "__main__":
    print("🚀 Starting DB Monitor...")
    monitor_db()
