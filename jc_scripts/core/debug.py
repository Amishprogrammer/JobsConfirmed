"""
Central debug instrumentation for jc_scripts/core.

Env-gated. When JC_DEBUG=1 (or any truthy value) is set:
  - DebugRecorder writes per-step artifacts (HTML, screenshot, console+perf logs).
  - debug_event() appends JSON-line breadcrumbs to debug/<run>/events.jsonl.
  - probe(label, fn, *args, **kw) wraps a callable and records duration / error.

Artifact root resolution:
  1. JC_DEBUG_DIR env var (absolute or relative to project_root)
  2. <project_root>/debug

Every run creates a sub-directory: debug/run_<YYYYMMDD_HHMMSS>_<scope>.

Public API:
    is_enabled()                       -> bool
    new_run(scope: str) -> RunDir      # immutable obj with .path / .scope
    DebugRecorder(driver, run, label)  # selenium artifact capture
    debug_event(run, kind, **payload)  # JSON breadcrumb
    probe(run, label, fn, *a, **kw)    # time/error capture
    capture_exception(run, exc, ctx)   # save traceback + ctx as .json
    snapshot_db(run, coll, query)      # serialize Mongo doc snapshot
"""

import json
import os
import sys
import time
import traceback
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Optional

from jc_scripts.core.logger import log
from jc_scripts.core.platform_paths import project_root


# ----------------------------------------------------------------------
# Toggle / paths
# ----------------------------------------------------------------------

def is_enabled() -> bool:
    return os.environ.get("JC_DEBUG", "").strip().lower() in ("1", "true", "yes", "on")


def _debug_root() -> str:
    override = os.environ.get("JC_DEBUG_DIR")
    if override:
        return override if os.path.isabs(override) else os.path.join(project_root(), override)
    return os.path.join(project_root(), "debug")


@dataclass(frozen=True)
class RunDir:
    path: str
    scope: str

    def file(self, name: str) -> str:
        return os.path.join(self.path, name)


def new_run(scope: str) -> Optional[RunDir]:
    """Create a fresh run directory for `scope`. Returns None if debug disabled."""
    if not is_enabled():
        return None
    safe_scope = "".join(c if c.isalnum() or c in "-_" else "_" for c in scope)[:60]
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(_debug_root(), f"run_{ts}_{safe_scope}_{uuid.uuid4().hex[:6]}")
    os.makedirs(path, exist_ok=True)
    log.info(f"[debug] run dir: {path}")
    return RunDir(path=path, scope=scope)


# ----------------------------------------------------------------------
# JSON breadcrumb log
# ----------------------------------------------------------------------

