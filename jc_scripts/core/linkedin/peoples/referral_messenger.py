"""
LinkedIn Referral Messenger
===========================

Iterates profiles in `jobsconfirmed.profiles` where `resume_found: True` and
hasn't been messaged yet. Opens each profile, clicks Message, types a
referral request, attaches the resume PDF, and sends.

Tracking fields written to the profile doc:
    referral_messaged:        bool
    referral_messaged_at:     datetime (UTC)
    referral_message_error:   str   (only on failure)

Run:
    python -m jc_scripts.core.linkedin.peoples.referral_messenger \
        --resume "/Users/amishsingh/Downloads/Resume (1).pdf" \
        --profile 19 \
        --limit 50
"""

import argparse
import json
import os
import random
import re
import time
import traceback
from datetime import datetime, timedelta
from typing import Optional

import pytz

# Patch uc.Chrome.get once at import-time. uc's wrapped get re-probes
# `navigator.webdriver` after every navigation, which raises
# NoSuchWindowException on Chrome 149 + macOS when LinkedIn redirects or
# spawns/closes a tab mid-nav. Cookie-cloaking is installed via CDP in
# uc.Chrome.__init__, so the post-nav probe is redundant and safe to drop.
import undetected_chromedriver as _uc
from selenium.webdriver.chrome.webdriver import WebDriver as _ChromeWebDriver
_uc.Chrome.get = _ChromeWebDriver.get

from jc_scripts.core.logger import log


from jc_scripts.core.db import get_jc_collection  # uses centralized auth + no-auth fallback

jc_profiles = get_jc_collection("jobsconfirmed", "profiles")
jc_admin_profiles = get_jc_collection("jobsconfirmed", "admin_profiles")
jc_consumer_logs = get_jc_collection("jobsconfirmed", "consumer_logs")
jc_companies = get_jc_collection("jobsconfirmed", "companies")

# Companies whose employees we never message (e.g. our own employer).
# Match is case-insensitive against the extracted company name.
BLACKLIST_COMPANIES = {"provakil"}


def upsert(coll, query, data):
    data["updatedAt"] = datetime.now(pytz.timezone("Asia/Kolkata"))
    res = coll.update_one(query, {"$set": data}, upsert=True)
    return res.upserted_id or res.modified_count

CONSUMER_NAME = "referral_messenger"

DEFAULT_MESSAGE = (
    "Hi {first_name}, I came across your profile and noticed you mentioned being "
    "open to referrals. I'm actively exploring new opportunities and would really "
    "appreciate if you could refer me at your company. I've attached my resume for "
    "your reference — would love any guidance you can share. Thank you!"
)


# ============================================================
# Debug Recorder
# ============================================================

class DebugRecorder:
    """Dumps state at named checkpoints for later analysis.

    Per-step artifacts under `debug/<run_id>/NN_<step>/`:
      - url.txt          : current URL + window title
      - page.html        : full page source
      - screenshot.png   : viewport screenshot
      - console.log      : browser console messages (driver.get_log('browser'))
      - perf.log         : performance / network events (driver.get_log('performance'))
      - dom_match.txt    : quick summary of key selectors found
    """

    def __init__(self, enabled: bool, run_id: Optional[str] = None,
                 root: str = "debug"):
        self.enabled = enabled
        self.root_dir = None
        self.counter = 0
        if not enabled:
            return
        rid = run_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        self.root_dir = os.path.join(root, f"run_{rid}")
        os.makedirs(self.root_dir, exist_ok=True)
        log.info(f"[DEBUG] Recording artifacts under {self.root_dir}")

    @staticmethod
    def build_options_for_logging(options):
        """Mutate uc.ChromeOptions so perf + browser logs are captured."""
        try:
            options.set_capability("goog:loggingPrefs",
                                   {"performance": "ALL", "browser": "ALL"})
        except Exception:
            try:
                options.add_experimental_option(
                    "perfLoggingPrefs",
                    {"enableNetwork": True, "enablePage": True},
                )
            except Exception:
                pass
        return options

    def snap(self, driver, step: str):
        if not self.enabled or not driver or not self.root_dir:
            return
        self.counter += 1
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", step)[:60]
        sub = os.path.join(self.root_dir, f"{self.counter:02d}_{safe}")
        os.makedirs(sub, exist_ok=True)
        try:
            url = driver.current_url
            title = driver.title
            with open(os.path.join(sub, "url.txt"), "w") as f:
                f.write(f"{datetime.now().isoformat()}\nURL: {url}\nTITLE: {title}\n")
        except Exception as e:
            log.warning(f"debug url snap failed: {e}")
        try:
            driver.save_screenshot(os.path.join(sub, "screenshot.png"))
        except Exception as e:
            log.warning(f"debug screenshot failed: {e}")
        try:
            with open(os.path.join(sub, "page.html"), "w", encoding="utf-8") as f:
                f.write(driver.page_source)
        except Exception as e:
            log.warning(f"debug page.html failed: {e}")
        for log_type, fname in (("browser", "console.log"), ("performance", "perf.log")):
            try:
                entries = driver.get_log(log_type)
                with open(os.path.join(sub, fname), "w", encoding="utf-8") as f:
                    for e in entries:
                        f.write(json.dumps(e) + "\n")
            except Exception:
                pass
        try:
            quick = []
            selectors = [
                ("message_anchor", "//main//a[contains(@href,'/messaging/compose')]"),
                ("message_button_aria", "//main//button[starts-with(@aria-label,'Message ')]"),
                ("connect_anchor", "//main//a[contains(@aria-label,'to connect')]"),
                ("compose_box", "//div[contains(@class,'msg-form__contenteditable')]"),
                ("send_button", "//button[contains(@class,'msg-form__send-button')]"),
                ("file_input_pdf", "//input[@type='file' and contains(@accept,'.pdf')]"),
                ("file_input_image", "//input[@type='file' and not(contains(@accept,'.pdf'))]"),
                ("thread_messages", "//li[contains(@class,'msg-s-message-list__event')]"),
            ]
            for name, xp in selectors:
                try:
                    n = len(driver.find_elements(By.XPATH, xp))
                except Exception:
                    n = -1
                quick.append(f"{name}\t{n}\t{xp}")
            with open(os.path.join(sub, "dom_match.txt"), "w") as f:
                f.write("\n".join(quick))
        except Exception as e:
            log.warning(f"debug dom_match failed: {e}")


def _lazy_selenium():
    """Import selenium-dependent symbols on demand (skipped during --dry-run)."""
    global By, EC, WebDriverWait, TimeoutException, ActionChains
    global create_driver, save_screenshot_on_error, use_cookies_or_login
    global human_scroll, human_sleep, random_browsing_action
    from selenium.common.exceptions import TimeoutException as _Timeout
    from selenium.webdriver.common.by import By as _By
    from selenium.webdriver.common.action_chains import ActionChains as _AC
    from selenium.webdriver.support import expected_conditions as _EC
    from selenium.webdriver.support.ui import WebDriverWait as _Wait
    ActionChains = _AC
    from jc_scripts.core.linkedin.helpers.browser_helpers import (
        save_screenshot_on_error as _screenshot,
        use_cookies_or_login as _login,
    )
    from jc_scripts.core.linkedin.helpers.humanize_helpers import (
        human_scroll as _scroll,
        human_sleep as _sleep,
        random_browsing_action as _rand,
    )
    By = _By
    EC = _EC
    WebDriverWait = _Wait
    TimeoutException = _Timeout
    create_driver = _create_driver_xplatform
    save_screenshot_on_error = _screenshot
    use_cookies_or_login = _login
    human_scroll = _scroll
    human_sleep = _sleep
    random_browsing_action = _rand


