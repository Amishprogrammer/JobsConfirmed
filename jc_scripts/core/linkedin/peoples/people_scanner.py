"""
LinkedIn People Profile Scanner - With Database State Management + Safe Driver Cleanup
======================================================================================

Stores state in MongoDB (not globals) so it survives:
- Consumer restarts
- Process crashes
- Multiple consumer instances

Includes safe driver cleanup to prevent WinError 6 crash.
"""

import os
import json
import random
import pytz
import re
import gc
from bson import ObjectId
from datetime import datetime, timedelta
import time
from typing import Optional

from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By

from jc_scripts.core.logger import log
from jc_scripts.core.db import get_jc_collection, upsert
from jc_scripts.core.linkedin.helpers.humanize_helpers import (
    human_sleep,
    random_browsing_action,
    human_scroll
)
from jc_scripts.core.linkedin.helpers.browser_helpers import (
    save_screenshot_on_error,
    create_driver,
    use_cookies_or_login
)
from jc_scripts.core.linkedin.helpers.account_aging import click_like_button_contains
from jc_scripts.core.global_helpers.mailers import send_email

from jc_scripts.core.rabbitmq import Consumer

# ========================
# Database Collections
# ========================
jc_profiles = get_jc_collection("jobsconfirmed", "profiles")
jc_admin_profiles = get_jc_collection("jobsconfirmed", "admin_profiles")
jc_consumer_logs = get_jc_collection("jobsconfirmed", "consumer_logs")
jc_consumer_state = get_jc_collection("jobsconfirmed", "consumer_state")

# ========================
# Configuration
# ========================
ADMIN_EMAIL = "amishsingh1210@gmail.com"
ACCOUNT_COOLDOWN_HOURS = 8
CONSUMER_NAME = "profile_scanner"
DAILY_LIMIT_ENV = "JC_PROFILE_DAILY_LIMIT"
DAILY_LIMIT_DEFAULT_RANGE = (40, 60)


def _resolve_daily_limit():
    """Return JC_PROFILE_DAILY_LIMIT (positive int) if set, else random fallback."""
    raw = os.environ.get(DAILY_LIMIT_ENV, "").strip()
    if raw:
        try:
            n = int(raw)
            if n > 0:
                return n
        except ValueError:
            log.warning(f"{DAILY_LIMIT_ENV}={raw!r} not int; using random fallback")
    return random.randint(*DAILY_LIMIT_DEFAULT_RANGE)

# Referral-signal regex sets — used by evaluate_referral_signals.
# Rule: a profile only scores when a CONTEXT pattern co-occurs with a CONTACT
# pattern in the same ~400 char window. Single-keyword hits (e.g. lone "refer")
# do NOT score — they were the dominant source of false positives in the old
# flat KEYWORDS list. Phone/email regexes also require a lead-in word, so raw
# digit strings (timestamps, post IDs, view counts) and addresses embedded in
# reshared marketing content no longer trigger a hit.

CONTEXT_PATTERNS = [
    r"\breferral(?:s)?\b",
    r"\brefer (?:a |an |someone|candidate)",
    r"\b(?:we'?re |i'?m )?hiring\b",
    r"\bopen (?:role|req|requisition|position|opening)\b",
    r"\bopening(?:s)?\b",
    r"\b(?:looking|searching) for\b",
    r"\bjoin (?:my|our|the) team\b",
    r"\bbackfill\b",
    r"\b(?:actively )?recruiting\b",
    r"\bnew (?:role|opportunity) at\b",
]

CONTACT_PATTERNS = [
    r"\bdm me\b",
    r"\bping me\b",
    r"\bmessage me\b",
    r"\bdrop (?:me )?an? (?:dm|note|message)\b",
    r"\breach out\b",
    r"\bemail me\b",
    r"\bconnect with me\b",
    r"\bcontact me (?:at|on)\b",
    r"\bget in touch\b",
]

# Phone requires lead-in to avoid matching post IDs / timestamps / view counts.
# Lead-in optionally followed by "at|on|via|@" then the number with at least 8
# digits separated by space/dot/dash.
PHONE_PATTERN = (
    r"(?:phone|mobile|call(?: me)?|tel|whatsapp|wa|cell|reach me at)"
    r"(?:\s+(?:at|on|via|@))?[\s:|@-]*"
    r"\+?\d[\d\s\.\-]{7,}\d"
)

