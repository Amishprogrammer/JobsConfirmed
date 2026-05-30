# JobsConfirmed — Full Project Deployment & Operations Guide

End-to-end documentation covering the entire `jobsconfirmed-main` repository: backend, frontend, automation scripts (LinkedIn, Indeed, InstaHyre), initial seed data, deployment infra, and capacity planning.

---

## 1. Architecture overview

```
                                                       Users
                                                         │
                                                   HTTPS │
                                                         ▼
                              ┌─────────────────────────────────────────────┐
                              │            jc_frontend (Vite/React)         │
                              │  served by web-app container, port 3000     │
                              └─────────────────┬───────────────────────────┘
                                                │ REST/JSON
                                                ▼
                              ┌─────────────────────────────────────────────┐
                              │      jc_backend (Node 22 / Express 5)       │
                              │            web-backend container            │
                              │  /api/auth /api/jobs /api/files /api/...    │
                              └────┬────────────┬────────────┬───────┬──────┘
                                   │            │            │       │
                                   ▼            ▼            ▼       ▼
                               ┌───────┐   ┌─────────┐   ┌──────┐  ┌─────┐
                               │ Mongo │   │  Redis  │   │MinIO │  │SMTP │
                               │       │   │ cache + │   │  S3- │  │Gmail│
                               │ data  │   │ session │   │ like │  │     │
                               └───┬───┘   └─────────┘   └──────┘  └─────┘
                                   ▲
                                   │ writes (scraped data + state)
                                   │
            ┌──────────────────────┴───────────────────────────────────┐
            │                                                          │
            │     jc_scripts (Python 3.11 automation pipeline)         │
            │                                                          │
            │   ┌─────────────────┐      ┌─────────────────────────┐   │
            │   │  Producers      │      │  Consumers              │   │
            │   │  (queuers,      │──▶──▶│ (scanners, messengers)  │   │
            │   │  populators)    │ RMQ  │   selenium / uc Chrome  │   │
            │   └─────────────────┘      └─────────────────────────┘   │
            │              ▲                            ▲              │
            │              │   ┌────────────────┐       │              │
            │              └───│   RabbitMQ     │───────┘              │
            │                  │  scraper_queue │                      │
            │                  │ profiles_queue │                      │
            │                  │ companies_queue│                      │
            │                  │ indeed_scraper_│                      │
            │                  └────────────────┘                      │
            └──────────────────────────────────────────────────────────┘

External targets scraped: linkedin.com, indeed.com, insthyre.com (via VPN).
```

Three tiers, each independently scalable:
- **Web tier** — Express API + React SPA.
- **Data tier** — Mongo (primary), Redis (cache/session), MinIO (file/object), RabbitMQ (queues).
- **Automation tier** — Python workers driving headless Chrome, plus VPN egress for InstaHyre.

---

## 2. Repository layout