def _detect_chromium_binary():
    """Delegate to centralized platform_paths.detect_chromium_binary."""
    from jc_scripts.core.platform_paths import detect_chromium_binary
    return detect_chromium_binary()


def _build_options(headless: bool, debug: bool = False):
    import undetected_chromedriver as uc
    options = uc.ChromeOptions()
    options.add_argument("--no-sandbox")
    # --disable-gpu + --headless=new crashes Chrome 148 on macOS — skip in headless.
    if not headless:
        options.add_argument("--disable-gpu")
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--remote-debugging-port=0")
    options.add_argument("--start-maximized")
    if debug:
        DebugRecorder.build_options_for_logging(options)
    binary = _detect_chromium_binary()
    if binary:
        options.binary_location = binary
        log.info(f"Using browser binary: {binary}")
    return options, binary


def _detect_browser_major_version(binary_path: str):
    """Delegate to centralized platform_paths helper."""
    from jc_scripts.core.platform_paths import detect_chrome_major_version
    return detect_chrome_major_version(binary_path)


def _create_driver_xplatform(session_id: int = 1, headless: bool = False,
                             debug: bool = False):
    """Cross-platform driver factory. Replaces the Windows-only helper."""
    import undetected_chromedriver as uc
    options, binary = _build_options(headless, debug=debug)
    major = _detect_browser_major_version(binary) if binary else None
    if major:
        log.info(f"Detected browser major version: {major}")
    kwargs = {"options": options}
    if binary:
        kwargs["browser_executable_path"] = binary
    if major:
        kwargs["version_main"] = major
    try:
        driver = uc.Chrome(**kwargs)
        log.info("Launched undetected Chrome")
    except Exception as e:
        log.warning(f"uc.Chrome failed ({e}); retrying with fresh options")
        options, binary = _build_options(headless, debug=debug)
        kwargs = {"options": options}
        if binary:
            kwargs["browser_executable_path"] = binary
        if major:
            kwargs["version_main"] = major
        driver = uc.Chrome(**kwargs)
    # Chrome 148/149 + uc race: window can die between launch return and first
    # driver.get(). Settle, then probe with a no-op script. If the probe fails
    # session-dead, raise so the outer retry rebuilds the driver instead of
    # handing a corpse to use_cookies_or_login.
    time.sleep(5)
    try:
        driver.execute_script("return 1")
        log.info("Driver liveness probe passed")
    except Exception as probe_err:
        log.warning(f"Driver dead post-launch (probe failed: {probe_err})")
        try:
            driver.quit()
        except Exception:
            pass
        raise
    # Skip set_window_size on freshly-launched Chrome 148 — kills the window.
    # Resize later after first navigation if needed.
    return driver, options


def log_activity(profile_url: str, status: str, error_msg: Optional[str] = None):
    try:
        jc_consumer_logs.insert_one({
            "timestamp": datetime.utcnow(),
            "consumer": CONSUMER_NAME,
            "profile_url": profile_url,
            "status": status,
            "error": error_msg,
            "createdAt": datetime.utcnow(),
        })
    except Exception as e:
        log.error(f"Failed to log activity: {e}")


def first_name_from_url(profile_url: str) -> str:
    slug = profile_url.rstrip("/").split("/")[-1]
    raw = slug.split("-")[0] if slug else "there"
    return raw.capitalize() if raw else "there"


def _target_name_candidates(profile_url: str):
    """Derive possible display-name forms from the LinkedIn vanity URL.

    `linkedin.com/in/reeva-singh-1234` → ["Reeva Singh", "Reeva", "reeva singh"].
    Used to identify the target person's action group (Invite/Follow) so we
    can scope DOM lookups to the right top-card section.
    """
    slug = profile_url.rstrip("/").split("/")[-1]
    parts = [p for p in slug.split("-") if p and not p.isdigit() and not re.fullmatch(r"[0-9a-f]{6,}", p)]
    parts = parts[:3]
    if not parts:
        return []
    title = " ".join(p.capitalize() for p in parts)
    lower = " ".join(parts)
    cands = [title, lower]
    if len(parts) >= 2:
        cands.append(parts[0].capitalize())
    return list(dict.fromkeys(cands))


def _get_profile_top_card(driver, profile_url: str):
    """Return the ancestor section containing the target profile's actions.

    Anchors via `aria-label` matching the target's expected display name
    (derived from URL slug): tries `Invite <Name> to connect` first, then
    `Follow <Name>`. Walks up to nearest section/div ancestor — the top
    card. Falls back to old <h1> lookup, then first <h2> in <main>.
    """
    names = _target_name_candidates(profile_url)
    selectors = []
    for n in names:
        selectors.append(f"//main//*[@aria-label=\"Invite {n} to connect\"]")
        selectors.append(f"//main//*[contains(@aria-label, \"Invite {n} \") and contains(@aria-label, 'to connect')]")
        selectors.append(f"//main//*[@aria-label=\"Follow {n}\"]")

    end = time.time() + 10
    while time.time() < end:
        for xp in selectors:
            try:
                els = driver.find_elements(By.XPATH, xp)
            except Exception:
                els = []
            for el in els:
                if el.is_displayed():
                    try:
                        sec = el.find_element(By.XPATH, "./ancestor::section[1]")
                        return sec
                    except Exception:
                        try:
                            return el.find_element(By.XPATH, "./ancestor::*[self::div or self::section][3]")
                        except Exception:
                            continue
        try:
            h1 = driver.find_element(By.XPATH, "//main//h1")
            if h1.is_displayed():
                try:
                    return h1.find_element(By.XPATH, "./ancestor::section[1]")
                except Exception:
                    pass
        except Exception:
            pass
        try:
            h2 = driver.find_element(By.XPATH, "//main//h2")
            if h2.is_displayed():
                try:
                    return h2.find_element(By.XPATH, "./ancestor::section[1]")
                except Exception:
                    pass
        except Exception:
            pass
        time.sleep(0.5)
    log.warning(f"Top card not found for {profile_url} (tried names: {names})")
    return None


def find_message_button(driver, profile_url: str):
    """Locate the *target profile's* Message anchor/button (1st-degree only).

    Scoped to the top-card section to avoid sidebar suggestion misfires.
    Modern LinkedIn renders this as `<a href='.../messaging/compose/?profileUrn=...'>`
    with child `<span>Message</span>`. Class names are hashed; target by
    href + span text or aria-label.
    """
    top = _get_profile_top_card(driver, profile_url)
    if top is None:
        return None
    candidates = [
        ".//a[contains(@href,'/messaging/compose') and .//span[normalize-space()='Message']]",
        ".//a[contains(@href,'/messaging/compose')]",
        ".//button[starts-with(@aria-label,'Message ') and not(@disabled)]",
        ".//button[.//span[normalize-space()='Message'] and not(@disabled)]",
    ]
    for sel in candidates:
        try:
            els = top.find_elements(By.XPATH, sel)
            for el in els:
                if el.is_displayed():
                    return el
        except Exception:
            continue
    return None