# Contextual email — preceded by an explicit "email/mail/reach me at" hint.
# Scored higher (+3) because the address is clearly the owner's invitation.
EMAIL_CONTEXT_PATTERN = (
    r"(?:email|mail|reach)(?: me)?(?: at)?[\s:|-]+"
    r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}"
)

# Free-floating email — any address in the feed text. Lower-weight (+2)
# because the address may not be the owner's, but it still opens a
# communication channel worth flagging for triage. System mailers / boilerplate
# addresses are filtered out via EMAIL_NOISE_RE below.
EMAIL_FREE_PATTERN = r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}"

# Skip-list applied to free-floating email matches. Two kinds of noise:
#   1. Boilerplate local-parts (noreply / donotreply / postmaster / etc.) —
#      these are bounce / system replies, not human comm channels.
#   2. LinkedIn's own domains — every notification email LinkedIn sends ends
#      up as plain text in someone's feed eventually; not a referral signal.
EMAIL_NOISE_RE = re.compile(
    # Bounce / system mailers only. NOT filtering generics like hr@ / jobs@ /
    # careers@ — those are exactly the inbound channels we want to flag.
    r"^(?:noreply|no-reply|donotreply|do-not-reply|"
    r"mailer-daemon|postmaster|abuse|admin|webmaster)@"
    r"|@(?:linkedin\.com|email\.linkedin\.com|inmail\.com)$",
    re.IGNORECASE,
)

# ========================
# Global State (for current session)
# ========================
driver = None

# ========================
# Driver Management (SAFE!)
# ========================

def safe_quit_driver(driver_obj):
    """
    Safely quit driver without exceptions.
    
    Handles:
    - Already closed drivers
    - Invalid handles (WinError 6)
    - Zombie processes
    """
    if not driver_obj:
        return
    
    try:
        driver_obj.quit()
        log.info("✅ Driver closed gracefully")
    except OSError as e:
        # Handle "invalid handle" error (Windows specific - WinError 6)
        if "invalid handle" in str(e).lower() or "WinError 6" in str(e):
            log.warning(f"Driver already closed (invalid handle) - OK")
        else:
            log.error(f"OSError closing driver: {e}")
    except Exception as e:
        log.warning(f"Error closing driver: {type(e).__name__}: {e}")
    
    finally:
        # Force cleanup
        try:
            gc.collect()
            log.debug("Garbage collected")
        except:
            pass


# ========================
# State Management Functions
# ========================

def init_consumer_state():
    """Initialize consumer state in database."""
    try:
        state = jc_consumer_state.find_one({"consumer": CONSUMER_NAME})
        if not state:
            jc_consumer_state.insert_one({
                "consumer": CONSUMER_NAME,
                "processed_today": 0,
                "current_profile": None,
                "daily_limit": _resolve_daily_limit(),
                "updatedAt": datetime.utcnow()
            })
            log.info(f"✅ Initialized consumer state")
        else:
            log.info(f"✅ Loaded existing consumer state: processed={state.get('processed_today')}, limit={state.get('daily_limit')}")
    except Exception as e:
        log.error(f"Failed to init state: {e}")


def get_consumer_state():
    """Get current state from database."""
    try:
        state = jc_consumer_state.find_one({"consumer": CONSUMER_NAME})
        if not state:
            init_consumer_state()
            state = jc_consumer_state.find_one({"consumer": CONSUMER_NAME})
        return state
    except Exception as e:
        log.error(f"Failed to get state: {e}")
        return {}


def update_consumer_state(updates):
    """Update state in database."""
    try:
        jc_consumer_state.update_one(
            {"consumer": CONSUMER_NAME},
            {"$set": {
                **updates,
                "updatedAt": datetime.utcnow()
            }}
        )
    except Exception as e:
        log.error(f"Failed to update state: {e}")


def increment_processed_count():
    """Increment processed count. Touch updatedAt so the company_scanner
    gate can detect that profile work is still in progress."""
    try:
        jc_consumer_state.update_one(
            {"consumer": CONSUMER_NAME},
            {"$inc": {"processed_today": 1},
             "$set": {"updatedAt": datetime.utcnow()}}
        )
    except Exception as e:
        log.error(f"Failed to increment count: {e}")