def debug_event(run: Optional[RunDir], kind: str, **payload):
    if run is None:
        return
    rec = {
        "ts": datetime.utcnow().isoformat() + "Z",
        "kind": kind,
        **payload,
    }
    try:
        with open(run.file("events.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, default=str) + "\n")
    except Exception as e:
        log.warning(f"[debug] could not write event: {e}")


def capture_exception(run: Optional[RunDir], exc: BaseException, **ctx):
    if run is None:
        return
    fname = f"exc_{int(time.time()*1000)}.json"
    body = {
        "ts": datetime.utcnow().isoformat() + "Z",
        "type": type(exc).__name__,
        "msg": str(exc),
        "traceback": traceback.format_exception(type(exc), exc, exc.__traceback__),
        "ctx": ctx,
    }
    try:
        with open(run.file(fname), "w", encoding="utf-8") as f:
            json.dump(body, f, indent=2, default=str)
    except Exception as e:
        log.warning(f"[debug] could not write exception: {e}")
    debug_event(run, "exception", type=type(exc).__name__, msg=str(exc), ctx=ctx)


# ----------------------------------------------------------------------
# Probe (time / error wrapper)
# ----------------------------------------------------------------------

def probe(run: Optional[RunDir], label: str, fn: Callable, *args, **kwargs) -> Any:
    """Call fn(*args, **kwargs); record duration and any exception."""
    if run is None:
        return fn(*args, **kwargs)
    t0 = time.perf_counter()
    try:
        out = fn(*args, **kwargs)
        debug_event(run, "probe", label=label, ms=round((time.perf_counter() - t0) * 1000, 1), ok=True)
        return out
    except BaseException as e:
        debug_event(run, "probe", label=label,
                    ms=round((time.perf_counter() - t0) * 1000, 1),
                    ok=False, error=f"{type(e).__name__}: {e}")
        capture_exception(run, e, label=label)
        raise


@contextmanager
def probe_block(run: Optional[RunDir], label: str):
    if run is None:
        yield
        return
    t0 = time.perf_counter()
    try:
        yield
        debug_event(run, "probe_block", label=label,
                    ms=round((time.perf_counter() - t0) * 1000, 1), ok=True)
    except BaseException as e:
        debug_event(run, "probe_block", label=label,
                    ms=round((time.perf_counter() - t0) * 1000, 1),
                    ok=False, error=f"{type(e).__name__}: {e}")
        capture_exception(run, e, label=label)
        raise


# ----------------------------------------------------------------------
# DB snapshot
# ----------------------------------------------------------------------

def snapshot_db(run: Optional[RunDir], collection, query: dict, label: str = "doc"):
    if run is None:
        return
    try:
        doc = collection.find_one(query)
    except Exception as e:
        debug_event(run, "db_snapshot_error", label=label, query=str(query), error=str(e))
        return
    fname = f"db_{label}_{int(time.time()*1000)}.json"
    try:
        with open(run.file(fname), "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=2, default=str)
    except Exception as e:
        log.warning(f"[debug] could not write db snapshot: {e}")


# ----------------------------------------------------------------------
# Selenium artifact recorder (HAR-like)
# ----------------------------------------------------------------------

class DebugRecorder:
    """Captures HTML / screenshot / console log / perf log per step.

    Usage:
        run = new_run("referral_messenger")
        rec = DebugRecorder(driver, run, "send_connect")
        rec.snapshot("after_click")

    No-ops when run is None (debug disabled).
    """

    def __init__(self, driver, run: Optional[RunDir], label: str):
        self.driver = driver
        self.run = run
        self.label = label
        self.step = 0

    def _slug(self, suffix: str) -> str:
        self.step += 1
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in suffix)[:40]
        return f"{self.label}_{self.step:03d}_{safe}"

    def snapshot(self, suffix: str = "step"):
        if self.run is None or self.driver is None:
            return
        slug = self._slug(suffix)
        # URL + title
        url = self._safe(lambda: self.driver.current_url, "")
        title = self._safe(lambda: self.driver.title, "")
        debug_event(self.run, "selenium_step", label=self.label, step=self.step,
                    suffix=suffix, url=url, title=title)
        # HTML
        try:
            html = self.driver.page_source
            with open(self.run.file(slug + ".html"), "w", encoding="utf-8") as f:
                f.write(html)
        except Exception as e:
            debug_event(self.run, "snapshot_html_error", error=str(e))
        # Screenshot
        try:
            self.driver.save_screenshot(self.run.file(slug + ".png"))
        except Exception as e:
            debug_event(self.run, "snapshot_screenshot_error", error=str(e))
        # Browser console log
        for log_type in ("browser", "performance"):
            try:
                entries = self.driver.get_log(log_type)
                if entries:
                    with open(self.run.file(f"{slug}.{log_type}.json"), "w", encoding="utf-8") as f:
                        json.dump(entries, f, indent=2, default=str)
            except Exception:
                pass  # not all drivers expose all log types

    @staticmethod
    def _safe(fn, default):
        try:
            return fn()
        except Exception:
            return default


# ----------------------------------------------------------------------
# CLI: smoke-print state
# ----------------------------------------------------------------------

if __name__ == "__main__":
    print(f"JC_DEBUG enabled        : {is_enabled()}")
    print(f"debug root              : {_debug_root()}")
    run = new_run("cli_smoke")
    if run:
        debug_event(run, "cli_smoke", note="cli invocation")
        print(f"run dir created         : {run.path}")
    else:
        print("(debug disabled — set JC_DEBUG=1 to write artifacts)")