def find_connect_button(driver, profile_url: str):
    """Locate the *target profile's* Connect/Invite link or button.

    Scoped to the top-card section to avoid sidebar misfires.
    """
    top = _get_profile_top_card(driver, profile_url)
    if top is None:
        return None
    candidates = [
        ".//a[contains(@aria-label,'to connect') and contains(@href,'custom-invite')]",
        ".//button[contains(@aria-label,'to connect') and not(@disabled)]",
        ".//button[.//span[normalize-space()='Connect']]",
    ]
    for sel in candidates:
        try:
            els = top.find_elements(By.XPATH, sel)
            for el in els:
                if el.is_displayed():
                    return el
        except Exception:
            continue
    return None


def find_pending_invitation(driver, profile_url: str):
    """Locate the 'Pending' withdraw-invitation anchor on the top card.

    When a connect invite has been sent but not yet accepted, LinkedIn renders
    an anchor with aria-label='Pending, click to withdraw invitation sent to ...'
    in place of the Connect button. Used to gate message-mode from sending to
    profiles whose connection hasn't been accepted yet.
    """
    top = _get_profile_top_card(driver, profile_url)
    if top is None:
        return None
    candidates = [
        ".//a[starts-with(@aria-label,'Pending, click to withdraw invitation')]",
        ".//button[starts-with(@aria-label,'Pending, click to withdraw invitation')]",
        ".//a[.//span[normalize-space()='Pending']]",
        ".//button[.//span[normalize-space()='Pending']]",
    ]
    for sel in candidates:
        try:
            els = top.find_elements(By.XPATH, sel)
            for el in els:
                if el.is_displayed():
                    return el
        except Exception:
            continue
    return None


def find_follow_button(driver, profile_url: str):
    """Locate the target profile's Follow button (skip 'Following')."""
    top = _get_profile_top_card(driver, profile_url)
    if top is None:
        return None
    candidates = [
        ".//button[starts-with(@aria-label,'Follow ') and not(@disabled)]",
        ".//button[.//span[normalize-space()='Follow']]",
    ]
    for sel in candidates:
        try:
            els = top.find_elements(By.XPATH, sel)
            for el in els:
                if not el.is_displayed():
                    continue
                aria = (el.get_attribute("aria-label") or "").lower()
                if "following" in aria or "unfollow" in aria:
                    continue
                return el
        except Exception:
            continue
    return None


def send_follow(driver, profile_url: str, recorder: "DebugRecorder" = None) -> dict:
    """Click the Follow button. No modal — single click."""
    rec = recorder if recorder else DebugRecorder(enabled=False)
    out = {"sent": False, "error": None}
    try:
        follow_el = find_follow_button(driver, profile_url)
        if not follow_el:
            out["error"] = "No Follow button"
            return out
        aria = follow_el.get_attribute("aria-label") or ""
        log.info(f"Follow element: aria-label='{aria}'")
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", follow_el)
        human_sleep(0.6, 1.4)
        try:
            follow_el.click()
        except Exception:
            try:
                ActionChains(driver).move_to_element(follow_el).pause(0.15).click().perform()
            except Exception:
                driver.execute_script("arguments[0].click();", follow_el)
        human_sleep(2, 4)
        rec.snap(driver, "follow_after_click")
        out["sent"] = True
        return out
    except Exception as e:
        out["error"] = f"follow_flow: {type(e).__name__}: {e}"
        rec.snap(driver, f"follow_error_{type(e).__name__}")
        save_screenshot_on_error(driver, "referral_follow_error")
        return out


def _wait_for_modal(driver, timeout: float = 6.0):
    """Return the first visible connect dialog within `timeout`, else None."""
    xpaths = [
        "//*[@role='dialog']",
        "//div[contains(@class,'artdeco-modal')]",
        "//div[contains(@class,'send-invite')]",
        "//section[contains(@class,'artdeco-modal')]",
    ]
    end = time.time() + timeout
    while time.time() < end:
        for xp in xpaths:
            try:
                els = driver.find_elements(By.XPATH, xp)
            except Exception:
                els = []
            for el in els:
                try:
                    if el.is_displayed():
                        return el
                except Exception:
                    continue
        time.sleep(0.3)
    return None


def _trigger_connect_modal(driver, connect_el, profile_url: str,
                           rec: "DebugRecorder"):
    """Try a cascade of click strategies until the connect modal appears.

    Order: native click → ActionChains → JS-click → dispatched MouseEvent →
    keyboard Enter → href navigation. Returns the modal element or None.
    """
    # Empirically (May 2026): only direct href navigation reliably triggers
    # the connect modal. Other click strategies kept as fallbacks.
    strategies = []

    def s_href_navigate():
        href = connect_el.get_attribute("href") or ""
        if href:
            log.info(f"Navigating to connect href: {href}")
            driver.get(href)
            human_sleep(3, 5)
    strategies.append(("href_navigate", s_href_navigate))

    def s_native():
        connect_el.click()
    strategies.append(("native_click", s_native))

    def s_actionchains():
        ActionChains(driver).move_to_element(connect_el).pause(0.15).click().perform()
    strategies.append(("action_chains_click", s_actionchains))

    def s_js_click():
        driver.execute_script("arguments[0].click();", connect_el)
    strategies.append(("js_click", s_js_click))

    def s_mouseevent():
        driver.execute_script(
            "const el = arguments[0];"
            "['pointerdown','mousedown','pointerup','mouseup','click'].forEach(t=>{"
            "  el.dispatchEvent(new MouseEvent(t, {bubbles:true, cancelable:true, view:window, button:0}));"
            "});",
            connect_el,
        )
    strategies.append(("dispatch_mouseevent", s_mouseevent))


    for name, fn in strategies:
        log.info(f"Connect click strategy: {name}")
        try:
            fn()
        except Exception as e:
            log.warning(f"  strategy {name} threw: {e}")
            rec.snap(driver, f"connect_strategy_{name}_threw")
            continue
        human_sleep(2, 4)
        modal = _wait_for_modal(driver, timeout=6)
        rec.snap(driver, f"connect_after_{name}")
        if modal:
            log.info(f"  modal appeared via {name}")
            return modal
        # If navigation happened, re-locate connect_el for next strategies
        if name == "href_navigate":
            return None
        try:
            connect_el = find_connect_button(driver, profile_url)
            if not connect_el:
                log.info("  connect_el gone after strategy; stopping cascade")
                return None
        except Exception:
            return None
    return None