def try_reserve_daily_slot():
    """Atomically reserve a slot under the daily limit.

    Returns the post-increment processed_today value if a slot was reserved,
    or None if the limit is already reached. Prevents the read-then-increment
    race that lets multiple consumers blow past the daily limit.
    """
    try:
        # Use aggregation pipeline update (Mongo 4.2+) so we can compare
        # against daily_limit in the same atomic operation.
        result = jc_consumer_state.find_one_and_update(
            {
                "consumer": CONSUMER_NAME,
                "$expr": {"$lt": ["$processed_today", "$daily_limit"]},
            },
            {"$inc": {"processed_today": 1},
             "$set": {"updatedAt": datetime.utcnow()}},
            return_document=True,
        )
        if not result:
            return None
        return result.get("processed_today")
    except Exception as e:
        log.error(f"try_reserve_daily_slot failed: {e}")
        return None


def reset_daily_state():
    """Reset daily counts ONLY if last reset was on a previous day.
    Prevents the infinite reset-on-hit loop that pushed usage past LinkedIn's safe band.
    """
    try:
        from datetime import date
        state = get_consumer_state() or {}
        last_reset = state.get("last_reset_date")
        today = date.today().isoformat()
        if last_reset == today:
            log.warning("Daily limit already hit today; refusing to reset until tomorrow")
            return False
        new_limit = _resolve_daily_limit()
        update_consumer_state({
            "processed_today": 0,
            "current_profile": None,
            "daily_limit": new_limit,
            "last_reset_date": today,
        })
        log.warning(f"✅ Daily state reset. New limit: {new_limit}")
        return True
    except Exception as e:
        log.error(f"Failed to reset daily state: {e}")
        return False


# ========================
# Utility Functions
# ========================

def log_activity(profile_name: str, status: str, error_msg: Optional[str] = None):
    """Log consumer activity to database."""
    try:
        log_entry = {
            "timestamp": datetime.utcnow(),
            "consumer": CONSUMER_NAME,
            "profile_name": profile_name,
            "status": status,
            "error": error_msg,
            "createdAt": datetime.utcnow()
        }
        jc_consumer_logs.insert_one(log_entry)
        log.info(f"✅ Activity logged: {profile_name} - {status}")
    except Exception as e:
        log.error(f"Failed to log activity: {e}")


def send_alert_email(profile_name: str, error_occurred: bool = False, error_msg: Optional[str] = None):
    """Send email on FAILURE only. Success path is silent to avoid mailbox spam."""
    try:
        if not error_occurred:
            return
        subject = f"❌ FAILED - Profile Scanner: {profile_name}"
        message = f"Profile: {profile_name}\nError: {error_msg or 'Unknown'}\nTime: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}"
        send_email(to_emails=[ADMIN_EMAIL], subject=subject, message=message)
        log.info(f"✅ Alert email sent for {profile_name}")
    except Exception as e:
        log.error(f"Failed to send email: {e}")


def get_available_admin_profile(collection, acc_type):
    """Get available admin profile."""
    import os as _os
    pinned = _os.environ.get("JC_ADMIN_PROFILE")
    if pinned:
        profile = collection.find_one_and_update(
            {"profile": pinned, "status": {"$ne": "INACTIVE"}},
            {"$set": {"status": "INACTIVE", "updatedAt": datetime.utcnow()}},
        )
        if profile:
            log.info(f"✅ Pinned admin account (JC_ADMIN_PROFILE): {pinned} [claimed atomically]")
            return profile
        if collection.find_one({"profile": pinned}):
            log.warning(f"Pinned account {pinned} held by another consumer; waiting")
            return None
        log.error(f"JC_ADMIN_PROFILE={pinned} not found in admin_profiles")
        return None
    eight_hours_ago = datetime.utcnow() - timedelta(hours=ACCOUNT_COOLDOWN_HOURS)

    query = {
        "status": "ACTIVE",
        "profile": {"$exists": True, "$ne": ""},
        "$and": [
            {
                "$or": [
                    {"last_used": {"$lt": eight_hours_ago}},
                    {"last_used": {"$exists": False}},
                ]
            },
            {
                "$or": [
                    {"status": {"$ne": "INACTIVE"}},
                    {"status": {"$exists": False}},
                ]
            },
            {
                "$or": [
                    {"usage_type": {"$ne": acc_type}},
                    {"usage_type": {"$exists": False}},
                ]
            }
        ]
    }

    profile = collection.find_one(query, sort=[('last_used', 1)])

    if not profile:
        return None

    profile_name = profile.get('profile', 'Unknown')
    log.info(f"✅ Selected admin account: {profile_name}")
    upsert(collection, {'profile': profile_name}, {'status': 'INACTIVE'})
    return profile