```
jobsconfirmed-main/
├── README.md
├── DEPLOYMENT.md                ← this file
│
├── jc_backend/                  Node 22, Express 5 REST API.
│   ├── server.js                Entry point. Mounts /api/* routers and /health.
│   ├── config/                  dbClient.js (mongoose), redisClient.js, storageClient.js (MinIO).
│   ├── middleware/              authMiddleware.js (JWT verify).
│   ├── service/                 emailService.js, uploadService.js.
│   ├── controllers/             20 controllers (auth, jobs, files, students, …).
│   ├── routes/                  19 routers wired in server.js.
│   ├── models/                  24 Mongoose schemas (User, Job, Profile, JobAlert, …).
│   ├── template/                EJS email templates.
│   ├── Readme.md
│   ├── package.json             deps: express, mongoose, redis, @aws-sdk/* (MinIO),
│   │                                  multer, bcrypt, jsonwebtoken, nodemailer,
│   │                                  node-rsa, dotenv.
│   └── package-lock.json
│
├── jc_frontend/                 Vite 7 + React 19 SPA.
│   ├── index.html
│   ├── src/
│   │   ├── main.jsx / App.jsx
│   │   ├── components/          30+ pages/components: Dashboard, Bookmarks,
│   │   │                        Referrals, AddAlerts, AnalyticsDashboard,
│   │   │                        AccountSettings, LinkedInCredentials,
│   │   │                        ManageTeam, HomeEditor (CKEditor), …
│   │   ├── utils/               api helpers, jsencrypt wrapper, push setup.
│   │   ├── assets/
│   │   ├── App.css / index.css
│   ├── vite.config.js
│   ├── eslint.config.js
│   ├── public/
│   ├── README.md
│   └── package.json             deps: react 19, react-router-dom 7, axios,
│                                       bootstrap, react-bootstrap, recharts,
│                                       framer-motion, web-push, jsencrypt,
│                                       @ckeditor/ckeditor5-build-classic, …
│
├── jc_scripts/                  Python 3.11 automation.
│   ├── installer.py             Bootstrap helper.
│   ├── curl_to_python.py        cURL → requests converter (dev tool).
│   ├── requirements.txt         Heavy deps (selenium, uc, pymongo, pika,
│   │                                          spacy, pandas, sklearn,
│   │                                          tensorflow-estimator, kivy, …)
│   ├── cookies/                 Pickled LinkedIn cookies per admin profile.
│   ├── reports/                 CSV/XLSX outputs.
│   └── core/
│       ├── db.py                Mongo connection + helpers (upsert, safe_insert,
│       │                        auto no-auth fallback, health_check, TTL).
│       ├── logger.py            Project-wide logger.
│       ├── rabbitmq.py          Consumer wrapper (heartbeat-safe long-running).
│       ├── global_helpers/
│       │   └── mailers.py       send_email() (SMTP),
│       │                        send_web_push_notification() (VAPID).
│       ├── linkedin/
│       │   ├── helpers/         browser_helpers, humanize_helpers,
│       │   │                    queue_helpers (RabbitPublisher), account_aging,
│       │   │                    cookies_creation, mailer (bulk-job mailer),
│       │   │                    removing_duplicate_from_queue, test_queuer,
│       │   │                    companies_merge_issue.
│       │   ├── company/         company_populate.py  (search → companies queue).
│       │   ├── jobs/            job_scanner.py       (consumes scraper_queue),
│       │   │                    trying_linkedin_api.py.
│       │   └── peoples/         company_scanner.py   (companies_queue),
│       │                        people_scanner.py    (profiles_queue),
│       │                        referral_messenger.py (DB-driven outreach),
│       │                        db_monitor.py        (hourly alert).
│       ├── indeed/
│       │   ├── queue_helpers.py
│       │   ├── request_helpers.py
│       │   └── jobs/
│       │       ├── job_scanner.py       (consumes indeed_scraper_queue).
│       │       ├── keyword_queuer.py    (publishes to indeed_scraper_queue).
│       │       └── screen_toggler.py    (UI fix utility).
│       └── insthyre/
│           ├── helpers/request_helpers.py
│           └── jobs/
│               ├── job_scanner.py       (HTTP scrape; no queue).
│               ├── jobs_status_update.py
│               ├── connect_vpngate.py   (OpenVPN config bootstrap).
│               └── vpn_rotator.py       (rotates VPN endpoints).
│
├── jc_initial_setup/            One-shot seed loaders (Python).
│   ├── country_dataset.py       pycountry + phonenumbers → countries collection.
│   ├── state_dataset.py         States by country.
│   ├── indian_cities_dataset.py Indian city list.
│   ├── student_range.py         Student-range buckets.
│   └── whole_world_college_data.py College dataset (very large; takes hours).
│
└── jc_deployment/
    ├── docker-compose.yml       Stack: redis, rabbitmq, mongo, minio,
    │                                    web-backend, web-app.
    ├── Dockerfile.jc-web-backend
    ├── Dockerfile.jc-web-app
    ├── Dockerfile.mongo         Custom image: v8.0 + utilities + restored dump.
    ├── deployment.md            Build / restore notes.
    └── local-dev/               NOT for production. Mac-laptop helpers with
                                 hardcoded user paths + account-pinned env.
                                 See `local-dev/README.md`. Prod cron belongs in
                                 `/etc/cron.d/jobsconfirmed` (§8.3).
```

---

## 3. jc_backend — REST API

### 3.1 Stack
- Node 22.19, Express 5, Mongoose 8, redis-client 5.
- MinIO via `@aws-sdk/client-s3` + `s3-request-presigner` (presigned URLs for uploads/downloads).
- Auth: JWT (`jsonwebtoken`) + bcrypt; encryption layer with `node-rsa`.
- Mail: `nodemailer` over Gmail App Passwords.
- File uploads: `multer` (memory) → MinIO bucket.

### 3.2 Route map (all `/api/*`)
```
/api/auth                       login, signup, refresh, otp, password reset
/api/users                      profile CRUD, role
/api/permissions                role/permission management
/api/keys                       client keys (RSA pubkey exchange)
/api/colleges                   college admin (CRUD, content)
/api/students                   student records
/api/student-ranges             student-range buckets
/api/professional-levels        professional level taxonomy
/api/locations                  countries/states/cities
/api/keywords                   keyword list + subscriptions
/api/jobs                       jobs CRUD + search
/api/job-alerts                 alert rules per user/keyword
/api/relations                  KeywordCollegeRelation mgmt
/api/viewed-jobs                user view history
/api/bookmarks                  saved jobs
/api/companies                  company directory
/api/metrics                    analytics endpoints
/api/files                      resume/upload endpoints (presigned)
/api/contact-requests           "contact me" submissions
/api/subscribe-for-notifications web push subscription store
/health                         liveness probe (200 OK)
```

### 3.3 Mongoose models (jc_backend/models)
`User`, `LoginHistory`, `Permission`, `College`, `CollegeHomeContent`, `Student`, `StudentRange`, `ProfessionalLevel`, `Country`, `State`, `City`, `Company`, `Job`, `JobAlert`, `JobClick`, `Keyword`, `KeywordCollegeRelation`, `Bookmark`, `Profile`, `ProfileClick`, `ContactRequest`, `LinkedInCreds`, `PushSubscription`, `Document`.

The Python scripts share several of these via direct Mongo writes (e.g. `Profile`, `Company`, `Job`). Schema drift between Node Mongoose definitions and Python writers is a real risk — keep both in sync when changing shape.