def send_connect(driver, profile_url: str, recorder: "DebugRecorder" = None) -> dict:
    """Click Connect → Send invitation (NO note).

    Reeva live HTML (May 2026) confirms the modal renders
    `<button aria-label="Send without a note">`. If a modal does not open
    after the Connect click, the most common causes are:
      (1) we clicked a Follow / Invite-someone-else element (scoping miss)
      (2) the Connect link is actually `<a href='/preload/custom-invite/'>`
          which navigates rather than opening overlay — must click anchor
          natively (no JS-click) so React intercepts.
    """
    rec = recorder if recorder else DebugRecorder(enabled=False)
    out = {"sent": False, "error": None}
    try:
        connect_el = find_connect_button(driver, profile_url)
        if not connect_el:
            out["error"] = "No Connect button (already pending/blocked/not invitable)"
            return out

        tag = (connect_el.tag_name or "").lower()
        aria = connect_el.get_attribute("aria-label") or ""
        href = (connect_el.get_attribute("href") or "")
        log.info(f"Connect element: <{tag} aria-label='{aria}' href='{href[:80]}'>")

        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", connect_el)
        human_sleep(0.6, 1.4)

        modal = _trigger_connect_modal(driver, connect_el, profile_url, rec)
        if not modal:
            rec.snap(driver, "connect_no_modal")
            out["error"] = "Connect modal did not appear after multiple click strategies"
            return out

        send_xpaths = [
            ".//button[@aria-label='Send without a note']",
            ".//button[.//span[normalize-space()='Send without a note']]",
            ".//button[@aria-label='Send now']",
            ".//button[@aria-label='Send invitation']",
            ".//button[.//span[normalize-space()='Send']]",
            ".//button[normalize-space()='Send']",
        ]
        send_btn = None
        for xp in send_xpaths:
            try:
                candidates = modal.find_elements(By.XPATH, xp)
                for c in candidates:
                    if c.is_displayed() and c.is_enabled():
                        send_btn = c
                        log.info(f"Connect send button matched: {xp}")
                        break
                if send_btn:
                    break
            except Exception:
                continue
        if not send_btn:
            rec.snap(driver, "connect_no_send_btn")
            out["error"] = "Connect modal: no Send button found"
            return out

        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", send_btn)
        human_sleep(0.4, 0.9)
        try:
            ActionChains(driver).move_to_element(send_btn).pause(0.1).click().perform()
        except Exception:
            try:
                send_btn.click()
            except Exception:
                driver.execute_script("arguments[0].click();", send_btn)
        out["sent"] = True
        human_sleep(2, 4)
        rec.snap(driver, "connect_after_send")
        return out
    except Exception as e:
        out["error"] = f"connect_flow: {type(e).__name__}: {e}"
        rec.snap(driver, f"connect_error_{type(e).__name__}")
        save_screenshot_on_error(driver, "referral_connect_error")
        return out


def wait_for_compose(driver, timeout=30):
    """Wait for message compose box to be ready.

    Handles three layouts:
      1. Msg overlay popup (msg-form__contenteditable on profile page)
      2. New `/messaging/compose/...` route (same overlay form rendered fullscreen)
      3. Existing thread `/messaging/thread/<id>/` (older DOM shape; LinkedIn
         redirects to the thread when a conversation already exists. Different
         hashed classes but role/aria attrs remain stable.)
    """
    selectors = [
        # Overlay/compose form (msg-form prefix)
        (By.CSS_SELECTOR, "div.msg-form__contenteditable[contenteditable='true']"),
        (By.CSS_SELECTOR, "div.msg-form__contenteditable"),
        # Thread-page editor (no msg-form prefix; matches by role + aria)
        (By.CSS_SELECTOR, "div[role='textbox'][contenteditable='true']"),
        (By.CSS_SELECTOR, "[role='textbox'][aria-label*='Write a message']"),
        (By.CSS_SELECTOR, "[role='textbox'][aria-label*='message' i]"),
        (By.CSS_SELECTOR, "[contenteditable='true'][aria-label*='message' i]"),
        # Last resort: any contenteditable inside an aria-labelled compose pane
        (By.XPATH, "//*[@aria-label='Write a message…']//*[@contenteditable='true']"),
    ]
    end = time.time() + timeout
    while time.time() < end:
        for by, sel in selectors:
            try:
                els = driver.find_elements(by, sel)
            except Exception:
                els = []
            for el in els:
                try:
                    if el.is_displayed():
                        return el
                except Exception:
                    continue
        time.sleep(0.5)
    raise TimeoutException("Compose box not found within timeout")


def already_messaged_in_thread(driver) -> bool:
    """If the open thread already contains messages, skip to avoid spam."""
    try:
        items = driver.find_elements(
            By.CSS_SELECTOR, "li.msg-s-message-list__event, .msg-s-event-listitem"
        )
        return len(items) > 0
    except Exception:
        return False


def attach_resume(driver, resume_path: str) -> bool:
    """Attach the resume PDF via the multi-type file input in the message form.

    Compose has two `<input type=file>` siblings: one for images only
    (`accept="image/*"`), one for documents incl. PDF
    (`accept="image/*,.ai,.psd,.pdf,.doc,.docx,..."`). We MUST pick the
    PDF-capable one, else upload silently drops or rejects.
    """
    try:
        file_inputs = driver.find_elements(
            By.CSS_SELECTOR, "input.msg-form__attachment-upload-input[type='file']"
        )
        if not file_inputs:
            file_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")

        target = None
        for fi in file_inputs:
            accept = (fi.get_attribute("accept") or "").lower()
            if ".pdf" in accept or ".doc" in accept:
                target = fi
                break
        if not target and file_inputs:
            target = file_inputs[-1]

        if not target:
            log.warning("No file input found in message form")
            return False

        driver.execute_script(
            "arguments[0].classList.remove('hidden');"
            "arguments[0].style.display='block';"
            "arguments[0].style.visibility='visible';"
            "arguments[0].style.height='1px';"
            "arguments[0].style.width='1px';"
            "arguments[0].removeAttribute('hidden');",
            target,
        )
        target.send_keys(resume_path)
        log.info(f"Attached resume: {resume_path}")
        human_sleep(4, 7)
        return True
    except Exception as e:
        log.error(f"Failed to attach resume: {e}")
        return False


def type_message(driver, compose_el, message_text: str):
    compose_el.click()
    human_sleep(0.5, 1.2)
    for chunk in message_text.split(" "):
        compose_el.send_keys(chunk + " ")
        time.sleep(random.uniform(0.03, 0.12))


def click_send(driver) -> bool:
    selectors = [
        (By.CSS_SELECTOR, "button.msg-form__send-button:not([disabled])"),
        (By.XPATH, "//button[contains(@class,'msg-form__send-btn') and not(@disabled)]"),
        (By.XPATH, "//button[normalize-space()='Send' and not(@disabled)]"),
    ]
    for by, sel in selectors:
        try:
            btn = WebDriverWait(driver, 8).until(EC.element_to_be_clickable((by, sel)))
            driver.execute_script("arguments[0].click();", btn)
            log.info("Send clicked")
            return True
        except TimeoutException:
            continue
    log.warning("Send button not found/enabled")
    return False