def mark_profile_as_used(session_id: str):
    """Mark profile as used. Keeps status=INACTIVE so lock stays held during browser work.

    Preserves the admin's pre-assigned `usage_type` tag when running in pinned
    mode (JC_ADMIN_PROFILE set) — otherwise overwriting it would erase the
    operator's deliberate account-to-role mapping (e.g. profile 19 ↔ 'company').
    """
    try:
        updates = {
            'last_used': datetime.utcnow(),
            'updatedAt': datetime.utcnow(),
        }
        if not os.environ.get("JC_ADMIN_PROFILE"):
            updates['usage_type'] = 'profile'
        upsert(jc_admin_profiles, {'profile': session_id}, updates)
        log.info(f"✅ Profile {session_id} marked as used (lock held)")
    except Exception as e:
        log.error(f"Failed to mark profile: {e}")


def release_profile(session_id: str):
    """Release lock — set status back to ACTIVE so other consumers can grab."""
    try:
        upsert(
            jc_admin_profiles,
            {'profile': session_id},
            {'status': 'ACTIVE', 'updatedAt': datetime.utcnow()},
        )
        log.info(f"🔓 Profile {session_id} released")
    except Exception as e:
        log.error(f"Failed to release profile: {e}")


def _pattern_spans(text: str, patterns) -> list:
    """Collect (start, end, match_text) for every regex in `patterns`."""
    out = []
    for p in patterns:
        for m in re.finditer(p, text, flags=re.IGNORECASE):
            out.append((m.start(), m.end(), m.group()))
    return out


def evaluate_referral_signals(text: str) -> dict:
    """Score `text` 0-10 for referral potential.

    Returns {score, signals, snippet}. A profile only scores when a CONTEXT
    word co-occurs with a CONTACT word in the same ~400 char window (the
    "two-signal AND" rule). Phone/email matches require lead-in words. Each
    fired heuristic is named in `signals`; the strongest hit's surrounding
    text is captured in `snippet` for operator triage.
    """
    if not text or not text.strip():
        return {"score": 0, "signals": [], "snippet": ""}

    score = 0
    signals: list = []
    snippet = ""

    ctx_spans = _pattern_spans(text, CONTEXT_PATTERNS)
    contact_spans = _pattern_spans(text, CONTACT_PATTERNS)

    # Two-signal AND with proximity — primary heuristic, weighted highest.
    for c1 in ctx_spans:
        for c2 in contact_spans:
            if abs(c1[0] - c2[0]) <= 400:
                score = max(score, 5)
                signals.append(f"context+contact[{c1[2]!r}~{c2[2]!r}]")
                lo = max(0, min(c1[0], c2[0]) - 80)
                hi = min(len(text), max(c1[1], c2[1]) + 80)
                snippet = " ".join(text[lo:hi].split())
                break
        if score:
            break

    m = re.search(PHONE_PATTERN, text, flags=re.IGNORECASE)
    if m:
        score += 3
        signals.append(f"phone+context[{m.group()!r}]")
        if not snippet:
            snippet = " ".join(text[max(0, m.start() - 60): m.end() + 60].split())

    m = re.search(EMAIL_CONTEXT_PATTERN, text, flags=re.IGNORECASE)
    if m:
        score += 3
        signals.append(f"email+context[{m.group()!r}]")
        if not snippet:
            snippet = " ".join(text[max(0, m.start() - 60): m.end() + 60].split())

    # Free-floating email pass. Any non-noise address counts as +2 — even
    # "john@gmail.com tagged in this post" gives the operator a usable channel.
    # Skipped when a contextual email match already fired (avoid double-count).
    if not any(s.startswith("email+context") for s in signals):
        for m in re.finditer(EMAIL_FREE_PATTERN, text, flags=re.IGNORECASE):
            addr = m.group()
            if EMAIL_NOISE_RE.search(addr):
                continue
            score += 2
            signals.append(f"email_free[{addr!r}]")
            if not snippet:
                snippet = " ".join(text[max(0, m.start() - 60): m.end() + 60].split())
            break  # +2 cap per profile

    return {
        "score": min(score, 10),
        "signals": signals,
        "snippet": snippet[:400],
    }


