"""
Cross-platform path detection for jc_scripts.

Centralizes every host-specific path so individual scripts no longer hardcode
Windows paths. All accessors:
  - Return the FIRST existing candidate.
  - Fall back to `shutil.which()` for binaries on PATH.
  - Honor explicit env-var overrides (the most important escape hatch).
  - Return `None` if nothing is found — callers decide how to react.

Env-var overrides (set any of these to skip detection):
    JC_CHROME_BINARY         — path to chrome/chromium/brave/edge binary
    JC_CHROMEDRIVER_BINARY   — path to chromedriver
    JC_OPENVPN_BINARY        — path to openvpn executable
    JC_OPENVPN_CONFIG_DIR    — directory containing *.ovpn files
    JC_WKHTMLTOPDF_BINARY    — path to wkhtmltopdf
    JC_PROJECT_ROOT          — explicit project root (defaults to repo root)
    JC_COOKIES_DIR           — overrides cookies dir
    JC_REPORTS_DIR           — overrides reports dir
    JC_RESUME_CACHE_DIR      — overrides local resume-text cache dir
    JC_LLM_DRAFT_CACHE_DIR   — overrides local LLM-draft memoization cache dir
"""

import os
import platform
import re
import shutil
import subprocess
from functools import lru_cache
from typing import Optional


# ----------------------------------------------------------------------
# Project layout
# ----------------------------------------------------------------------

@lru_cache(maxsize=1)
def project_root() -> str:
    """Repo root: parent of jc_scripts. Honors JC_PROJECT_ROOT."""
    override = os.environ.get("JC_PROJECT_ROOT")
    if override and os.path.isdir(override):
        return os.path.abspath(override)
    here = os.path.dirname(os.path.abspath(__file__))     # .../jc_scripts/core
    return os.path.abspath(os.path.join(here, "..", ".."))


@lru_cache(maxsize=1)
def jc_scripts_dir() -> str:
    return os.path.join(project_root(), "jc_scripts")


@lru_cache(maxsize=1)
def cookies_dir() -> str:
    override = os.environ.get("JC_COOKIES_DIR")
    path = override if override else os.path.join(jc_scripts_dir(), "cookies")
    os.makedirs(path, exist_ok=True)
    return path


@lru_cache(maxsize=1)
def reports_dir() -> str:
    override = os.environ.get("JC_REPORTS_DIR")
    path = override if override else os.path.join(jc_scripts_dir(), "core", "reports")
    os.makedirs(path, exist_ok=True)
    return path


@lru_cache(maxsize=1)
def resume_cache_dir() -> str:
    """Local cache of extracted resume text, keyed by document id (see
    resume_extractor.py). This is a client-side performance cache only --
    the desktop app fetches resume bytes fresh from the backend's
    authenticated file proxy every time and re-parses them into this cache
    rather than syncing extracted text back to any shared/central record."""
    override = os.environ.get("JC_RESUME_CACHE_DIR")
    path = override if override else os.path.join(jc_scripts_dir(), "core", "resume_cache")
    os.makedirs(path, exist_ok=True)
    return path


@lru_cache(maxsize=1)
def llm_draft_cache_dir() -> str:
    """Local memoization cache for llm_drafter.py's draft_answer() --
    previously a shared Mongo collection (llm_draft_cache) written
    directly by Python; that module's own docstring already called it "an
    internal memoization aid, not something the Node backend or frontend
    ever reads", so moving it to a local per-machine cache changes nothing
    externally visible while dropping one more MONGO_URI dependency from
    the client-side apply engine."""
    override = os.environ.get("JC_LLM_DRAFT_CACHE_DIR")
    path = override if override else os.path.join(jc_scripts_dir(), "core", "llm_draft_cache")
    os.makedirs(path, exist_ok=True)
    return path


def cookies_file(profile_id) -> str:
    """Full path to the cookie pickle for an admin profile."""
    return os.path.join(cookies_dir(), f"linkedin_cookies{profile_id}.pkl")


def local_profile_id(student_email: str) -> str:
    """Filesystem-safe cookie-file key for one student's own local
    LinkedIn session (see browser_helpers.use_local_session /
    capture_first_run_session) -- derived from their JobsConfirmed email
    so it's stable across runs on the same machine, and never a shared
    admin_profiles pool id."""
    import re

    return re.sub(r"[^a-zA-Z0-9_.-]", "_", student_email.lower())


# ----------------------------------------------------------------------
# Generic helpers
# ----------------------------------------------------------------------

def _first_existing(paths) -> Optional[str]:
    for p in paths:
        if p and os.path.exists(p):
            return p
    return None


def _which_any(names) -> Optional[str]:
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    return None


def _sysname() -> str:
    return platform.system().lower()  # 'darwin', 'linux', 'windows'


# ----------------------------------------------------------------------
# Chromium-family browser detection
# ----------------------------------------------------------------------