def close_compose_if_open(driver):
    try:
        close_btns = driver.find_elements(
            By.XPATH,
            "//button[contains(@aria-label,'Close your conversation') or contains(@aria-label,'Close')]",
        )
        for b in close_btns[:2]:
            try:
                driver.execute_script("arguments[0].click();", b)
                human_sleep(0.5, 1.5)
            except Exception:
                continue
    except Exception:
        pass


def _find_topcard_section(driver):
    """Locate the profile Topcard SDUI section.

    Modern LinkedIn uses componentkey suffix 'Topcard' on the section element:
        <section componentkey="com.linkedin.sdui.profile.card.ref<urn>Topcard">

    The legacy Experience-section path is gone — Experience is now a lazily
    loaded sibling card whose marker is unstable. Topcard, by contrast, ships
    on first paint and exposes the current company name reliably.
    """
    try:
        els = driver.find_elements(
            By.XPATH,
            "//section[contains(@componentkey,'sdui.profile.card.ref') "
            "and contains(@componentkey,'Topcard')]",
        )
        return els[0] if els else None
    except Exception:
        return None


def _extract_current_company(driver):
    """Return {'name':str,'url':str|None,'is_current':bool} for the profile's
    current employer, or None.

    Reads the Topcard's structured `<p>` children. The Topcard layout is:
      [headline]       e.g. "SDE @Provakil"
      [company · school]  e.g. "Provakil · The LNM Institute"
      [location]
      [contact-info link]
      [company name]   standalone <p> matching the left segment of (2)
      [school name]
    We take (2) and split on '·' to get the current company string. URL is
    intentionally None — Topcard does not expose a /company/ href.
    """
    try:
        section = _find_topcard_section(driver)
        if section is None:
            return None
        ps = section.find_elements(By.XPATH, ".//p")
        texts = [(p.text or "").strip() for p in ps if (p.text or "").strip()]
        # Drop pure connection-degree markers like "· 1st" / "· 2nd" / "·".
        texts = [t for t in texts if t not in {"·"} and not t.lstrip("·").strip().lower() in {"1st", "2nd", "3rd"}]
        # Find the first p containing ' · ' that isn't just the degree marker.
        company_subline = None
        for t in texts:
            if " · " in t and not t.startswith("·"):
                company_subline = t
                break
        if not company_subline:
            return None
        comp_name = company_subline.split(" · ", 1)[0].strip()
        if not comp_name:
            return None
        return {"name": comp_name, "url": None, "is_current": True}
    except Exception as e:
        log.warning(f"_extract_current_company failed: {e}")
        return None


def _topcard_region_text(driver):
    """Return concatenated lowercase text of all first-paint profile cards
    under <main>, excluding the Activity card (which can be a long list of
    posts that legitimately mention companies the profile never worked at).

    Used for blacklist substring matching so we catch:
      - current employees (text appears in Topcard headline/subheadline)
      - past-employee badges (Highlights card: 'You both worked at X')
      - About-section mentions of an employer

    Robust to DOM churn because it operates on rendered text rather than
    structural selectors, and bounded in size because Activity is excluded.
    """
    parts = []
    try:
        sections = driver.find_elements(
            By.XPATH,
            "//main//section[not(contains(@componentkey,'Activity'))]",
        )
        for s in sections:
            try:
                t = (s.text or "")
                if t:
                    parts.append(t.lower())
            except Exception:
                continue
    except Exception as e:
        log.warning(f"_topcard_region_text failed: {e}")
    return " | ".join(parts)


def _blacklist_hit_in_text(text: str) -> Optional[str]:
    """Return the matched blacklist name if `text` contains it as a whole-word
    substring (case-insensitive), else None.
    """
    if not text:
        return None
    for name in BLACKLIST_COMPANIES:
        n = name.lower()
        if re.search(rf"\b{re.escape(n)}\b", text):
            return name
    return None


def _upsert_company(name, url):
    """Upsert into `companies` and return its _id."""
    if not url or not name:
        return None
    link = url if url.endswith("/") else url + "/"
    try:
        doc = jc_companies.find_one_and_update(
            {"company_link": link},
            {"$set": {"company_link": link, "company_name": name,
                      "updatedAt": datetime.utcnow()}},
            upsert=True,
            return_document=True,
        )
        return doc.get("_id") if doc else None
    except Exception as e:
        log.warning(f"_upsert_company failed: {e}")
        return None


def _is_blacklisted_company(name):
    return bool(name) and name.strip().lower() in BLACKLIST_COMPANIES