# LinkedIn section-label h1s seen across activity / messaging / feed pages.
# Used to filter out non-name h1s in extract_profile_name().
_H1_SECTION_LABELS = {
    "activity", "posts", "recent activity", "linkedin", "feed",
    "notifications", "messaging", "search", "jobs", "my network",
    "sign in", "join now",
}


def extract_profile_name(driver) -> str:
    """Pull the displayed full name from the currently-loaded profile page.

    Strategy order (works on `/in/SLUG/` main profile page; section labels on
    sub-pages like `/recent-activity/all/` are filtered):
      1. Topcard `<h1>` — canonical, sits next to the Connect / Message buttons.
      2. `<meta property="og:title">` — set by LinkedIn's SSR, very stable.
      3. Avatar link `aria-label="View Full Name's profile"` — sidebar fallback.
      4. `document.title` parsing with notification-count + suffix stripping.

    Returns "" when no strategy yields a plausible name; the caller substitutes
    the URL slug.
    """
    # 1. h1 — skip known section labels.
    try:
        for h1 in driver.find_elements(By.TAG_NAME, "h1"):
            txt = (h1.text or "").strip()
            if 2 <= len(txt) <= 100 and txt.lower() not in _H1_SECTION_LABELS:
                return txt
    except Exception:
        pass

    # 2. og:title meta — usually "Full Name | LinkedIn" or "Full Name - Title | LinkedIn"
    try:
        meta = driver.find_element(By.CSS_SELECTOR, 'meta[property="og:title"]')
        content = (meta.get_attribute("content") or "").strip()
        if content:
            for sep in (" | ", " - ", " – "):
                if sep in content:
                    content = content.split(sep, 1)[0].strip()
                    break
            if 2 <= len(content) <= 100 and content.lower() not in _H1_SECTION_LABELS:
                return content
    except Exception:
        pass

    # 3. Avatar / "View profile" anchor's aria-label.
    try:
        for sel in (
            "a[aria-label^='View ']",
            "a.profile-rail-card__actor-link",
        ):
            for a in driver.find_elements(By.CSS_SELECTOR, sel):
                label = (a.get_attribute("aria-label") or "").strip()
                m = re.match(
                    r"^View\s+(.+?)(?:'s profile|profile|\s*$)",
                    label,
                    flags=re.IGNORECASE,
                )
                if m:
                    cand = m.group(1).strip()
                    if 2 <= len(cand) <= 100:
                        return cand
    except Exception:
        pass

    # 4. Page title fallback.
    try:
        title = driver.title or ""
        if "|" in title:
            cand = title.split("|", 1)[0].strip()
        elif " on LinkedIn:" in title:
            cand = title.split(" on LinkedIn:", 1)[0].strip()
        else:
            cand = title.strip()
        cand = re.sub(r"^\(\d+\)\s*", "", cand)
        cand = re.sub(r"^\s*Posts?\s*[-—|]\s*", "", cand, flags=re.IGNORECASE)
        cand = re.sub(r"^\s*Activity\s*[-—|]\s*", "", cand, flags=re.IGNORECASE)
        if 2 <= len(cand) <= 100 and cand.lower() not in _H1_SECTION_LABELS:
            return cand
    except Exception:
        pass

    return ""


def evaluate_profile_referral(driver, profile_url: str) -> dict:
    """Two-step scan:
      1. Load `/in/SLUG/` main profile page — extract owner's displayed name
         from the topcard `<h1>` (where the Connect / Message buttons sit).
         The `/recent-activity/all/` sub-page returns "Activity" as the h1
         section label, NOT the person's name — that's why the name pass
         must happen on the main page first.
      2. Load `/in/SLUG/recent-activity/all/` — scroll + expand + score.

    Returns {score, signals, snippet, name}. On error returns the same shape
    with score=0 and a single "error" signal — caller can still upsert so the
    URL is not re-queued indefinitely.
    """
    name = ""
    try:
        # Step 1: main profile page → owner's name from topcard.
        driver.get(profile_url)
        human_sleep(2, 4)
        name = extract_profile_name(driver)
        if not name:
            log.warning(f"Could not extract name from topcard for {profile_url}")

        # Step 2: activity feed → signals.
        driver.get(f"{profile_url}/recent-activity/all/")
        human_sleep()

        try:
            for _ in range(3):
                human_scroll(driver, steps=2)
                human_sleep(1, 2)

                if random.randint(0, 1):
                    click_like_button_contains(driver)

                try:
                    show_more_button = WebDriverWait(driver, 3).until(
                        EC.element_to_be_clickable(
                            (By.XPATH, "//button[span[text()='Show more results']]")
                        )
                    )
                    driver.execute_script("arguments[0].click();", show_more_button)
                    log.info("Clicked 'Show more results'...")
                    human_sleep(3, 5)
                except Exception:
                    pass
        except Exception as scroll_e:
            log.warning(f"Error during scrolling: {scroll_e}")

        human_scroll(driver, steps=3)

        try:
            page_text = driver.find_element(By.TAG_NAME, "main").text
        except Exception:
            page_text = driver.find_element(By.TAG_NAME, "body").text

        result = evaluate_referral_signals(page_text)
        result["name"] = name
        return result

    except Exception as e:
        log.error(f"Error evaluating profile {profile_url}: {e}")
        save_screenshot_on_error(driver, "referral_eval_error")
        return {"score": 0, "signals": ["error"], "snippet": "", "name": name}


