import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import time
import traceback
from jc_scripts.core.db import get_jc_collection
from pywebpush import webpush, WebPushException
import json

# --- VAPID Configuration (from your client-side code) ---
# NOTE: The public key is needed to sign the claim.
VAPID_PUBLIC_KEY = "REMOVED_VAPID_PUBLIC_KEY"
VAPID_PRIVATE_KEY = "REMOVED_VAPID_PRIVATE_KEY"
VAPID_CLAIMS = {
    # The 'sub' (subscriber) should be a mailto: link for the admin contact
    "sub": "mailto:updates.jobsconfirmed@gmail.com" ,
    "aud": "https://fcm.googleapis.com"
}
# --------------------------------------------------------

# --- User Subscription Information (from your MongoDB document) ---
# This is the format required by pywebpush
SUBSCRIPTION_INFO = {
    "endpoint": "https://fcm.googleapis.com/fcm/send/dwqsxCYxG7k:APA91bE6NgI7LzIpaE6E2xlgv5ylxlBTCH_h8YF3uHWyLU2w4ZAmxJ4CmVcI5GRo2NhM3FKvE51YsKrTxswXoQnDzAdpTMGEjBSnOeVlhOS87bmWprLrR1K8GuujKUjA9sh7hTPM_cJa",
    "keys": {
      "p256dh": 'BJad-hPnZgcpXLjstVlm-Um6BzX72yAtVW9r-Ye_IK6zg0CQIIxQQf1rCgBwtHngWm8o6dDeTSiuvZz3r4UMR9I',
      "auth": 'zrW7CYDnqKhVqtmwZtzGvA'
    }
}
# ------------------------------------------------------------------

# --- Notification Payload ---
# The payload is the data sent to the Service Worker. 
# It is typically a JSON string containing title/body/URL.
NOTIFICATION_PAYLOAD = json.dumps({
    "title": "New Job Alert for College",
    "body": "A new job matching your profile has been posted!",
    "url": "/dashboard/new-jobs"
})
# ----------------------------


def send_web_push_notification(subscription = SUBSCRIPTION_INFO, payload = ''):
    """Sends the Web Push Notification using pywebpush."""
    try:
        response = webpush(
            subscription_info=subscription,
            data=payload,
            vapid_private_key=VAPID_PRIVATE_KEY,
            vapid_claims=VAPID_CLAIMS,
            # Time-To-Live in seconds (e.g., 24 hours)
            ttl=86400 
        )
        print("✅ Web Push Notification sent successfully!")
        # pywebpush doesn't return the message ID, but the status of the push service response
        print(f"Status: {response.status_code} - {response.reason}")

    except WebPushException as ex:
        # Handle specific errors from the push service
        print("❌ WebPushException encountered:")
        if ex.response and ex.response.status_code == 410:
            print("   Subscription is **expired or invalid (410)**. You should remove this subscription from your database.")
        else:
            print(f"   Error: {ex}")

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
        print(message)
        # Connect to Gmail SMTP
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(EMAIL, APP_PASSWORD)
            server.send_message(msg)

        print(f"✅ Email sent to: {', '.join(to_emails)}")

    except Exception:
        print("❌ Error sending email:\n", traceback.format_exc())