### 3.4 Backend env vars (read in `server.js` + `config/*`)
```
MONGO_URI               mongodb://user:pass@host:27017/jobsconfirmed?authSource=admin
REDIS_HOST              redis
REDIS_PORT              6379
APPLICATION_PORT        5000
JWT_SECRET              long random
FRONTEND_URI            https://app.example.com
FRONTEND_URI_LOCALHOST  http://localhost:3000
UPDATES_EMAIL_USER      noreply@…
UPDATES_EMAIL_APP_PASS  Gmail app password
HELP_EMAIL_USER         help@…
HELP_EMAIL_APP_PASS     Gmail app password
MINIO_ACCESS_KEY
MINIO_SECRET_KEY
MINIO_ENDPOINT          http://minio:9000
MINIO_BUCKET_NAME       jobsconfirmed
BASE_URL                https://api.example.com
AES_ENCRYPTION_KEY      base64
```

### 3.5 Build & run
```bash
# local
cd jc_backend
npm install
node server.js

# container
docker build -t jc-web-backend:${BUILD_VERSION} -f jc_deployment/Dockerfile.jc-web-backend .
docker compose up -d web-backend
```

---

## 4. jc_frontend — SPA

### 4.1 Stack
- React 19, react-router-dom 7, Vite 7, Bootstrap 5 + react-bootstrap, Framer Motion.
- Charts: `recharts`. Editor: `@ckeditor/ckeditor5-build-classic`. Push: `web-push`. Crypto: `jsencrypt` for RSA pubkey exchange with backend.

### 4.2 Components (under `src/components/`)
Auth: `AuthTabs`, `AccountVerification`, `ChangePassword`, `ProtectedRoute`, `NoPermission`, `CaptchaCanvas`.
Dashboards: `Dashboard`, `AnalyticsDashboard`, `AlertsMetricCard`.
Alerts: `AddAlerts`, `DisplayAlerts`, `AlertsFilter`.
Keywords: `KeywordSubscription`, `DisplayKeywords`.
Other features: `Bookmarks`, `Referrals`, `LinkedInCredentials`, `ManageTeam`, `CollegeAdministration`, `HomeEditor` (CKEditor wrapper), `PricingCards`, `Contact`, `About`, `HomePage`, `AccountSettings`, `Footer`, `Header`, `InternalFooter`, `InternalHeader`, `NotFound`.

### 4.3 Environment (build-time, injected into Vite)
Environment is baked at `vite build`. Backend URL etc. come from `import.meta.env.VITE_*`. The compose file copies `.env` into the image during build (see `jc_deployment/deployment.md`).

### 4.4 Build & run
```bash
cd jc_frontend
npm install
npm run dev          # http://localhost:5173 in dev
npm run build        # static bundle in dist/
npm run preview      # serve dist/ locally

# container
docker build -t jc-web-app:${BUILD_VERSION} -f jc_deployment/Dockerfile.jc-web-app .
docker compose up -d web-app
```

---

## 5. jc_scripts — automation pipeline

### 5.1 Producers (publish to RabbitMQ)

| Module | Publishes to | Trigger |
|---|---|---|
| `jc_scripts.core.linkedin.helpers.test_queuer` | `scraper_queue` | Reads `keywords` collection, enqueues one msg per keyword. Run by cron. |
| `jc_scripts.core.linkedin.company.company_populate` | `companies_queue` | LinkedIn company-search walk (a-z combos). Cron. |
| `jc_scripts.core.indeed.jobs.keyword_queuer` | `indeed_scraper_queue` | Indeed keyword sweep. Cron. |

### 5.2 Consumers (long-running)

| Process / queue | Module | Notes |
|---|---|---|
| `scraper_queue` → LinkedIn job scanner | `jc_scripts.core.linkedin.jobs.job_scanner` | Headless Chrome. One admin profile per consumer. |
| `companies_queue` → LinkedIn company scanner | `jc_scripts.core.linkedin.peoples.company_scanner` | Extracts profile URLs from company page; publishes to `profiles_queue`. |
| `profiles_queue` → LinkedIn people scanner | `jc_scripts.core.linkedin.peoples.people_scanner` | Visits each profile, scans for resume/contact keywords, writes `profiles.resume_found`. |
| `indeed_scraper_queue` → Indeed job scanner | `jc_scripts.core.indeed.jobs.job_scanner` | HTTP scrape (no browser). |

### 5.3 DB-driven (no RabbitMQ — query Mongo each invocation)

| Module | Purpose |
|---|---|
| `jc_scripts.core.linkedin.peoples.referral_messenger` | Iterates `profiles` where `resume_found:true` AND cooldown elapsed. Default mode (`--mode cascade`) per profile: **Connect → Follow → Message + resume**. Two single-purpose modes split the work for separate runs: `--mode connect-follow` only sends Connect/Follow and never messages; `--mode message` only delivers Message+PDF to already-connected 1st-degree profiles. Tracking fields: `referral_messaged`, `referral_channel`, `referral_connect_sent[_at]`, `referral_followed[_at]`. Flags: `--dry-run`, `--debug` (per-step HTML/screenshot/perf-log snapshots under `debug/run_<ts>/`), `--retry-pending` (only previously connected/followed), `--only-url <linkedin-profile-url>` (single-target operational override that bypasses the query). 3-day per-action cooldown. Run claims account atomically via `admin_profiles.status` — refuses to start if another consumer holds it; releases on exit. |
| `jc_scripts.core.linkedin.peoples.db_monitor` | Polls `profiles` count of `resume_found:true` hourly. Emails when delta ≥ 100. |
| `jc_scripts.core.insthyre.jobs.job_scanner` | HTTP scrape (no browser). |
| `jc_scripts.core.insthyre.jobs.jobs_status_update` | Polls InstaHyre per-job status. |