# ========================
# CONSUMER MESSAGE HANDLER
# ========================

def process_profile_message(body, **kwargs):
    """
    Process profile message.
    Returns True to ACK, False to NACK.
    """
    global driver
    
    profile_url = None

    try:
        log.info("===== START PROFILE PROCESSING =====")

        # Get current state from database
        state = get_consumer_state()
        processed_today = state.get("processed_today", 0)
        current_profile_id = state.get("current_profile", None)
        daily_limit = state.get("daily_limit") or _resolve_daily_limit()

        # ==========================================
        # Step 1: Decode message
        # ==========================================
        try:
            if isinstance(body, bytes):
                message = body.decode("utf-8")
            else:
                message = str(body)

            try:
                data = json.loads(message)
                profile_url = data.get("profile_url", message)
                company_id = data.get("company", None)
            except:
                profile_url = message
                company_id = None
        except Exception as e:
            log.error(f"Failed to decode message: {e}")
            return True

        profile_url = profile_url.strip().replace('"', '').replace("'", '')
        log.info(f"Processing: {profile_url} ({processed_today + 1}/{daily_limit})")

        # ==========================================
        # Step 2: Check daily limit
        # ==========================================
        if processed_today >= daily_limit:
            log.warning(f"Daily limit ({daily_limit}) reached — stopping consumer for today to stay under LinkedIn safe band")
            # Try reset only if a calendar day has passed; otherwise stay halted.
            did_reset = reset_daily_state()
            if driver:
                safe_quit_driver(driver)
                driver = None
            if not did_reset:
                # Sleep so RabbitMQ requeue doesn't busy-loop us. Wakes naturally
                # next day; cron/systemd will respawn if process exits cleanly.
                log.warning("Sleeping 1h before next check (limit still in force)")
                time.sleep(3600)
            return False  # NACK → requeue

        # ==========================================
        # Step 3: Get admin profile
        # ==========================================
        profile = None
        
        # First, check if we have a current profile from state
        if current_profile_id:
            try:
                profile = jc_admin_profiles.find_one({"_id": ObjectId(current_profile_id)})
            except:
                profile = None
        
        # If not, get a new one
        if not profile:
            profile = get_available_admin_profile(jc_admin_profiles, 'profile')

        # Wait if necessary
        attempts = 0
        while not profile and attempts < 500:  # ~8 hours
            attempts += 1
            if attempts == 1:
                log.info("No accounts available. Waiting...")
            elif attempts % 60 == 0:
                hours = attempts / 60
                log.info(f"Still waiting... ({hours:.1f}h elapsed)")
            
            time.sleep(60)
            profile = get_available_admin_profile(jc_admin_profiles, 'profile')

        if not profile:
            log.error("No accounts after 8 hours")
            return False

        session_id = profile.get('profile', '')
        profile_id = str(profile.get('_id', ''))
        
        # Save profile to state
        update_consumer_state({"current_profile": profile_id})
        log.info(f"✅ Got account: {session_id}")

        # ==========================================
        # Step 4: Initialize browser
        # ==========================================
        if not driver:
            log.info("Initializing browser...")
            driver, options = create_driver(session_id=session_id, headless=True)
            use_cookies_or_login(driver, session_id, options)
            mark_profile_as_used(session_id)
            log.info("✅ Browser ready")

        # ==========================================
        # Step 5: Process profile
        # ==========================================
        random_browsing_action(driver)
        slug = profile_url.strip("/").split("/")[-1]
        referral = evaluate_profile_referral(driver, profile_url)
        name = referral.get("name") or slug
        score = referral.get("score", 0)

        # ==========================================
        # Step 6: Save to database
        # ==========================================
        # `resume_found` kept as a bool (= score > 0) for backward compatibility
        # with referral_messenger.py, reporting.py, db_monitor.py and the
        # Profile.js mongoose schema. New consumers should read
        # `referral_score` (0-10) + `referral_signals` for prioritisation.
        data = {
            "name": name,
            "slug": slug,
            "link": profile_url,
            "resume_found": score > 0,
            "referral_score": score,
            "referral_signals": referral.get("signals", []),
            "referral_snippet": referral.get("snippet", ""),
            "company": ObjectId(company_id) if company_id else None,
            "updatedAt": datetime.now(pytz.timezone('Asia/Kolkata')),
        }
        upsert(jc_profiles, {"link": profile_url}, data)
        log.info(
            f"✅ Upserted {name} (slug={slug}): score={score} signals={referral.get('signals', [])}"
        )

        # ==========================================
        # Step 7: Increment counter (in database!)
        # ==========================================
        increment_processed_count()  # ✅ Database increment
        # Longer between-profile sleep to look human and respect LinkedIn rate limits.
        human_sleep(45, 90)

        log_activity(name, 'SUCCESS')
        # send_alert_email(name, error_occurred=False)

        log.info(f"===== COMPLETED SUCCESSFULLY =====")
        return True  # ACK

    except Exception as e:
        error_msg = str(e)
        log.error(f"❌ ERROR: {error_msg}")

        # If the Chrome session is dead (e.g. machine slept, window crashed,
        # devtools dropped) the global `driver` is now an unusable handle. Quit
        # and null it so the next message rebuilds a fresh browser at Step 4 —
        # otherwise `if not driver:` stays False, every subsequent profile hits
        # the same dead session, and we crash-loop + email-spam the admin.
        SESSION_DEAD_MARKERS = (
            "invalid session id",
            "no such window",
            "session deleted",
            "web view not found",
            "not connected to devtools",
            "disconnected",
            "chrome not reachable",
        )
        if any(m in error_msg.lower() for m in SESSION_DEAD_MARKERS):
            log.warning("Session-dead error detected; recycling driver before next message")
            if driver:
                safe_quit_driver(driver)
            driver = None

        log_activity(profile_url or "unknown", 'FAILED', error_msg)
        send_alert_email(profile_url or "unknown", error_occurred=True, error_msg=error_msg)

        log.error(f"===== FAILED =====")
        return False  # NACK
    finally:
        try:
            sid = (locals().get('session_id') or '').strip()
            if sid:
                release_profile(sid)
        except Exception as _e:
            log.warning(f"release on finish failed: {_e}")