def _chromium_candidates():
    sysname = _sysname()
    if "darwin" in sysname:
        return [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            os.path.expanduser("~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        ]
    if "windows" in sysname:
        program_files = [
            os.environ.get("PROGRAMFILES", r"C:\Program Files"),
            os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
            os.environ.get("LOCALAPPDATA", ""),
        ]
        winrelpaths = [
            r"Google\Chrome\Application\chrome.exe",
            r"Chromium\Application\chrome.exe",
            r"BraveSoftware\Brave-Browser\Application\brave.exe",
            r"Microsoft\Edge\Application\msedge.exe",
        ]
        out = []
        for base in program_files:
            for rel in winrelpaths:
                if base:
                    out.append(os.path.join(base, rel))
        return out
    # linux
    return [
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium-browser",
        "/usr/bin/chromium",
        "/usr/bin/brave-browser",
        "/snap/bin/chromium",
        "/snap/bin/brave",
    ]


@lru_cache(maxsize=1)
def detect_chromium_binary() -> Optional[str]:
    """Best-effort path to a Chromium-family browser. None if not found."""
    override = os.environ.get("JC_CHROME_BINARY")
    if override and os.path.exists(override):
        return override
    found = _first_existing(_chromium_candidates())
    if found:
        return found
    # PATH fallback
    return _which_any([
        "google-chrome", "google-chrome-stable",
        "chromium-browser", "chromium",
        "brave-browser", "brave", "chrome",
    ])


def detect_chrome_major_version(binary_path: Optional[str] = None) -> Optional[int]:
    """Parse `<chrome> --version` for the major version number."""
    binary_path = binary_path or detect_chromium_binary()
    if not binary_path:
        return None
    try:
        out = subprocess.check_output(
            [binary_path, "--version"],
            stderr=subprocess.STDOUT,
            timeout=10,
        )
        text = out.decode(errors="ignore").strip()
        m = re.search(r"(\d+)\.\d+\.\d+", text)
        if m:
            return int(m.group(1))
    except Exception:
        return None
    return None


@lru_cache(maxsize=1)
def detect_chromedriver_binary() -> Optional[str]:
    """Locate chromedriver. uc usually manages this, but exposed for completeness."""
    override = os.environ.get("JC_CHROMEDRIVER_BINARY")
    if override and os.path.exists(override):
        return override
    return _which_any(["chromedriver", "chromedriver.exe"])


# ----------------------------------------------------------------------
# OpenVPN detection
# ----------------------------------------------------------------------

def _openvpn_binary_candidates():
    sysname = _sysname()
    if "windows" in sysname:
        return [
            r"C:\Program Files\OpenVPN\bin\openvpn.exe",
            r"C:\Program Files (x86)\OpenVPN\bin\openvpn.exe",
        ]
    if "darwin" in sysname:
        return [
            "/usr/local/sbin/openvpn",
            "/opt/homebrew/sbin/openvpn",
            "/opt/homebrew/bin/openvpn",
            "/usr/local/bin/openvpn",
        ]
    return ["/usr/sbin/openvpn", "/usr/bin/openvpn"]


def _openvpn_config_candidates():
    sysname = _sysname()
    if "windows" in sysname:
        return [
            r"C:\Program Files\OpenVPN\config",
            r"C:\Program Files (x86)\OpenVPN\config",
            os.path.join(os.environ.get("USERPROFILE", ""), "OpenVPN", "config"),
        ]
    if "darwin" in sysname:
        return [
            "/usr/local/etc/openvpn",
            "/opt/homebrew/etc/openvpn",
            os.path.expanduser("~/openvpn"),
            os.path.expanduser("~/.openvpn"),
        ]
    return [
        "/etc/openvpn",
        "/etc/openvpn/client",
        os.path.expanduser("~/.openvpn"),
        os.path.expanduser("~/openvpn"),
    ]


@lru_cache(maxsize=1)
def detect_openvpn_binary() -> Optional[str]:
    override = os.environ.get("JC_OPENVPN_BINARY")
    if override and os.path.exists(override):
        return override
    found = _first_existing(_openvpn_binary_candidates())
    if found:
        return found
    return _which_any(["openvpn", "openvpn.exe"])


@lru_cache(maxsize=1)
def detect_openvpn_config_dir() -> Optional[str]:
    override = os.environ.get("JC_OPENVPN_CONFIG_DIR")
    if override and os.path.isdir(override):
        return override
    return _first_existing(_openvpn_config_candidates())


@lru_cache(maxsize=1)
def detect_openvpn_process_name() -> str:
    """The process name `psutil.process_iter` should match for `disconnect`."""
    return "openvpn.exe" if "windows" in _sysname() else "openvpn"


# ----------------------------------------------------------------------
# wkhtmltopdf detection
# ----------------------------------------------------------------------

def _wkhtmltopdf_candidates():
    sysname = _sysname()
    if "windows" in sysname:
        return [
            r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe",
            r"C:\Program Files (x86)\wkhtmltopdf\bin\wkhtmltopdf.exe",
        ]
    if "darwin" in sysname:
        return [
            "/usr/local/bin/wkhtmltopdf",
            "/opt/homebrew/bin/wkhtmltopdf",
        ]
    return ["/usr/bin/wkhtmltopdf", "/usr/local/bin/wkhtmltopdf"]


@lru_cache(maxsize=1)
def detect_wkhtmltopdf() -> Optional[str]:
    override = os.environ.get("JC_WKHTMLTOPDF_BINARY")
    if override and os.path.exists(override):
        return override
    found = _first_existing(_wkhtmltopdf_candidates())
    if found:
        return found
    return _which_any(["wkhtmltopdf", "wkhtmltopdf.exe"])


# ----------------------------------------------------------------------
# CLI: print everything (useful for ops debugging)
# ----------------------------------------------------------------------

if __name__ == "__main__":
    print(f"platform               : {platform.system()} {platform.release()}")
    print(f"project_root           : {project_root()}")
    print(f"jc_scripts_dir         : {jc_scripts_dir()}")
    print(f"cookies_dir            : {cookies_dir()}")
    print(f"reports_dir            : {reports_dir()}")
    print(f"chromium_binary        : {detect_chromium_binary()}")
    print(f"chrome_major_version   : {detect_chrome_major_version()}")
    print(f"chromedriver_binary    : {detect_chromedriver_binary()}")
    print(f"openvpn_binary         : {detect_openvpn_binary()}")
    print(f"openvpn_config_dir     : {detect_openvpn_config_dir()}")
    print(f"openvpn_process_name   : {detect_openvpn_process_name()}")
    print(f"wkhtmltopdf            : {detect_wkhtmltopdf()}")