### 5.4 Helpers / utilities (one-shot or periodic)

| Module | Purpose | Cadence |
|---|---|---|
| `linkedin.helpers.cookies_creation` | Walks admin LinkedIn accounts, generates cookie pickles. | Manual after adding account. |
| `linkedin.helpers.account_aging` | Likes/follows from each admin account to keep them looking human. | Weekly. |
| `linkedin.helpers.removing_duplicate_from_queue` | Drains + dedups `companies_queue`. | Daily safety. |
| `linkedin.helpers.companies_merge_issue` | Merges duplicate companies (Mongo cleanup). | Ad-hoc. |
| `insthyre.jobs.vpn_rotator` | Rotates OpenVPN endpoints from a config pool. | Continuous on InstaHyre host. |
| `insthyre.jobs.connect_vpngate` | Fetches VPN Gate configs into local pool. | Before vpn_rotator. |

### 5.5 Admin-profile lock + rate-safety semantics
All LinkedIn consumers (`job_scanner`, `company_scanner`, `people_scanner`) and
the DB-driven `referral_messenger` share the `admin_profiles` collection as a
mutex:

- **Atomic claim** — `get_available_admin_profile` (and `referral_messenger.run`)
  use a single `find_one_and_update({profile, status:{$ne:"INACTIVE"}}, {$set:{status:"INACTIVE",...}})`
  call. Only one claimant per profile per moment; other concurrent grabbers
  return `None` and back off.
- **Hold for full work unit** — `mark_profile_as_used` no longer flips status
  back to `ACTIVE` while the browser is busy. The lock is released only in the
  consumer callback's `finally` block (or on process exit).
- **Pinning** — set `JC_ADMIN_PROFILE=<id>` to lock every consumer in this
  process to a single profile (default: round-robin pick of the
  least-recently-used profile with status `ACTIVE`).

`people_scanner` additionally enforces a per-day cap (`consumer_state.daily_limit`)
sampled from `random.randint(40, 60)` at reset. The reset itself is gated by
`last_reset_date` so a single day's burst can't auto-clear and roll the counter
back to zero (the previous behavior pushed actual usage past LinkedIn's safe
band; see §13.3). On limit-hit, the consumer sleeps 1 h and NACK's the message
rather than busy-looping.

Email volume from automation is muted on success: `company_scanner` and
`people_scanner` only send alert emails on FAILURE. The per-message
"Account In Use" notification in `company_scanner` has been removed.

### 5.6 InstaHyre VPN requirement
The InstaHyre target geo-blocks. The included `vpn_rotator.py` runs OpenVPN against configs in `CONFIG_DIR` (Windows hardcoded path today — change for Mac/Linux) and rotates every N minutes. Requires:
- `openvpn` binary in PATH.
- Privileged process or sudo for tun device.
- Outbound 443/UDP to VPN gateways.
- Pool of OVPN configs (free pool via `connect_vpngate.py`; commercial preferred for stability).

### 5.7 Python deps (jc_scripts/requirements.txt highlights)
`selenium==4.30`, `undetected-chromedriver==3.5.5`, `pymongo==4.13`, `pika==1.3.2`, `pandas`, `pdfplumber`, `PyPDF2`, `python-docx`, `Pillow`, `openpyxl`, `psutil`, `phonenumbers`, `pycountry`, `pytz`, `cryptography`, `redis`, `requests`, `selenium-wire` (optional HAR), spaCy (entity parsing), and many heavyweight DS libs not strictly required by the runtime (TensorFlow/Keras/Kivy/etc — consider trimming `requirements.txt` in a future cleanup).

### 5.8 Python env vars
```
MONGODB_URI=mongodb://mongo:27017
MONGODB_USER=                          # leave blank for no-auth local dev
MONGODB_PW=
RABBITMQ_HOST=rabbitmq
RABBITMQ_PORT=5672
ENVIRONMENT=PRODUCTION                 # or TEST (uses provakil_test{prefix} vhost)
TESTING_PREFIX=
JC_ADMIN_PROFILE=                      # optional: pin all consumers to a single
                                       # admin_profiles.profile id (e.g. "20").
                                       # Bypasses round-robin selection while
                                       # still honoring the atomic claim lock.
```

Currently hardcoded — migrate to env before prod:
- `jc_scripts/core/global_helpers/mailers.py` (`APP_PASSWORD`, `VAPID_*`).
- `jc_scripts/core/linkedin/peoples/people_scanner.py` `ADMIN_EMAIL`.
- `jc_scripts/core/linkedin/peoples/db_monitor.py` recipient list.
- `jc_scripts/core/linkedin/helpers/cookies_creation.py` `LOGIN_ACCOUNTS` plaintext list.
- `jc_scripts/core/insthyre/jobs/vpn_rotator.py` Windows `CONFIG_DIR`.

---

## 6. jc_initial_setup — seed data loaders

Run **once** at first deployment (or after wiping Mongo). All scripts use `safe_insert` so re-runs are idempotent.