# ========================
# Main Entry Point
# ========================

if __name__ == "__main__":
    log.info("=" * 80)
    log.info("Starting LinkedIn People Profile Scanner - With Database State + Safe Cleanup")
    log.info("=" * 80)
    
    # Initialize state in database
    init_consumer_state()
    # Sync daily_limit on every boot when env override is set — otherwise an
    # old consumer_state row left over from a prior deploy keeps its stale
    # cap (e.g. 51) until the next calendar-day reset.
    env_limit = os.environ.get(DAILY_LIMIT_ENV, "").strip()
    if env_limit:
        try:
            n = int(env_limit)
            if n > 0:
                update_consumer_state({"daily_limit": n})
                log.info(f"Synced daily_limit={n} from {DAILY_LIMIT_ENV}")
        except ValueError:
            log.warning(f"{DAILY_LIMIT_ENV}={env_limit!r} not int; ignoring")
    state = get_consumer_state()
    log.info(f"State: Processed={state.get('processed_today')}, Limit={state.get('daily_limit')}, Profile={state.get('current_profile')}")
    log.info("=" * 80)

    try:
        consumer = Consumer(
            queue_name="profiles_queue",
            callable=process_profile_message,
            prefetch=1,
            durable=True,
            heartbeat=90,
            local_args={}
        )

        consumer.run()

    except KeyboardInterrupt:
        log.info("Consumer interrupted by user")
        if driver:
            safe_quit_driver(driver)  # ✅ Safe cleanup!
    except Exception as e:
        log.error(f"Fatal error: {e}")
        if driver:
            safe_quit_driver(driver)  # ✅ Safe cleanup!
        raise
    finally:
        if driver:
            safe_quit_driver(driver)