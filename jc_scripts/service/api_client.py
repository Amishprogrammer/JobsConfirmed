"""
Thin HTTP client wrapping every JobsConfirmed backend call the client-side
apply engine needs (profile, jobs, drafts, outreach, debug reports, resume
bytes). This module is the ONLY place in the apply engine that is allowed
to know about the backend's REST shape — everything else in
jc_scripts/core/linkedin/apply/ talks to ApiClient, never to
jc_scripts.core.db.get_jc_collection or MinIO/boto3 directly.

Why this exists: the desktop app runs on a student's own machine and must
never hold MONGO_URI/MINIO_* service credentials (see the desktop-app
plan's client API surface principle). A single student-scoped JWT,
obtained the same way the web app logs in, is enough to do everything the
apply engine needs.

Auth:
    Pass a bearer token directly (ApiClient(token=...)), or call
    ApiClient.login(email, password) to obtain one — login() reproduces
    the base64 password-encoding quirk authController.js's
    decodeClientPassword() expects, so callers here always pass the real
    plaintext password. In production the Electron main process owns the
    login flow and hands this sidecar a token; login() exists mainly for
    standalone/CLI use and local testing.

Base URL:
    JC_API_BASE_URL env var, default http://localhost:5000 — same
    variable name and default jc_desktop/main.js already uses, so both
    processes point at the same backend with no extra config.
"""
import base64
import os
from typing import Any, Dict, List, Optional

import requests

DEFAULT_TIMEOUT = 20  # seconds — generous but bounded; this is a local desktop client, not a batch job


class ApiError(Exception):
    """Raised for any non-2xx response or a response with no parseable body."""

    def __init__(self, message: str, status_code: Optional[int] = None, payload: Optional[dict] = None):
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload or {}


