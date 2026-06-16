import os
import smtplib
import mimetypes
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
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
# --- VAPID Configuration ---
# Keys MUST be supplied via environment. Never commit live keys.
VAPID_PUBLIC_KEY = os.environ.get("VAPID_PUBLIC_KEY", "")
VAPID_PRIVATE_KEY = os.environ.get("VAPID_PRIVATE_KEY", "")
VAPID_SUBJECT = os.environ.get(
    "VAPID_SUBJECT",
    "mailto:updates@jobsconfirmed.local",
)
VAPID_CLAIMS = {
    "sub": VAPID_SUBJECT,
    "aud": "https://fcm.googleapis.com",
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
# Credentials are loaded from the environment. Falling back to no-op-able
# placeholders so importing the module still succeeds in dev/CI; sends will
# fail with a clear error if real values are missing.
EMAIL = os.environ.get("UPDATES_EMAIL_USER", "")
APP_PASSWORD = os.environ.get("UPDATES_EMAIL_APP_PASS", "")
SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))


def _ensure_email_creds():
    if not EMAIL or not APP_PASSWORD:
        raise RuntimeError(
            "Email credentials missing — set UPDATES_EMAIL_USER and "
            "UPDATES_EMAIL_APP_PASS in the environment."
        )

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
        _ensure_email_creds()
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(EMAIL, APP_PASSWORD)
            server.send_message(msg)

        print(f"✅ Email sent to: {', '.join(to_emails)}")

    except Exception:
        print("❌ Error sending email:\n", traceback.format_exc())


def send_html_email(to_emails, subject, html_body, text_fallback=None,
                    reply_to=None):
    """
    Send a styled HTML email. `text_fallback` is the plain-text alternative
    (most clients render the HTML; mobile previews + accessibility tools use
    the text). If not given, a stripped-tags version is auto-generated.
    """
    try:
        if isinstance(to_emails, str):
            to_emails = [to_emails]

        if text_fallback is None:
            import re as _re
            text_fallback = _re.sub(r"<[^>]+>", "", html_body).strip()

        msg = MIMEMultipart("alternative")
        msg["From"] = EMAIL
        msg["To"] = ", ".join(to_emails)
        msg["Subject"] = subject
        if reply_to:
            msg["Reply-To"] = reply_to
        msg.attach(MIMEText(text_fallback, "plain"))
        msg.attach(MIMEText(html_body, "html"))

        _ensure_email_creds()
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(EMAIL, APP_PASSWORD)
            server.send_message(msg)

        print(f"✅ HTML email sent to: {', '.join(to_emails)}")
        return True
    except Exception:
        print("❌ Error sending HTML email:\n", traceback.format_exc())
        return False


def send_email_with_attachment(to_emails, subject, body, attachments=None,
                                html=False, reply_to=None):
    """
    Send an email with one or more file attachments.

    Args:
      to_emails: str or list[str]
      subject:   email subject
      body:      plain text or HTML (toggle via `html=True`)
      attachments: list of file paths (or list of dicts: {path, filename})
      html:      treat body as HTML
      reply_to:  optional Reply-To header

    Returns True on success, False on error.
    """
    if isinstance(to_emails, str):
        to_emails = [to_emails]
    attachments = attachments or []

    try:
        msg = MIMEMultipart()
        msg["From"] = EMAIL
        msg["To"] = ", ".join(to_emails)
        msg["Subject"] = subject
        if reply_to:
            msg["Reply-To"] = reply_to
        msg.attach(MIMEText(body, "html" if html else "plain"))

        for att in attachments:
            if isinstance(att, dict):
                path = att.get("path")
                fname = att.get("filename") or (os.path.basename(path) if path else None)
            else:
                path = att
                fname = os.path.basename(path)
            if not path or not os.path.exists(path):
                print(f"⚠ attachment missing, skipping: {path}")
                continue

            ctype, encoding = mimetypes.guess_type(path)
            if ctype is None or encoding is not None:
                ctype = "application/octet-stream"
            maintype, subtype = ctype.split("/", 1)
            with open(path, "rb") as f:
                part = MIMEBase(maintype, subtype)
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", "attachment", filename=fname)
            msg.attach(part)

        _ensure_email_creds()
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(EMAIL, APP_PASSWORD)
            server.send_message(msg)

        print(f"✅ Email + {len(attachments)} attachment(s) sent to: "
              f"{', '.join(to_emails)}")
        return True
    except Exception:
        print("❌ Error sending email with attachment:\n", traceback.format_exc())
        return False