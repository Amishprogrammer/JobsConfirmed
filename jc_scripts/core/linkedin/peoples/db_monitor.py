from jc_scripts.core.db import get_jc_collection
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import time
import traceback

# --- Email Configuration ---
EMAIL = "updates.jobsconfirmed@gmail.com"
APP_PASSWORD = "REMOVED_APP_PASSWORD"  # Use Gmail App Password

# --- Mongo Collection ---
profiles = get_jc_collection('jobsconfirmed', 'profiles')

# --- Email Sender Function ---
def send_email(to_emails, subject, message):
    """
    to_emails: list of email strings
    """
    try:
        # Ensure list format
        if isinstance(to_emails, str):
            to_emails = [to_emails]

        msg = MIMEMultipart()
        msg["From"] = EMAIL
        msg["To"] = ", ".join(to_emails)  # Show all recipients in email
        msg["Subject"] = subject
        msg.attach(MIMEText(message, "plain"))

        # Connect to Gmail SMTP
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(EMAIL, APP_PASSWORD)
            server.send_message(msg)

        print(f"✅ Email sent to: {', '.join(to_emails)}")

    except Exception:
        print("❌ Error sending email:\n", traceback.format_exc())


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
                previous_count = count  # Update threshold

            # Wait 1 hour before next check
            time.sleep(3600)

        except Exception:
            print("❌ Error in monitoring loop:\n", traceback.format_exc())
            time.sleep(600)  # Retry after 10 minutes on failure

if __name__ == "__main__":
    print("🚀 Starting DB Monitor...")
    monitor_db()