class ApiClient:
    def __init__(self, token: Optional[str] = None, base_url: Optional[str] = None):
        self.base_url = (base_url or os.environ.get("JC_API_BASE_URL") or "http://localhost:5000").rstrip("/")
        self.token = token or os.environ.get("JC_API_TOKEN")
        self._session = requests.Session()

    # ------------------------------------------------------------------
    # Auth
    # ------------------------------------------------------------------
    @classmethod
    def login(cls, email: str, password: str, base_url: Optional[str] = None) -> "ApiClient":
        """Logs in and returns a ready-to-use client. Pass the real
        plaintext password — it is base64-encoded here before sending,
        matching decodeClientPassword() server-side."""
        base = (base_url or os.environ.get("JC_API_BASE_URL") or "http://localhost:5000").rstrip("/")
        encoded_password = base64.b64encode(password.encode("utf-8")).decode("ascii")
        resp = requests.post(
            f"{base}/api/auth/login",
            json={"email": email, "password": encoded_password},
            timeout=DEFAULT_TIMEOUT,
        )
        data = cls._parse(resp)
        token = (data.get("user") or {}).get("token")
        if not token:
            raise ApiError("Login succeeded but no token was returned", resp.status_code, data)
        return cls(token=token, base_url=base)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    @staticmethod
    def _parse(resp: "requests.Response") -> dict:
        try:
            data = resp.json()
        except ValueError:
            data = {}
        if not resp.ok:
            message = data.get("message") or data.get("error") or f"HTTP {resp.status_code}"
            raise ApiError(message, resp.status_code, data)
        return data

    def _headers(self, extra: Optional[dict] = None) -> dict:
        if not self.token:
            raise ApiError("ApiClient has no auth token set — call login() or pass token=")
        headers = {"Authorization": f"Bearer {self.token}"}
        if extra:
            headers.update(extra)
        return headers

    def _request(self, method: str, path: str, headers: Optional[dict] = None, **kwargs) -> dict:
        url = f"{self.base_url}{path}"
        kwargs.setdefault("timeout", DEFAULT_TIMEOUT)
        resp = self._session.request(method, url, headers=self._headers(headers), **kwargs)
        return self._parse(resp)

    # ------------------------------------------------------------------
    # Runtime config / permissions
    # ------------------------------------------------------------------
    def get_runtime_config(self) -> dict:
        """Current permissions/capabilities — poll this instead of caching
        a stale JWT's baked-in permissions (see clientController.js)."""
        return self._request("GET", "/api/client/runtime-config")

    def has_auto_outreach(self) -> bool:
        return bool((self.get_runtime_config().get("capabilities") or {}).get("autoOutreach"))

    # ------------------------------------------------------------------
    # Applicant profile
    # ------------------------------------------------------------------
    def get_applicant_profile(self) -> dict:
        return self._request("GET", "/api/applicant-profile/me")

    def get_student_profile(self) -> dict:
        """The logged-in student's own Student document (name, college,
        resume_url, graduation_year, etc.) — see studentController.js's
        getStudentProfile, which resolves "me" off the JWT's email, so no
        id needs to be passed. Response shape is {student: {...}}."""
        return self._request("GET", "/api/students/")

    # ------------------------------------------------------------------
    # Jobs
    # ------------------------------------------------------------------
    def get_jobs(self, page: int = 1, limit: int = 50, source: Optional[str] = None,
                 company: Optional[str] = None, q: Optional[str] = None) -> dict:
        params: Dict[str, Any] = {"page": page, "limit": limit}
        if source:
            params["source"] = source
        if company:
            params["company"] = company
        if q:
            params["q"] = q
        return self._request("GET", "/api/jobs", params=params)

    def get_job(self, job_id: str) -> dict:
        """Single job by Mongo _id -- {job: {...}}. See jobController.js's
        getJobById."""
        return self._request("GET", f"/api/jobs/{job_id}")

    def ingest_jobs(self, jobs: List[Dict[str, Any]]) -> dict:
        """jobs: list of dicts with job_title, source, company, location,
        job_link, time_posted (REQUIRED_FIELDS in clientController.js's
        ingestJobs). Returns results: [{job_link, source, id}] for every
        job the server accepted — GET /api/jobs has no job_link filter, so
        this is the only way to get the real Mongo _id back."""
        return self._request("POST", "/api/client/jobs/ingest", json={"jobs": jobs})

    # ------------------------------------------------------------------
    # Referral candidates
    # ------------------------------------------------------------------
    def ingest_referral_candidates(self, candidates: List[Dict[str, Any]]) -> dict:
        """candidates: list of dicts with at least link, name, and
        company (or company_id) — see ingestReferralCandidates."""
        return self._request("POST", "/api/client/referral-candidates/ingest", json={"candidates": candidates})

    # ------------------------------------------------------------------
    # Outreach (Connect/Follow/Message) — gated server-side on the live
    # auto_outreach permission, not the JWT's baked-in copy.
    # ------------------------------------------------------------------
    def submit_outreach_event(self, action: str, status: str, profile_id: Optional[str] = None,
                               profile_link: Optional[str] = None, message_text: str = "",
                               error_message: str = "", debug_run_id: str = "",
                               client_event_id: Optional[str] = None) -> dict:
        if not profile_id and not profile_link:
            raise ValueError("submit_outreach_event requires profile_id or profile_link")
        body: Dict[str, Any] = {
            "action": action,
            "status": status,
            "message_text": message_text,
            "error_message": error_message,
            "debug_run_id": debug_run_id,
        }
        if profile_id:
            body["profile_id"] = profile_id
        if profile_link:
            body["profile_link"] = profile_link
        if client_event_id:
            body["client_event_id"] = client_event_id
        return self._request("POST", "/api/client/outreach-event", json=body)

    # ------------------------------------------------------------------
    # Application drafts
    # ------------------------------------------------------------------
    def list_application_drafts(self, status: Optional[str] = None, batch_id: Optional[str] = None,
                                 page: int = 1, limit: int = 100) -> dict:
        """status="all" returns every draft regardless of status — use this
        to check what's already drafted for this student before re-drafting
        a job (see applicationDraftController.js's listDrafts)."""
        params: Dict[str, Any] = {"page": page, "limit": limit}
        if status:
            params["status"] = status
        if batch_id:
            params["batch_id"] = batch_id
        return self._request("GET", "/api/application-drafts", params=params)

    def get_application_draft(self, draft_id: str) -> dict:
        """Single draft by _id, job populated -- {success, draft}. See
        applicationDraftController.js's getDraft."""
        return self._request("GET", f"/api/application-drafts/{draft_id}")

    def create_or_update_application_draft(self, job_id: Optional[str] = None, job_link: Optional[str] = None,
                                            source: Optional[str] = None, status: str = "drafted",
                                            answers: Optional[List[Dict[str, Any]]] = None,
                                            batch_id: str = "", resume_version_used: str = "",
                                            draft_error: str = "", debug_run_id: str = "") -> dict:
        """The client-side counterpart to easy_apply_walker.py's old direct
        Mongo write (save_application_draft) — see
        clientController.js:createOrUpdateApplicationDraft. Upserts on
        {student, job}: calling this again for the same job overwrites the
        previous draft (e.g. a retry after a failed attempt)."""
        if not job_id and not job_link:
            raise ValueError("create_or_update_application_draft requires job_id or job_link")
        body: Dict[str, Any] = {
            "status": status,
            "answers": answers or [],
            "batch_id": batch_id,
            "resume_version_used": resume_version_used,
            "draft_error": draft_error,
            "debug_run_id": debug_run_id,
        }
        if job_id:
            body["job_id"] = job_id
        if job_link:
            body["job_link"] = job_link
            if source:
                body["source"] = source
        return self._request("POST", "/api/client/application-draft", json=body)

    def update_draft_answers(self, draft_id: str, answers: List[Dict[str, Any]]) -> dict:
        """answers must be the FULL, index-aligned array
        ([{edited_answer: "..."}, ...], one entry per existing answer,
        matching updateDraftAnswer's by-index merge — it is not a sparse
        patch of just the changed ones."""
        return self._request("PATCH", f"/api/application-drafts/{draft_id}", json={"answers": answers})

    def bulk_approve_drafts(self, draft_ids: List[str]) -> dict:
        return self._request("POST", "/api/application-drafts/bulk-approve", json={"ids": draft_ids})

    # ------------------------------------------------------------------
    # Application result (final submit outcome)
    # ------------------------------------------------------------------
    def submit_application_result(self, job_id: str, status: str, error_message: str = "",
                                   debug_run_id: str = "", resume_version_used: str = "") -> dict:
        return self._request(
            "POST",
            "/api/client/application-result",
            json={
                "job_id": job_id,
                "status": status,
                "error_message": error_message,
                "debug_run_id": debug_run_id,
                "resume_version_used": resume_version_used,
            },
        )

    # ------------------------------------------------------------------
    # Debug reports
    # ------------------------------------------------------------------
    def submit_debug_report(self, walker_step: str, error_message: str = "", job_id: Optional[str] = None,
                             debug_run_id: str = "", files: Optional[List[str]] = None) -> dict:
        """files: local file paths (html dump / screenshot / perf log) —
        uploaded as multipart, matching clientRoutes.js's debugUpload (5
        files max, 15MB each by default, html/text/json/png/jpeg only)."""
        data = {"walker_step": walker_step, "error_message": error_message, "debug_run_id": debug_run_id}
        if job_id:
            data["job_id"] = job_id
        file_handles = []
        try:
            multipart = []
            for path in (files or []):
                fh = open(path, "rb")
                file_handles.append(fh)
                multipart.append(("files", (os.path.basename(path), fh)))
            return self._request("POST", "/api/client/debug-report", data=data, files=multipart or None)
        finally:
            for fh in file_handles:
                fh.close()

    # ------------------------------------------------------------------
    # Resume bytes — via the existing authenticated file-proxy route
    # instead of resume_extractor.py's old direct-to-MinIO boto3 shortcut.
    # ------------------------------------------------------------------
    def fetch_resume_bytes(self, resume_url: str) -> bytes:
        """resume_url is Student.resume_url / Profile.resume_url, already
        shaped as <BASE_URL>/api/files/get-file/<documentId>. Extracts the
        id and re-issues the request against this client's own base_url +
        token, so it works regardless of which BASE_URL the stored value
        was generated against (dev vs prod)."""
        document_id = resume_url.rstrip("/").split("/")[-1]
        url = f"{self.base_url}/api/files/get-file/{document_id}"
        resp = self._session.get(url, headers=self._headers(), timeout=DEFAULT_TIMEOUT)
        if not resp.ok:
            try:
                data = resp.json()
            except ValueError:
                data = {}
            message = data.get("message") or data.get("error") or f"HTTP {resp.status_code}"
            raise ApiError(message, resp.status_code, data)
        return resp.content
