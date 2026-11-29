"""
Minimal local HTTP sidecar wrapping the apply engine (draft_runner.py /
submit_runner.py) for the desktop Electron shell to call, per the
desktop-app plan's "Python sidecar exposing a small local HTTP or stdio
interface the main process calls."

MVP LIMITATION (explicitly deferred, not an oversight): every route here
runs its Selenium pass SYNCHRONOUSLY and blocks the HTTP request until the
whole batch finishes -- a draft/submit batch can easily take several
minutes (each job includes a deliberate 120-240s human_sleep between
jobs, on top of the LLM/browser work itself). That's fine for manual
CLI-style testing but will need to become an async job-queue + polling
model (POST starts a run and returns a run id, GET /run/<id> reports
progress/result) before this is wired into the actual Electron UI, so the
renderer isn't left with a multi-minute fetch() hanging. Not built here
because there's no renderer calling it yet (see jc_desktop/'s Phase 0
scope) -- this file is the next thing to reach for once that UI exists.

Security: binds to 127.0.0.1 only (never 0.0.0.0) and, when
JC_SIDECAR_TOKEN is set, requires that same shared secret in the
X-Sidecar-Token header on every request except /health -- the Electron
main process is expected to generate that secret at spawn time, pass it
to this process via the JC_SIDECAR_TOKEN env var, and send it back on
every call. This is NOT a substitute for the JobsConfirmed bearer token
(still required per-request in the body, exactly like draft_runner.py's
own --token/--email+--password CLI args) -- it only stops another local
process on the same machine from driving this one.

Session model: this sidecar never attempts a LinkedIn login itself. Call
POST /linkedin/connect once per machine (and again whenever the session
expires) -- it launches a real, VISIBLE browser window and waits for the
student to log in however LinkedIn asks (password, 2FA, a passkey,
whatever); their password never reaches this process. /draft and /submit
both fail fast with a clear message if no valid local session exists yet
(see browser_helpers.use_local_session / capture_first_run_session).

Run (manual testing):
    JC_SIDECAR_TOKEN=devsecret python -m jc_scripts.service.sidecar_server

    curl -s localhost:8765/health
    curl -s -X POST localhost:8765/linkedin/connect \
        -H "X-Sidecar-Token: devsecret" -H "Content-Type: application/json" \
        -d '{"token": "<jc jwt>"}'
    curl -s -X POST localhost:8765/draft \
        -H "X-Sidecar-Token: devsecret" -H "Content-Type: application/json" \
        -d '{"token": "<jc jwt>", "only_job_id": "...", "headless": true}'
"""

import os
import traceback
from functools import wraps

from flask import Flask, jsonify, request

from jc_scripts.core.linkedin.apply import draft_runner, submit_runner
from jc_scripts.core.linkedin.helpers.browser_helpers import (
    capture_first_run_session,
    cleanup_driver,
    create_driver,
)
from jc_scripts.core.logger import log
from jc_scripts.core.platform_paths import local_profile_id
from jc_scripts.service.api_client import ApiClient, ApiError

app = Flask(__name__)

SIDECAR_PORT = int(os.environ.get("JC_SIDECAR_PORT", "8765"))
SIDECAR_TOKEN = os.environ.get("JC_SIDECAR_TOKEN")


def _require_sidecar_token(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if SIDECAR_TOKEN and request.headers.get("X-Sidecar-Token") != SIDECAR_TOKEN:
            return jsonify({"success": False, "message": "Invalid or missing X-Sidecar-Token"}), 401
        return fn(*args, **kwargs)
    return wrapper


def _client_from_body(body: dict) -> ApiClient:
    token = body.get("token")
    if token:
        return ApiClient(token=token, base_url=body.get("api_base_url"))
    email, password = body.get("email"), body.get("password")
    if email and password:
        return ApiClient.login(email, password, base_url=body.get("api_base_url"))
    raise ValueError("Request body must include either 'token' or 'email'+'password'")


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/draft", methods=["POST"])
@_require_sidecar_token
def draft():
    body = request.get_json(force=True, silent=True) or {}
    try:
        client = _client_from_body(body)
    except (ValueError, ApiError) as e:
        return jsonify({"success": False, "message": str(e)}), 400

    try:
        draft_runner.run(
            client,
            only_job_id=body.get("only_job_id"),
            limit=int(body.get("limit", 3)),
            headless=bool(body.get("headless", True)),
            debug=bool(body.get("debug", False)),
            only_job_link=body.get("only_job_link"),
            only_job_title=body.get("only_job_title"),
            override_daily_cap=bool(body.get("override_daily_cap", False)),
        )
        return jsonify({"success": True})
    except Exception as e:
        log.error(f"/draft failed: {type(e).__name__}: {e}\n{traceback.format_exc()}")
        return jsonify({"success": False, "message": f"{type(e).__name__}: {e}"}), 500


@app.route("/submit", methods=["POST"])
@_require_sidecar_token
def submit():
    body = request.get_json(force=True, silent=True) or {}
    try:
        client = _client_from_body(body)
    except (ValueError, ApiError) as e:
        return jsonify({"success": False, "message": str(e)}), 400

    try:
        submit_runner.run(
            client,
            only_draft_id=body.get("only_draft_id"),
            limit=int(body.get("limit", 3)),
            headless=bool(body.get("headless", True)),
            debug=bool(body.get("debug", False)),
        )
        return jsonify({"success": True})
    except Exception as e:
        log.error(f"/submit failed: {type(e).__name__}: {e}\n{traceback.format_exc()}")
        return jsonify({"success": False, "message": f"{type(e).__name__}: {e}"}), 500


@app.route("/linkedin/connect", methods=["POST"])
@_require_sidecar_token
def linkedin_connect():
    """First-run (or re-run, once a session expires) LinkedIn session
    capture -- see the module docstring's "Session model" note. This is
    the one route here that deliberately launches HEADFUL regardless of
    any 'headless' flag in the body: a human has to be able to see and
    interact with the window. On a desktop machine this pops open a real,
    separate Chrome window (Selenium-driven, not embedded in Electron) --
    expected, not a bug; the Electron UI's job is just to tell the student
    to go complete it there and to poll this route's result."""
    body = request.get_json(force=True, silent=True) or {}
    try:
        client = _client_from_body(body)
    except (ValueError, ApiError) as e:
        return jsonify({"success": False, "message": str(e)}), 400

    try:
        student = client.get_student_profile().get("student") or {}
        student_email = student.get("email")
        if not student_email:
            return jsonify({"success": False, "message": "Could not resolve the logged-in student's own profile"}), 400

        profile_id = local_profile_id(student_email)
        timeout_seconds = int(body.get("timeout_seconds", 300))
        driver, _options = create_driver(session_id=profile_id, headless=False)
        try:
            ok = capture_first_run_session(driver, profile_id, timeout_seconds=timeout_seconds)
        finally:
            cleanup_driver(driver)

        if ok:
            return jsonify({"success": True})
        return jsonify({"success": False, "message": "Login was not completed within the timeout"}), 408
    except Exception as e:
        log.error(f"/linkedin/connect failed: {type(e).__name__}: {e}\n{traceback.format_exc()}")
        return jsonify({"success": False, "message": f"{type(e).__name__}: {e}"}), 500


if __name__ == "__main__":
    if not SIDECAR_TOKEN:
        log.warning(
            "JC_SIDECAR_TOKEN not set — sidecar is UNAUTHENTICATED on localhost; "
            "fine for manual testing, never for real Electron wiring"
        )
    app.run(host="127.0.0.1", port=SIDECAR_PORT, debug=False)