```bash
source /opt/jc-venv/bin/activate
python3.11 jc_initial_setup/country_dataset.py            # ~2 minutes
python3.11 jc_initial_setup/state_dataset.py              # ~2 minutes
python3.11 jc_initial_setup/indian_cities_dataset.py      # ~1 minute
python3.11 jc_initial_setup/student_range.py              # seconds
python3.11 jc_initial_setup/whole_world_college_data.py   # multi-hour; rate-limited
```

Network access needed (pycountry/phonenumbers are local libs, but the college loader fetches remote data).

---

## 7. jc_deployment — containers

`docker-compose.yml` services:
- `redis` (port 6379, image redis:8.2.2)
- `rabbitmq` (5672 + 15672 mgmt UI, image rabbitmq:4.2-management)
- `mongo` (27017, custom image with dump restored on first boot)
- `minio` (9000 + 9001 UI)
- `web-backend` (5000, built from `Dockerfile.jc-web-backend`)
- `web-app` (3000, built from `Dockerfile.jc-web-app`)

All on `jc_net` bridge. Each has a named volume for durability.

```bash
# top-level (NOT inside jc_deployment) — build context requires sibling dirs
docker build -t jc-web-backend:${BUILD_VERSION} -f jc_deployment/Dockerfile.jc-web-backend .
docker build -t jc-web-app:${BUILD_VERSION}    -f jc_deployment/Dockerfile.jc-web-app    .

cd jc_deployment
docker compose --env-file ../.env up -d
```

MinIO bucket bootstrap (one-time):
```bash
docker exec -it jc-minio sh -c \
 "mc alias set jc http://localhost:9000 $MINIO_ACCESS_KEY $MINIO_SECRET_KEY && \
  mc mb jc/jobsconfirmed && \
  mc anonymous set none jc/jobsconfirmed"
```

The compose file does NOT include the Python automation. Run those on dedicated worker hosts (see §8).

---

## 8. Cron + service topology (recommended)

### 8.1 Compose-managed (always on)
| Service | Host | Restart policy |
|---|---|---|
| redis, rabbitmq, mongo, minio, web-backend, web-app | App server | `restart: always` |

### 8.2 systemd units (long-running Python consumers)
One unit per consumer. Place on dedicated **worker hosts** with Chrome installed.

```ini
# /etc/systemd/system/jc-people-scanner.service
[Unit]
Description=JC LinkedIn people scanner
After=network-online.target

[Service]
Type=simple
User=jcuser
WorkingDirectory=/opt/jobsconfirmed
EnvironmentFile=/etc/jobsconfirmed/scripts.env
ExecStart=/opt/jc-venv/bin/python -m jc_scripts.core.linkedin.peoples.people_scanner
Restart=always
RestartSec=30

[Install]
WantedBy=multi-user.target
```

Replicate for: `linkedin.peoples.company_scanner`, `linkedin.jobs.job_scanner`, `indeed.jobs.job_scanner`, `linkedin.peoples.db_monitor`, `insthyre.jobs.vpn_rotator` (runs alongside insthyre scanner).

### 8.3 Cron (scheduled producers + housekeeping)
```cron
# /etc/cron.d/jobsconfirmed

# Hourly: top up companies queue if empty
0 * * * *  jcuser cd /opt/jobsconfirmed && /opt/jc-venv/bin/python -m jc_scripts.core.linkedin.company.company_populate >>/var/log/jc/company_populate.log 2>&1

# Every 4h: enqueue keyword sweeps for LinkedIn jobs
0 */4 * * * jcuser cd /opt/jobsconfirmed && /opt/jc-venv/bin/python -m jc_scripts.core.linkedin.helpers.test_queuer >>/var/log/jc/test_queuer.log 2>&1

# Every 6h: enqueue Indeed sweeps
0 */6 * * * jcuser cd /opt/jobsconfirmed && /opt/jc-venv/bin/python -m jc_scripts.core.indeed.jobs.keyword_queuer >>/var/log/jc/indeed_queuer.log 2>&1

# Referral messenger — two-mode schedule (Mon-Fri only).
# Connect/Follow batch first; message-only batch 2 h later so the same account
# isn't doing back-to-back actions. Keep --limit low (≤10) per safety bands.
0 12 * * 1-5 jcuser cd /opt/jobsconfirmed && /opt/jc-venv/bin/python -m jc_scripts.core.linkedin.peoples.referral_messenger --profile 19 --limit 8 --headless --mode connect-follow >>/var/log/jc/messenger_connect.log 2>&1
0 14 * * 1-5 jcuser cd /opt/jobsconfirmed && /opt/jc-venv/bin/python -m jc_scripts.core.linkedin.peoples.referral_messenger --profile 19 --limit 8 --headless --mode message --resume /etc/jobsconfirmed/resume.pdf >>/var/log/jc/messenger_message.log 2>&1

# Weekly: account aging
0 3 * * 0 jcuser cd /opt/jobsconfirmed && /opt/jc-venv/bin/python -m jc_scripts.core.linkedin.helpers.account_aging >>/var/log/jc/aging.log 2>&1

# Daily: queue dedup, log rotation, debug snapshot cleanup
0 4 * * * jcuser cd /opt/jobsconfirmed && /opt/jc-venv/bin/python -m jc_scripts.core.linkedin.helpers.removing_duplicate_from_queue >>/var/log/jc/dedup.log 2>&1
30 4 * * * jcuser find /opt/jobsconfirmed/debug -type d -mtime +7 -exec rm -rf {} +
35 4 * * * jcuser find /opt/jobsconfirmed/snapshots -type f -mtime +14 -delete

# Nightly: mongodump
0 2 * * * root /usr/bin/mongodump --uri="$MONGO_URI" --out=/backups/mongo/$(date +%F)
```