def message_profile(driver, profile_url: str, resume_path: str, message_template: str,
                    enable_connect_fallback: bool, recorder: "DebugRecorder" = None,
                    mode: str = "cascade") -> dict:
    """Open profile and act based on mode:
      - cascade (default): Connect → Follow → Message+PDF (legacy behavior)
      - connect-follow:    only Connect/Follow, skip Message
      - message:           only Message+PDF, skip Connect/Follow (returns SKIPPED if profile isn't 1st-degree)

    Side-effect on every call: extracts current company from Experience
    section, upserts into `companies`, and writes the link back onto the
    profile doc via `out["current_company_*"]` for the caller to persist.
    """
    rec = recorder if recorder else DebugRecorder(enabled=False)
    out = {"sent": False, "skipped_existing": False, "error": None, "channel": None,
           "current_company_id": None, "current_company_link": None,
           "current_company_name": None, "skipped_blacklist": False}
    try:
        driver.get(profile_url)
        human_sleep(5, 9)
        rec.snap(driver, "01_profile_loaded")
        random_browsing_action(driver)
        human_scroll(driver, steps=2)

        # Blacklist gate (message mode only). Two layers:
        #   1. Scan Topcard + highlights region text for any blacklisted name.
        #      Catches current employees AND past-employee badges ("You both
        #      worked at X"). Cheap and robust to DOM changes since it relies
        #      only on visible text.
        #   2. Structured current-company extraction. Persists the name for
        #      analytics; also gated against blacklist as defense in depth.
        if mode == "message":
            region_text = _topcard_region_text(driver)
            hit = _blacklist_hit_in_text(region_text)
            if hit:
                log.info(f"BLACKLIST[region]: matched '{hit}' in topcard/highlights — skipping without counting")
                out["channel"] = "skipped_blacklist"
                out["skipped_blacklist"] = True
                out["current_company_name"] = hit
                return out

        current = _extract_current_company(driver)
        if current:
            comp_url = current["url"]
            link = None
            comp_id = None
            if comp_url:
                comp_id = _upsert_company(current["name"], comp_url)
                link = comp_url if comp_url.endswith("/") else comp_url + "/"
            out["current_company_id"] = comp_id
            out["current_company_link"] = link
            out["current_company_name"] = current["name"]
            log.info(f"current company: {current['name']} ({link or 'no-url'})")
            if mode == "message" and _is_blacklisted_company(current["name"]):
                log.info(f"BLACKLIST: {current['name']} — skipping without counting")
                out["channel"] = "skipped_blacklist"
                out["skipped_blacklist"] = True
                return out

        connect_el = find_connect_button(driver, profile_url)
        rec.snap(driver, "02_after_connect_lookup")

        if mode == "message":
            # Message-only mode: refuse non-1st-degree profiles.
            if connect_el is not None:
                out["error"] = "mode=message but profile not 1st-degree (Connect button present); skipping"
                out["channel"] = "skipped_not_connected"
                return out
            # Connect invite already sent but not yet accepted → top card shows
            # a 'Pending' withdraw anchor. Don't message; defer for 15 days
            # (handled by run()'s query via referral_pending_observed_at).
            pending_el = find_pending_invitation(driver, profile_url)
            if pending_el is not None:
                out["error"] = "mode=message but invitation still Pending (target hasn't accepted); deferring 15 days"
                out["channel"] = "skipped_pending_invitation"
                return out
        else:
            if connect_el is not None and enable_connect_fallback:
                log.info("Connect anchor present → not 1st-degree; sending connect (skipping message)")
                out["channel"] = "connect"
                result = send_connect(driver, profile_url, recorder=rec)
                out["sent"] = result["sent"]
                out["error"] = result["error"]
                return out

        follow_el = find_follow_button(driver, profile_url)
        rec.snap(driver, "03_after_follow_lookup")
        if mode == "message":
            # In message mode, presence of a Follow button means they haven't
            # reciprocated the follow yet → skip rather than message.
            if follow_el is not None:
                out["error"] = "mode=message but Follow button still present (target hasn't reciprocated follow); skipping"
                out["channel"] = "skipped_follow_not_reciprocated"
                return out
        elif follow_el is not None and enable_connect_fallback:
            log.info("Follow button present (no Connect) → following; will message next run")
            out["channel"] = "follow"
            result = send_follow(driver, profile_url, recorder=rec)
            out["sent"] = result["sent"]
            out["error"] = result["error"]
            return out

        if mode == "connect-follow":
            # Connect/Follow-only mode: don't proceed to messaging.
            out["error"] = "mode=connect-follow and no Connect/Follow available"
            out["channel"] = "skipped_no_connect_or_follow"
            return out

        msg_btn = find_message_button(driver, profile_url)
        rec.snap(driver, "04_after_message_button_lookup")
        if not msg_btn:
            out["error"] = "Neither Connect nor Follow nor Message available on top card"
            return out
        out["channel"] = "message"

        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", msg_btn)
        human_sleep(0.8, 1.6)

        msg_href = msg_btn.get_attribute("href") or ""
        try:
            msg_btn.click()
        except Exception:
            try:
                ActionChains(driver).move_to_element(msg_btn).pause(0.15).click().perform()
            except Exception:
                driver.execute_script("arguments[0].click();", msg_btn)
        human_sleep(3, 5)
        rec.snap(driver, "04_after_message_click")

        try:
            compose = wait_for_compose(driver, timeout=15)
        except TimeoutException:
            # React click didn't open overlay — navigate via href instead.
            if msg_href:
                log.info(f"Compose overlay missing; navigating to msg href: {msg_href[:80]}")
                if msg_href.startswith("/"):
                    msg_href = "https://www.linkedin.com" + msg_href
                try:
                    driver.get(msg_href)
                except Exception as e:
                    # LinkedIn's heavyweight messaging UI (WebSocket + service
                    # worker + IndexedDB) sometimes detaches the CDP session
                    # under uc 3.5.5 + Chrome 148. Surface this so the caller
                    # can bail the entire run rather than cascading FAILs.
                    log.error(f"driver.get(msg_href) crashed: {e}")
                    out["error"] = f"session_lost_during_msg_navigate: {type(e).__name__}: {e}"
                    return out
                # Messaging page can take a while to hydrate; wait longer than overlay.
                human_sleep(8, 12)
                rec.snap(driver, "04c_after_msg_href_navigate")
                try:
                    compose = wait_for_compose(driver, timeout=30)
                except TimeoutException:
                    rec.snap(driver, "04b_message_no_overlay")
                    out["error"] = "compose_unavailable"
                    return out
            else:
                rec.snap(driver, "04b_message_no_overlay")
                out["error"] = "compose_unavailable_no_href"
                return out
        human_sleep(1, 2)
        rec.snap(driver, "05_compose_visible")

        if already_messaged_in_thread(driver):
            out["skipped_existing"] = True
            close_compose_if_open(driver)
            return out

        first_name = first_name_from_url(profile_url)
        msg = message_template.format(first_name=first_name)
        type_message(driver, compose, msg)
        human_sleep(1.5, 3)
        rec.snap(driver, "05_message_typed")

        if resume_path and os.path.exists(resume_path):
            if not attach_resume(driver, resume_path):
                log.warning("Proceeding without attachment")
            rec.snap(driver, "06_after_attach")
        else:
            log.warning(f"Resume not found at {resume_path}")

        human_sleep(3, 6)
        if click_send(driver):
            out["sent"] = True
            human_sleep(2, 4)
            rec.snap(driver, "07_after_send")
        else:
            out["error"] = "Send button never enabled"
            rec.snap(driver, "07_send_disabled")

        close_compose_if_open(driver)
        return out

    except Exception as e:
        out["error"] = f"{type(e).__name__}: {e}"
        rec.snap(driver, f"99_error_{type(e).__name__}")
        save_screenshot_on_error(driver, "referral_messenger")
        return out


def mark_profile(profile_url: str, sent: bool, error: Optional[str],
                 skipped_existing: bool, channel: Optional[str] = None,
                 company_id=None, company_link: Optional[str] = None,
                 company_name: Optional[str] = None,
                 is_blacklisted: bool = False):
    """Persist outcome.

    Only `channel == 'message'` (or `skipped_existing`) sets the terminal
    `referral_messaged: True` flag. Connect and Follow are interim steps —
    we track their own timestamps but keep `referral_messaged: False` so the
    profile re-enters the next run's query, where the cooldown filter
    decides whether to retry now or later (and by then the next-tier action
    may be available, e.g. invitee accepted → Message anchor appears).
    """
    now = datetime.now(pytz.timezone("Asia/Kolkata"))
    update = {}
    if company_id is not None:
        update["current_company_id"] = company_id
    if company_link is not None:
        update["current_company_link"] = company_link
    if company_name is not None:
        update["current_company_name"] = company_name
    if is_blacklisted:
        update["blacklisted"] = True
    if channel == "follow":
        update["referral_followed"] = bool(sent)
        update["referral_followed_at"] = now
        update["referral_messaged"] = False
    elif channel == "connect":
        update["referral_connect_sent"] = bool(sent)
        update["referral_connect_sent_at"] = now
        update["referral_messaged"] = False
    elif channel == "skipped_pending_invitation":
        # Invite sent but not yet accepted. Record observation timestamp so the
        # message-mode query can defer this profile for 15 days.
        update["referral_messaged"] = False
        update["referral_skip_reason"] = channel
        update["referral_pending_observed_at"] = now
    elif channel in ("skipped_follow_not_reciprocated",
                     "skipped_not_connected",
                     "skipped_no_connect_or_follow",
                     "skipped_blacklist"):
        # Mode-restricted skips. Don't flip referral_messaged; leave for retry.
        update["referral_messaged"] = False
        update["referral_skip_reason"] = channel
    else:
        update["referral_messaged"] = sent or skipped_existing
        update["referral_messaged_at"] = now
    if channel:
        update["referral_channel"] = channel
    if skipped_existing:
        update["referral_skip_reason"] = "thread_already_exists"
    if error:
        update["referral_message_error"] = error
    upsert(jc_profiles, {"link": profile_url}, update)


