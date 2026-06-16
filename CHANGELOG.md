# Changelog

## 1.1.0 — Team dashboards, security hardening, on-prem polish

### Security
- **CRITICAL**: `/api/files/get-file/:id` now requires auth (previously public — resume URLs were enumerable by anyone with a document id).
- **CRITICAL**: `/api/jobs` reads and writes now require auth; writes additionally require `role=admin` and reads paginate.
- Removed hardcoded VAPID keypair and Gmail App Password from `jc_scripts/core/global_helpers/mailers.py`; all secrets now sourced from environment variables. `mailers._ensure_email_creds()` raises a clear error if creds are missing at send time.
- Added `helmet` security headers with strict CSP and HSTS in production.
- Added `express-rate-limit` to `/api/auth`, `/api/files`, `/api/contact-requests` plus a global limiter.
- Added recursive request sanitization that strips MongoDB operator-style keys (`$gt`, `a.b`, etc.) from body/params/query.
- JWT is now also issued as an `httpOnly`+`sameSite: strict` cookie alongside the legacy JSON `token` (clients can migrate without breaking).
- Added account lockout: 8 failed logins → 15-minute lockout.
- Fixed `authMiddleware.js` global-variable leak (`data = ...` without `let`).
- Fixed broken Mongoose schemas: `User.permissions` (was `[{type:String},{default:[]}]`), `Permission.type` (had `enum` inside the value, not the path), now both validate correctly.
- Added `User.team_scope[Branch]`, `User.failedLoginAttempts`, `User.lockedUntil`, `User.lastLoginAt`.
- `getJobs` now supports pagination + filters by source/company/title with a hard max-page-size of 100.
- New `requireRole`/`requirePermission` helper middlewares.
- Tightened body limits (1 MiB JSON), upload MIME allowlist (pdf/doc/docx/jpg/png/webp), per-file size cap (10 MiB default, env-configurable).
- `process.exit(1)` at startup if required env vars (`JWT_SECRET`, `MONGO_URI`) are missing.

### Team dashboards
- New `Branch` model: per-college academic branches (CSE, IT, EE, …). Unique by `(college, code)` and `(college, name)`.
- `Student` model now carries `branch`, `placement_status` (`seeking|interviewing|offered|placed|deferred|not-seeking`), `placement_company`, `placement_role`, `placement_package_lpa`, `placement_date`.
- New `/api/branches` endpoints (list/create/update/delete) with cross-college access checks and `manage_branches` permission gate.
- New `/api/metrics` rollup endpoints:
  - `/:collegeId/summary` — high-level college dashboard cards
  - `/:collegeId/branches/overview?duration=30` — per-branch engagement + placement table
  - `/:collegeId/branches/comparison?metric=logins&duration=30` — daily time series per branch
  - `/:collegeId/placement-funnel?branchId=…` — funnel stages (Registered → Active → Engaged → Outreach → Interviewing → Offered → Placed)
- New frontend components: `BranchManager`, `TeamAnalytics`, `pictorial_components/CollegeSummaryCards`, `BranchOverviewTable`, `PlacementFunnelChart`, `BranchComparisonChart`.
- Redesigned `CollegeAdministration` menu with iconified cards and a new Branches / Team Analytics tile.
- `updateUser` controller now accepts `team_scope` and `isBlocked` in addition to `permissions`, with `forceLogout` flip-flop on every privilege change.

### Documentation & sales kit
- New `docs/sales/pitch-deck.html` (Reveal.js, 15 slides, navy/yellow brand).
- New `docs/sales/one-pager.html` + `.md` (A4-printable + email-forwardable).
- New `docs/sales/roi-calculator.html` (interactive, single-file).
- New `docs/sales/objection-handling.md` and `docs/sales/email-sequences.md`.
- New `docs/architecture-diagram.md` (Mermaid: system, sequence, topology, dependency map, state machine).
- New `SECURITY.md` (this repo) — auth, RBAC, defense-in-depth, secrets, DPDP alignment, hardening checklist.
- New `LOCAL_DEV.md` — end-to-end laptop setup walkthrough.
- New `.env.example` at repo root with every var the stack consumes.

### Frontend polish
- Removed the global `copy/cut/paste/dragstart` blocker in `App.jsx` — hostile to users and trivially bypassed.
- New landing page with hero, problem statement, pipeline, feature grid, pricing, contact band.
- Modern sticky header with mobile hamburger.
- Reusable Toast, Skeleton, EmptyState components under `components/common/`.
- Pricing cards re-enabled and refreshed.

### Deployment
- Hardened `docker-compose.yml`: correct build contexts (parent dir), pinned image tags, healthchecks, init services for TLS bootstrap, MinIO bucket creation, and Mongo permission seed.
- New `Dockerfile.jc-python-worker` for scraper workers; trimmed Python deps (no more TF/Keras/Kivy).
- Node images now base on `node:22-bookworm-slim`, run as non-root.
- Web frontend now served by `nginx:1.27-alpine` (static asset caching, gzip) instead of `serve -s dist`.
- New `nginx` reverse-proxy service terminating TLS + setting security headers.
- New `jc_deployment/backup/{backup,restore}.sh` scripts.
- Compose host-port exposures removed for stateful services in the default profile; added `dev` profile for local development.

## Migration notes (1.0 → 1.1)

1. **Rotate hardcoded secrets** — the previously-committed Gmail App Password (`REMOVED_APP_PASSWORD`) and VAPID keys MUST be considered burned. Generate fresh ones; revoke the old Gmail App Password in your Google account.
2. **Set required env vars** — backend now fails to boot without `JWT_SECRET` and `MONGO_URI`.
3. **Install new deps** — `cd jc_backend && npm install` (adds `helmet`, `express-rate-limit`, `compression`, `express-mongo-sanitize`).
4. **Index ensure** — Mongoose will create the new indexes lazily; run `db.users.reIndex()`, `db.branches.reIndex()` to compact.
5. **Permission catalog** — add `manage_branches` and `view_team_analytics` entries (`jc_deployment/init/seed-permissions.js` handles this on first boot).
6. **Frontend rebuild** — `cd jc_frontend && npm run build`. Image is baked at build time; new build is required for new env vars.