### 8.4 RabbitMQ admin tasks (one-time)
- Create a DLX (`dead-letter-exchange`) so poison messages don't loop forever.
- Set per-queue TTL on retry queue (e.g. 5 min) to gate redeliveries.
- Create a dedicated user (not `guest`) and grant only required vhosts.

---

## 9. Environment matrix

Single `.env` at repo root used by docker-compose. Worker hosts use `/etc/jobsconfirmed/scripts.env` for the Python side.

| Variable | Used by | Notes |
|---|---|---|
| `BUILD_VERSION` | compose | image tag |
| `MONGO_URI` | backend | full mongodb URI |
| `MONGO_INITDB_ROOT_USERNAME` / `_PASSWORD` | mongo container | bootstrap root |
| `RABBITMQ_USER` / `RABBITMQ_PASSWORD` | rabbitmq container, scripts | |
| `REDIS_HOST` / `REDIS_PORT` | backend | |
| `APPLICATION_PORT` | backend | container internal |
| `JWT_SECRET` | backend | min 64 chars |
| `FRONTEND_URI` / `_LOCALHOST` | backend CORS | |
| `BASE_URL` | backend | for outbound URLs |
| `UPDATES_EMAIL_USER` / `_APP_PASS` | backend | Gmail App Password |
| `HELP_EMAIL_USER` / `_APP_PASS` | backend | Gmail App Password |
| `MINIO_ACCESS_KEY` / `_SECRET_KEY` / `_ENDPOINT` / `_BUCKET_NAME` | backend, minio | |
| `AES_ENCRYPTION_KEY` | backend | base64-encoded |
| `MONGODB_URI` / `MONGODB_USER` / `MONGODB_PW` | scripts | optional auth |
| `RABBITMQ_HOST` / `RABBITMQ_PORT` | scripts | |
| `ENVIRONMENT` / `TESTING_PREFIX` | scripts | TEST switches RMQ vhost |

---

## 10. Mongo collections & indexes

Created by the backend (Mongoose) and Python writers. Add these indexes after first import:

```js
// People & outreach
db.profiles.createIndex({link: 1}, {unique: true})
db.profiles.createIndex({resume_found: 1, referral_messaged: 1})
db.profiles.createIndex({referral_followed_at: 1})
db.profiles.createIndex({referral_connect_sent_at: 1})

// Admin accounts
db.admin_profiles.createIndex({profile: 1}, {unique: true})
db.admin_profiles.createIndex({status: 1, last_used: 1, usage_type: 1})

// Companies / jobs
db.companies.createIndex({company_link: 1}, {unique: true})
db.jobs.createIndex({job_link: 1}, {unique: true})
db.jobalerts.createIndex({keyword: 1, job: 1, experience: 1, ease: 1}, {unique: true})

// Users / auth
db.users.createIndex({email: 1}, {unique: true})

// TTL on operational logs
db.consumer_logs.createIndex({createdAt: 1}, {expireAfterSeconds: 2592000})  // 30 days
db.loginhistories.createIndex({createdAt: 1}, {expireAfterSeconds: 7776000}) // 90 days
```

---

## 11. Host-level requirements

| Component | Requirement |
|---|---|
| Container hosts | Linux x86_64. Docker 24+ / docker compose v2. |
| Worker hosts (Python + Selenium) | Linux or macOS. Chrome / Chromium binary. `python3.11`. OpenVPN for InstaHyre. |
| Build host | Node 22.19, npm 10+, Python 3.11, Docker. |
| Outbound network | linkedin.com, indeed.com, insthyre.com, static.licdn.com, googlechromelabs.github.io (chromedriver), SMTP server, VPN gateways. |
| Inbound (web) | 80/443 to nginx → web-app (3000) / web-backend (5000). |
| Persistent volumes | mongo, rabbitmq, redis, minio, jc_scripts/cookies/. |
| `chromedriver` | Downloaded automatically by `undetected_chromedriver` on first run. |
| LinkedIn admin accounts | Multiple, warmed. Each tied to a cookie pickle + admin_profiles document. |

---

## 12. Bootstrap a fresh environment

