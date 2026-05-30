import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import time
import traceback
from jc_scripts.core.db import get_jc_collection
import json

# pywebpush is optional — most hosts don't need web push. Guard the import so
# every consumer that just wants `send_email` can still load on machines
# without the library installed (e.g. CI, dev laptops, locked-down servers).
try:
    from pywebpush import webpush, WebPushException  # type: ignore
    _WEBPUSH_AVAILABLE = True
except Exception:  # pragma: no cover
    webpush = None
    WebPushException = Exception
    _WEBPUSH_AVAILABLE = False

notification_keys = get_jc_collection('jobsconfirmed', 'notification_keys')
# --- VAPID Configuration (from your client-side code) ---
# NOTE: The public key is needed to sign the claim.
VAPID_PUBLIC_KEY = "REMOVED_VAPID_PUBLIC_KEY"
VAPID_PRIVATE_KEY = "REMOVED_VAPID_PRIVATE_KEY"
VAPID_CLAIMS = {
    # The 'sub' (subscriber) should be a mailto: link for the admin contact
    "sub": "mailto:updates.jobsconfirmed@gmail.com" ,
    "aud": "https://fcm.googleapis.com"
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

def get_subscriptions():
    return []
    # Only extract fields used by pywebpush, not the whole MongoDB doc
    return [
        {
            "endpoint": doc['endpoint'],
            "keys": {
                "p256dh": doc['keys']['p256dh'],
                "auth": doc['keys']['auth']
            }
        }
        for doc in notification_keys.find()
    ]
def send_web_push_notification(subscriptions=None, payload=''):
    """Sends the Web Push Notification using pywebpush.

    Disabled by default (the body below is currently unreachable). When
    re-enabled, gate the body on `_WEBPUSH_AVAILABLE` so hosts without
    pywebpush get a no-op instead of NameError.
    """
    return
    if subscriptions is None:
        subscriptions = get_subscriptions()
    if not _WEBPUSH_AVAILABLE:
        print("⚠️ pywebpush not installed; skipping web push")
        return
    for subscription in subscriptions:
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