def run(resume_path: str, admin_profile: str, limit: int, headless: bool,
        message_template: str, dry_run: bool, debug: bool = False,
        retry_pending: bool = False, only_url: str = None,
        mode: str = "cascade"):
    if not dry_run and not os.path.exists(resume_path):
        log.error(f"Resume file not found: {resume_path}")
        return

    if only_url:
        url = only_url.rstrip("/")
        query = {"link": url}
        log.info(f"Only-URL mode: targeting single profile {url}")
    elif mode == "message":
        # Message mode targets profiles where we already sent a follow ≥3 days
        # ago. Idea: by now they should have reciprocated. The profile-page
        # runtime check (in message_profile) bails if Follow/Connect button is
        # still visible — meaning they didn't reciprocate yet.
        now_ist = datetime.now(pytz.timezone("Asia/Kolkata"))
        follow_cooldown = now_ist - timedelta(days=3)
        pending_cooldown = now_ist - timedelta(days=15)
        query = {
            "resume_found": True,
            "referral_followed": True,
            "referral_followed_at": {"$lt": follow_cooldown},
            "$and": [
                {"$or": [
                    {"referral_messaged": {"$exists": False}},
                    {"referral_messaged": False},
                ]},
                {"$or": [
                    {"referral_pending_observed_at": {"$exists": False}},
                    {"referral_pending_observed_at": {"$lt": pending_cooldown}},
                ]},
            ],
        }
        log.info("Message mode: targeting profiles followed ≥3 days ago, not yet messaged, "
                 "and not pending-observed within 15 days")
    elif retry_pending:
        query = {
            "resume_found": True,
            "$or": [
                {"referral_messaged": {"$exists": False}},
                {"referral_messaged": False},
            ],
            "$and": [
                {"$or": [
                    {"referral_connect_sent": True},
                    {"referral_followed": True},
                ]},
            ],
        }
        log.info("Retry mode: targeting profiles where connect/follow was already sent (cooldown ignored)")
    else:
        cooldown_cutoff = datetime.now(pytz.timezone("Asia/Kolkata")) - timedelta(days=3)
        query = {
            "resume_found": True,
            "$and": [
                {"$or": [
                    {"referral_messaged": {"$exists": False}},
                    {"referral_messaged": False},
                ]},
                {"$or": [
                    {"referral_followed_at": {"$exists": False}},
                    {"referral_followed_at": {"$lt": cooldown_cutoff}},
                ]},
                {"$or": [
                    {"referral_connect_sent_at": {"$exists": False}},
                    {"referral_connect_sent_at": {"$lt": cooldown_cutoff}},
                ]},
            ],
        }
        # connect-follow only makes sense on profiles that ARE NOT already
        # connected. priority_target docs are 1st-degree connections (seeded
        # from Manage Connections export) so they never expose Connect/Follow
        # buttons — running connect-follow against them just burns the limit.
        if mode == "connect-follow":
            query["priority_target"] = {"$ne": True}
    # Exclude already-blacklisted profiles from being pulled at all.
    if not only_url:
        query.setdefault("blacklisted", {"$ne": True})

    # Over-fetch so we have replacements when runtime checks skip a profile
    # (blacklisted company, Follow not reciprocated, no Connect/Follow button,
    # etc.) without burning a slot of `limit`. Applies to both modes — e.g.
    # connect-follow regularly hits no_connect_or_follow on stale 2nd/3rd-degree
    # profiles and needs replacements to actually hit the daily target.
    fetch_limit = max(limit * 5, limit)
    # Sort order, highest priority first:
    #   1. alumni_of present (explicitly tagged by alumni_seeder) — strongest
    #      signal, since these are likely to reply (shared school context)
    #   2. priority_target (1st-degree connections, manually seeded)
    #   3. oldest referral_followed_at — fairness across the long tail
    # Mongo sort needs a comparable field; alumni_of is ObjectId/None, so we
    # project a boolean via aggregation when we want to sort on its presence.
    pipeline = [
        {"$match": query},
        {"$addFields": {
            "_alumni_score": {"$cond": [
                {"$ifNull": ["$alumni_of", False]}, 1, 0
            ]},
        }},
        {"$sort": {
            "_alumni_score": -1,
            "priority_target": -1,
            "referral_followed_at": 1,
        }},
        {"$limit": fetch_limit},
    ]
    cursor = jc_profiles.aggregate(pipeline)
    try:
        targets = list(cursor)
    finally:
        try:
            cursor.close()
        except Exception:
            pass
    log.info(f"Found {len(targets)} profiles in buffer (target sends: {limit})")
    if dry_run:
        for t in targets:
            log.info(f"[DRY] would message {t.get('link')}")
        return

    # Atomic claim — refuse to start if another consumer holds the account.
    max_wait_min = 30
    waited = 0
    while waited < max_wait_min:
        claimed = jc_admin_profiles.find_one_and_update(
            {"profile": admin_profile, "status": {"$ne": "INACTIVE"}},
            {"$set": {"status": "INACTIVE", "last_used": datetime.utcnow(),
                      "usage_type": "referral_messenger",
                      "updatedAt": datetime.utcnow()}},
        )
        if claimed:
            log.info(f"✅ Claimed account {admin_profile} for referral_messenger")
            break
        log.warning(f"Account {admin_profile} held by another consumer; waiting 1 min ({waited}/{max_wait_min})")
        time.sleep(60)
        waited += 1
    else:
        log.error(f"Could not claim account {admin_profile} after {max_wait_min} min; abort")
        return

    _lazy_selenium()
    SESSION_DEAD_MARKERS = (
        "invalid session id",
        "no such window",
        "session deleted",
        "web view not found",
        "not connected to devtools",
        "session_lost_during_msg_navigate",
    )

    # Chrome 148 + undetected_chromedriver has a race on the first driver.get()
    # where the window can die before navigation completes. Retry the
    # launch+login as a unit so a transient crash doesn't waste the cron slot.
    driver = None
    options = None
    ok = False
    max_launch_attempts = 5
    for attempt in range(1, max_launch_attempts + 1):
        try:
            driver, options = _create_driver_xplatform(
                session_id=admin_profile, headless=headless, debug=debug
            )
            ok = use_cookies_or_login(driver, admin_profile, options)
            if ok:
                break
            log.warning(f"Login attempt {attempt}/{max_launch_attempts} returned False")
        except Exception as e:
            msg = str(e).lower()
            if any(m in msg for m in SESSION_DEAD_MARKERS):
                log.warning(f"Session-dead on launch attempt {attempt}/{max_launch_attempts}: {e}")
            else:
                log.warning(f"Launch attempt {attempt}/{max_launch_attempts} failed: {e}")
        try:
            if driver is not None:
                driver.quit()
        except Exception:
            pass
        driver = None
        if attempt < max_launch_attempts:
            # Exponential backoff: 10, 20, 40, 80s — total worst-case ~2.5min
            # before giving up, well inside the 30min cron window.
            backoff = 10 * (2 ** (attempt - 1))
            log.info(f"Backoff {backoff}s before next launch attempt")
            time.sleep(backoff)

    recorder = DebugRecorder(enabled=debug)
    try:
        recorder.snap(driver, "00_post_login") if driver else None
        if not ok or driver is None:
            log.error("Login failed after retries; abort")
            return

        counted = 0  # successful or "real" attempts; blacklist skips don't count.
        for idx, doc in enumerate(targets, 1):
            if counted >= limit:
                log.info(f"Hit target sends={limit}; stopping run")
                break
            url = (doc.get("link") or "").strip()
            if not url:
                continue
            # FIX #2: pre-flight liveness probe so we don't even attempt a
            # profile on a dead session.
            try:
                _ = driver.current_url
            except Exception as e:
                log.error(f"Driver dead before profile {url} ({e}); stopping run")
                break
            log.info(f"[{idx}/{len(targets)} | counted {counted}/{limit}] -> {url}")
            try:
                result = message_profile(
                    driver, url, resume_path, message_template,
                    enable_connect_fallback=True,
                    recorder=recorder,
                    mode=mode,
                )
                err_text = (result.get("error") or "").lower()
                # FIX #4: permanent skip for profiles whose compose pane never
                # opens (LinkedIn-side block). Set referral_messaged=True so
                # they fall out of the query and stop being retried daily.
                compose_unavailable = result.get("error") in (
                    "compose_unavailable", "compose_unavailable_no_href"
                )
                mark_profile(
                    url,
                    result["sent"] or compose_unavailable,  # treat as terminal
                    result["error"],
                    result["skipped_existing"], result.get("channel"),
                    company_id=result.get("current_company_id"),
                    company_link=result.get("current_company_link"),
                    company_name=result.get("current_company_name"),
                    is_blacklisted=result.get("skipped_blacklist", False),
                )
                channel = result.get("channel") or ""
                is_skip_channel = channel.startswith("skipped_")
                if result.get("skipped_blacklist"):
                    log.info(f"   -> SKIPPED[blacklist] ({result.get('current_company_name')}) — not counted")
                    log_activity(url, "SKIPPED[blacklist]", result.get("current_company_name"))
                    continue
                if is_skip_channel and not result["sent"]:
                    # Runtime skip (Follow still present, no Connect/Follow on
                    # 1st-degree, not-connected in message mode, etc.). Don't
                    # burn a `limit` slot — pull next candidate instead.
                    label = f"SKIPPED[{channel.replace('skipped_','')}]"
                    log.info(f"   -> {label} — not counted")
                    log_activity(url, label, result["error"])
                    continue
                if compose_unavailable:
                    log.info(f"   -> COMPOSE_UNAVAILABLE — marked terminal, not counted")
                    log_activity(url, "COMPOSE_UNAVAILABLE", result["error"])
                    continue
                status = (
                    f"SENT[{channel}]" if result["sent"]
                    else "SKIPPED_EXISTING" if result["skipped_existing"]
                    else "FAILED"
                )
                log_activity(url, status, result["error"])
                log.info(f"   -> {status}")
                counted += 1
                # FIX #1: dead-session detection on swallowed exception text.
                # message_profile catches its own InvalidSessionIdException
                # and packs it into result.error; without this check, the next
                # iteration would also fail and so on (cascade).
                if any(m in err_text for m in SESSION_DEAD_MARKERS):
                    log.error("Browser session lost (detected via result.error); stopping run")
                    break
            except Exception as e:
                err = traceback.format_exc()
                log.error(f"Profile crash: {err}")
                mark_profile(url, False, str(e), False)
                log_activity(url, "FAILED", str(e))
                counted += 1
                # Bail out of loop if Chrome session is dead — every subsequent
                # profile would crash the same way until release.
                err_text = str(e).lower()
                if ("invalid session id" in err_text
                        or "no such window" in err_text
                        or "session deleted" in err_text
                        or "not connected to devtools" in err_text):
                    log.error("Browser session lost; stopping run early")
                    break

            # Long inter-profile gap to look human and stay under safe band.
            human_sleep(90, 180)

    finally:
        if driver is not None:
            try:
                driver.quit()
            except OSError:
                pass
            except Exception as e:
                log.warning(f"driver.quit() failed: {e}")
        try:
            upsert(
                jc_admin_profiles,
                {"profile": admin_profile},
                {"status": "ACTIVE", "updatedAt": datetime.utcnow()},
            )
            log.info(f"🔓 Released account {admin_profile}")
        except Exception as e:
            log.warning(f"release account failed: {e}")


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--resume",
        default="/Users/amishsingh/Downloads/Resume (1).pdf",
        help="Path to resume PDF",
    )
    ap.add_argument(
        "--profile",
        default="19",
        help="Admin profile id (matches admin_profiles.profile)",
    )
    ap.add_argument("--limit", type=int, default=30, help="Max profiles per run")
    ap.add_argument("--headless", action="store_true", help="Run Chrome headless")
    ap.add_argument(
        "--message",
        default=DEFAULT_MESSAGE,
        help="Message template; use {first_name} placeholder",
    )
    ap.add_argument("--dry-run", action="store_true", help="List candidates, no actions")
    ap.add_argument(
        "--debug",
        action="store_true",
        help="Save HTML/screenshot/console/perf log at each step under debug/run_<ts>/",
    )
    ap.add_argument(
        "--retry-pending",
        action="store_true",
        help="Target only profiles where connect/follow was already sent (ignore cooldown). Use to test message flow on previously connected/followed accounts.",
    )
    ap.add_argument(
        "--only-url",
        default=None,
        help="Target a single profile URL (bypasses query). Operational override for re-running a specific profile.",
    )
    ap.add_argument(
        "--mode",
        default="cascade",
        choices=["cascade", "connect-follow", "message"],
        help="cascade (default): Connect → Follow → Message. "
             "connect-follow: only Connect/Follow, never message. "
             "message: only message + PDF for already-connected 1st-degree profiles.",
    )
    return ap.parse_args()


if __name__ == "__main__":
    args = parse_args()
    log.info("=" * 80)
    log.info("LinkedIn Referral Messenger starting")
    log.info(f"Resume     : {args.resume}")
    log.info(f"Admin acct : {args.profile}")
    log.info(f"Limit      : {args.limit}")
    log.info(f"Headless   : {args.headless}")
    log.info(f"Dry run    : {args.dry_run}")
    log.info(f"Debug      : {args.debug}")
    log.info(f"Retry pend : {args.retry_pending}")
    log.info(f"Only URL   : {args.only_url}")
    log.info(f"Mode       : {args.mode}")
    log.info("=" * 80)
    run(
        resume_path=args.resume,
        admin_profile=args.profile,
        limit=args.limit,
        headless=args.headless,
        message_template=args.message,
        dry_run=args.dry_run,
        debug=args.debug,
        retry_pending=args.retry_pending,
        only_url=args.only_url,
        mode=args.mode,
    )