```bash
# 0. Clone + populate .env at the repo root.
cp .env.example .env
$EDITOR .env

# 1. Bring up data infra
cd jc_deployment
docker compose --env-file ../.env up -d redis rabbitmq mongo minio

# 2. MinIO bucket
docker exec -it jc-minio sh -c "mc alias set jc http://localhost:9000 \$MINIO_ROOT_USER \$MINIO_ROOT_PASSWORD && mc mb jc/jobsconfirmed && mc anonymous set none jc/jobsconfirmed"

# 3. Mongo seeds
cd ..
python3.11 -m venv /opt/jc-venv
source /opt/jc-venv/bin/activate
pip install -r jc_scripts/requirements.txt
python3.11 jc_initial_setup/country_dataset.py
python3.11 jc_initial_setup/state_dataset.py
python3.11 jc_initial_setup/indian_cities_dataset.py
python3.11 jc_initial_setup/student_range.py
python3.11 jc_initial_setup/whole_world_college_data.py   # long; can defer

# 4. Mongo indexes (apply file from §10).
mongosh "$MONGO_URI" /opt/jobsconfirmed/scripts/indexes.js

# 5. Backend + frontend images
docker build -t jc-web-backend:${BUILD_VERSION} -f jc_deployment/Dockerfile.jc-web-backend .
docker build -t jc-web-app:${BUILD_VERSION}    -f jc_deployment/Dockerfile.jc-web-app    .
cd jc_deployment && docker compose --env-file ../.env up -d web-backend web-app

# 6. Worker hosts: LinkedIn cookies + systemd units
python3.11 -m jc_scripts.core.linkedin.helpers.cookies_creation   # once per account
sudo systemctl enable --now jc-people-scanner jc-company-scanner jc-job-scanner jc-db-monitor

# 7. Cron entries (§8.3).
sudo cp ops/cron/jobsconfirmed /etc/cron.d/

# 8. nginx / Caddy in front of web-app:3000 and web-backend:5000.
```

---

## 13. Capacity planning

### 13.1 Workload model
Each "candidate" = one LinkedIn profile that flows through three stages:
1. **Discovery** — company_scanner pulls profile URLs from company pages.
2. **Inspection** — people_scanner visits each profile (~15–25 s) and decides `resume_found`.
3. **Outreach** — referral_messenger acts on candidates with `resume_found:true` (connect / follow / message + resume).

Indeed + InstaHyre are independent pipelines and add separate but smaller load.

### 13.2 Per-action timing (measured)
| Action | Time | Notes |
|---|---|---|
| Profile fetch + DOM scan | 15–25 s | `humanize_helpers.human_sleep` enforced |
| Connect (Mongo + LinkedIn click) | 25–45 s | includes modal wait |
| Follow | 20–30 s | single click |
| Message + resume upload | 40–60 s | LinkedIn upload is the slow part |
| Indeed job page scrape | 3–7 s | HTTP only |
| InstaHyre job + VPN switch | 5–15 s | VPN switch every ~15 min |

### 13.3 LinkedIn account safety bands (empirical)
- ≤ 100–150 profile views / day / account
- ≤ 20–25 connect invites / day / account (free tier weekly cap ~100)
- Account warm-up: 3–5 days of `account_aging` before pushing volume

The consumer code enforces a soft cap of `random.randint(40, 60)` profile views
per account per day in `people_scanner.consumer_state.daily_limit`. Daily reset
only fires once `last_reset_date` rolls past the previous calendar day (older
behavior auto-cleared on every hit and pushed measured traffic past the upper
band; see §5.5). The recommended messenger cron (§8.3) is `--limit 8` per mode,
which keeps daily invites + messages well under the bands above.

### 13.4 Scenario A — 3,000 profiles processed / month
~100 profiles/day end-to-end. Single-host deployment is fine.

| Resource | Spec |
|---|---|
| App server (compose stack) | 4 vCPU / 8 GB / 100 GB SSD |
| Worker host (Selenium + Python) | shared with app server (or split if RAM tight) |
| LinkedIn admin accounts | 2–3 |
| Outbound IPs | 1 |
| Egress bandwidth | 30–50 GB/month |
| Mongo data | < 1 GB |
| MinIO | 50 GB allocated |

**Suggested single VM:** 4 vCPU / 8 GB / 100 GB SSD (Hetzner CCX13 ~€18/mo, DO s-4vcpu-8gb ~$48/mo, AWS t3.xlarge on-demand ~$120/mo).

### 13.5 Scenario B — 15,000 profiles processed / month
~500 profiles/day end-to-end. Selenium throughput is the binding constraint. Split tiers.

| Role | Spec | Count |
|---|---|---|
| App server (web-backend + web-app + nginx) | 2 vCPU / 4 GB / 40 GB | 1 |
| Mongo | 4 vCPU / 8 GB / 200 GB SSD | 1 |
| RabbitMQ + Redis (co-host) | 2 vCPU / 4 GB / 40 GB | 1 |
| MinIO | 2 vCPU / 4 GB / 500 GB SSD | 1 |
| Selenium worker (LinkedIn) | 8 vCPU / 16 GB / 100 GB SSD | 2 |
| InstaHyre worker (VPN + scraper) | 2 vCPU / 4 GB / 40 GB | 1 |

Total: **6 VMs, ~22 vCPU, ~44 GB RAM, ~920 GB SSD**.

| Resource | Detail |
|---|---|
| LinkedIn admin accounts | 8–10 (warmed gradually) |
| Outbound IPs | 2+ distinct /24 for selenium hosts |
| Egress bandwidth | 150–250 GB/month |
| OpenVPN endpoints | rotating pool for InstaHyre (separate from LinkedIn hosts) |

**Indicative cloud cost (AWS on-demand list):** 2× c6i.2xlarge + 1× m6i.large + 2× t3.medium + 1× m6i.large ≈ **$420–560/month**. Reserved/spot drops it materially.

### 13.6 Real-world bottlenecks (not solvable with more CPU)
1. **LinkedIn rate limits per account** — adding workers without adding warmed admin accounts wastes spend.
2. **Account warm-up** — needs calendar days of `account_aging`, not parallel CPU.
3. **Captcha / phone challenges** — manual intervention, plan ~10 % of accounts/month.
4. **PDF upload latency** to LinkedIn — ~5 s per file, not parallelizable in one session.
5. **IP reputation** — same /24 hosting 4+ workers usually degrades, not improves, throughput. Pre-warm new IPs.
6. **VPN stability for InstaHyre** — free VPNGate endpoints disconnect frequently; consider paid commercial VPN.

### 13.7 Storage growth estimates
| Item | Per profile | 3k/mo | 15k/mo |
|---|---|---|---|
| `profiles` doc | ~4 KB | 12 MB | 60 MB |
| `consumer_logs` (per action × 30-day TTL) | ~1 KB × 5 | 15 MB | 75 MB |
| Resumes (assume 30% upload) | ~300 KB | 270 MB | 1.4 GB |
| `debug/run_*` if `--debug` enabled (per profile/run) | ~5 MB | varies | varies |

Set up `find -mtime +N -delete` for debug/snapshots; otherwise they balloon fast.

---

## 14. Operational extras

- **Cookies** — `jc_scripts/cookies/linkedin_cookies{N}.pkl` is per admin profile. Persist as a volume.
- **Debug artifacts** — `debug/run_<ts>/` with HTML/screenshot/perf/console logs when `--debug`. Rotate.
- **Snapshots** — `snapshots/<flow>/error_<ts>.png` from `save_screenshot_on_error`. Rotate.
- **Reports** — `jc_scripts/reports/` for CSV/XLSX outputs.
- **Email deliverability** — Gmail App Passwords work at low volume; move to Postmark / SES at scale.
- **Backups** — `mongodump` nightly + `mc mirror` for MinIO to a remote bucket.
- **Logging** — capture stdout/stderr per consumer to `/var/log/jc/*.log` + `logrotate` (size 100M keep 7).
- **Monitoring** — scrape RabbitMQ via `get_status_of_queue` or `/api/queues` (management plugin). Push to Prometheus / Grafana. Mongo health via `mongo_health_check` (helper in `db.py`).
- **Alerting** — `db_monitor.py` emails ops when `resume_found` count jumps. Recipient list is hardcoded today.
- **DLX policy** — RabbitMQ should be configured with a dead-letter exchange + retry queue with TTL so poison messages don't infinite-loop.
- **VPN auth** — InstaHyre VPN configs need to live somewhere with proper permissions (root-only readable on the worker host).
- **TLS** — front the web tier with Caddy or nginx + certbot. Backend assumes presence of `BASE_URL` as HTTPS.

---

## 15. Build / release flow

1. PR merged → CI builds `jc-web-backend:<sha>` + `jc-web-app:<sha>` images and pushes to registry.
2. Promote: set `BUILD_VERSION=<sha>` in the deploy host's `.env`.
3. `docker compose --env-file .env pull && docker compose up -d web-backend web-app`.
4. Python scripts have no images today; deployed via `git pull && systemctl restart jc-*` on each worker host. Wrap in an Ansible playbook for parity across hosts.

---

## 16. Command cheatsheet

```bash
# Health
curl -s http://localhost:5000/health
docker compose ps
mongosh --eval 'db.runCommand({ping:1})'

# RabbitMQ queue depths
curl -s -u $RABBITMQ_USER:$RABBITMQ_PASSWORD http://localhost:15672/api/queues | \
  jq '.[] | {name, messages, consumers}'

# Referral messenger
python3.11 -m jc_scripts.core.linkedin.peoples.referral_messenger --dry-run --limit 50
python3.11 -m jc_scripts.core.linkedin.peoples.referral_messenger --limit 20 --profile 19 --debug
python3.11 -m jc_scripts.core.linkedin.peoples.referral_messenger --retry-pending --limit 50

# Mongo aggregates
mongosh --eval 'db.profiles.countDocuments({resume_found:true, referral_messaged:{$ne:true}})'
mongosh --eval 'db.profiles.aggregate([{$match:{resume_found:true}},{$group:{_id:"$referral_channel", n:{$sum:1}}}]).toArray()'

# Queue dedup
python3.11 -m jc_scripts.core.linkedin.helpers.removing_duplicate_from_queue

# VPN rotator (InstaHyre worker)
python3.11 -m jc_scripts.core.insthyre.jobs.vpn_rotator

# Run only the consumers stack on a worker host
sudo systemctl restart jc-people-scanner jc-company-scanner jc-job-scanner jc-db-monitor
```

---

## 17. Known gaps / follow-ups

- **Secrets in source** — `cookies_creation.py`, `mailers.py`, `db.py` fall back to hardcoded creds. Migrate to env / vault.
- **Schema drift risk** — Python writers and Node Mongoose models share collections (`Profile`, `Company`, `Job`). Coordinate field additions.
- **Heavy unused deps** — `jc_scripts/requirements.txt` pulls in TensorFlow/Keras/Kivy and a long tail of ML libs that aren't imported by any runtime code path. Trim before building Docker images for workers.
- **VPN configs** are Windows path hardcoded in `vpn_rotator.py:8`.
- **`account_aging.fetch_login_profiles()`** still hardcodes `"profile": '19'` — parameterize before scheduling.
- **No DLX** on RabbitMQ — add one before scaling.
- **`db_monitor.py`** recipients are hardcoded.
- **`consumer_logs`** grows unbounded without the §10 TTL index.
- **`jc_frontend`** `.env` baked at build time; rebuild required to change backend URL.
