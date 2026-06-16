# Local Development Guide

Bring up the full JobsConfirmed stack on your laptop in under 10 minutes. By the end you'll have:

- Backend API on `http://localhost:5000`
- Frontend on `http://localhost:3000`
- Mongo, Redis, MinIO, RabbitMQ running in containers
- A seeded admin user you can log in as
- A demo college pre-populated with branches so the dashboards render real data

> Want only the backend hot-reloading without containers? Skip to **[Path B — Bare-metal dev](#path-b--bare-metal-dev-backend-only)**.

---

## Prerequisites

| Tool | Version | Why |
|---|---|---|
| Docker Desktop / OrbStack / Podman | 24+ | Container runtime + Compose v2 |
| Node.js | 22 LTS | Backend + frontend builds, seed scripts |
| Python | 3.11 | Optional — only if you run scrapers locally |
| `openssl` | any | Generate JWT/AES secrets |

```bash
# Sanity checks
docker --version          # → 24.x or newer
docker compose version    # → v2.20+
node --version            # → v22.x
```

---

## Path A — Full stack via Docker (recommended)

### 1. Clone & configure

```bash
cd ~/code              # wherever you keep projects
git clone <your-fork>  # or `cd jobsconfirmed` if you already have it
cd jobsconfirmed

cp jc_deployment/.env.example jc_deployment/.env
```

Open `jc_deployment/.env` and replace every `CHANGE_ME_*` value. The dev-only minimums:

```env
DOMAIN=jobsconfirmed.local
MONGO_INITDB_ROOT_USERNAME=jc_mongo_root
MONGO_INITDB_ROOT_PASSWORD=devpass                       # any non-empty string
MONGO_URI=mongodb://jc_mongo_root:devpass@mongo:27017/jobsconfirmed?authSource=admin
MONGODB_USER=jc_mongo_root
MONGODB_PW=devpass
RABBITMQ_USER=jc_rabbit
RABBITMQ_PASSWORD=devpass
MINIO_ACCESS_KEY=jc_minio_root
MINIO_SECRET_KEY=devpassdev                              # min 8 chars
JWT_SECRET=$(openssl rand -base64 64)
AES_ENCRYPTION_KEY=$(openssl rand -base64 32)
BASE_URL=http://localhost:5000
FRONTEND_URI=http://localhost:3000
FRONTEND_URI_LOCALHOST=http://localhost:3000
VITE_BACKEND_URI=http://localhost:5000
VITE_VAPID_PUBLIC_KEY=                                   # leave empty for dev
```

> The `openssl` lines above won't expand inside the file — paste the actual output. Run them in your shell and copy/paste the result.

### 2. Boot the stack

```bash
cd jc_deployment

# Build everything (first run: ~5-10 min; layers cache afterwards)
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile dev build

# Start everything in the background
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile dev up -d
```

Watch services come healthy:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml ps
```

All rows should reach `healthy` within 90 seconds. If something is stuck:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml logs --tail=50 <service>
```

### 3. Seed the permission catalog

This is opt-in (under the `seed` profile) so re-boots stay fast:

```bash
docker compose -f docker-compose.yml --profile seed run --rm seed-permissions
```

Expected output:
```
[seed-permissions] inserted 12 baseline permissions.
```

### 4. Seed an admin user + demo college

We use a Node script inside the backend container so you don't need Node installed locally:

```bash
docker compose -f docker-compose.yml exec web-backend \
  env ADMIN_EMAIL=admin@jobsconfirmed.local \
      ADMIN_PASSWORD='Admin@12345' \
      node scripts/seed-admin.js
```

You should see:
```
✓ Created college: Demo Engineering College
✓ Created admin user: admin@jobsconfirmed.local
  ✓ Branch: CSE (Computer Science Engineering)
  ✓ Branch: IT  (Information Technology)
  ...
─── Local-dev login ──────────────────────────────────
  URL:      http://localhost:3000/login
  Email:    admin@jobsconfirmed.local
  Password: Admin@12345
──────────────────────────────────────────────────────
```

The script is idempotent — re-running it resets the password to whatever you pass.

### 5. Log in

1. Open <http://localhost:3000>
2. Click **Login** → enter `admin@jobsconfirmed.local` / `Admin@12345`
3. Solve the captcha (any 6-character string matching what's displayed)
4. Allow location access when prompted (it stores lat/lng on the LoginHistory record)

You should land on `/dashboard`. From there:

- **Administration → Branches** — see the 5 pre-seeded branches
- **Administration → Team Analytics** — engagement, funnel, comparison charts (empty until students log activity)
- **Administration → Manage Team** — invite teammates
- **Alerts** — add a keyword, see how the alert grid renders

### 6. Add a test student (optional)

From the login page click **Register here → Student tab** and fill in:

- College: `Demo Engineering College`
- Experience: any
- Email: `student1@jobsconfirmed.local`
- Password: `Student@12345`
- (any other fields)

The student is created in `pending verification`. Switch back to the admin tab (Verification Requests) and approve them.

---

## Path B — Bare-metal dev (backend only)

If you want to hack on the backend with hot-reload while leaving Docker to host the data stores:

```bash
# 1) Boot just the data tier (still uses compose):
cd jc_deployment
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile dev up -d mongo redis rabbitmq minio

# 2) Seed permissions (one-time)
docker compose --profile seed run --rm seed-permissions

# 3) Configure backend
cd ../jc_backend
cp ../.env.example .env       # repo-root template
$EDITOR .env                  # set MONGO_URI=mongodb://jc_mongo_root:devpass@localhost:27017/jobsconfirmed?authSource=admin

# 4) Install + run
npm install
npm run seed:admin            # seeds Demo college + admin user
npm run dev                   # node --watch server.js, restarts on edits
```

For frontend:

```bash
cd ../jc_frontend
npm install
echo "VITE_BACKEND_URI=http://localhost:5000" > .env
npm run dev                   # vite serves on http://localhost:5173 by default
```

---

## Common operations

### Reset the database

```bash
cd jc_deployment
docker compose down -v        # drops named volumes (mongo, redis, minio, rabbit data)
docker compose up -d
docker compose --profile seed run --rm seed-permissions
docker compose exec web-backend npm run seed:admin
```

### Tail logs

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml logs -f web-backend
docker compose -f docker-compose.yml -f docker-compose.dev.yml logs -f web-app
```

### Open the Mongo shell

```bash
docker compose exec mongo mongosh -u jc_mongo_root -p devpass --authenticationDatabase admin
> use jobsconfirmed
> db.users.find({}, {email:1, role:1}).pretty()
```

### Browse MinIO

<http://localhost:9001> · Access key `jc_minio_root` · Secret `devpassdev`

### Browse RabbitMQ

<http://localhost:15672> · `jc_rabbit` / `devpass`

### Run a scraper

```bash
docker compose run --rm python-worker \
  python -m jc_scripts.core.linkedin.jobs.job_scanner
```

(Will fail without a real LinkedIn cookie or live MongoDB data — but the import path verifies the Python worker container is wired up correctly.)

### Rebuild after backend changes

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml build web-backend
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d web-backend
```

### Rebuild after frontend changes

Frontend is baked at build time (Vite). Any change to `jc_frontend/` needs an image rebuild:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml build web-app
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d web-app
```

For iterative frontend work, use **Path B** above — `npm run dev` gives you HMR.

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `compose: error: invalid mount config` on first up | `init/nginx.conf` missing | Pull the latest commit — it ships under `jc_deployment/init/` |
| `MongoServerError: Authentication failed` from web-backend | `MONGO_URI` user/pass mismatch with `MONGO_INITDB_*` | Both must agree; recreate mongo: `docker compose down -v && docker compose up -d mongo` |
| `web-app` healthcheck failing | nginx inside container 502'ing because backend wasn't healthy yet | First boot can take ~90s; re-check after start_period |
| Login returns "Captcha does not match" repeatedly | You typed the wrong 6 chars | The captcha is canvas-rendered and case-sensitive |
| Browser shows `ERR_CONNECTION_REFUSED` for `localhost:3000` | `dev` profile not active | Use `--profile dev` in your compose command |
| `seed:admin` fails with `MONGO_URI not set` | You ran the script outside the container without exporting env | Run via `docker compose exec` (path A) or source the backend `.env` (path B) |
| MinIO refuses to start with `MINIO_SECRET_KEY too short` | Secret < 8 chars | Use `devpassdev` or longer |
| Backend errors `CORS: origin not allowed` | `FRONTEND_URI` doesn't match the origin you're loading from | Add your origin to `FRONTEND_URI` or `FRONTEND_URI_LOCALHOST` and restart |

---

## What's next

- **Production deploy**: see [`jc_deployment/deployment.md`](jc_deployment/deployment.md) for on-prem setup with real TLS.
- **Security model**: read [`SECURITY.md`](SECURITY.md) before exposing the stack to anyone outside your laptop.
- **Sales kit**: peek at [`docs/sales/pitch-deck.html`](docs/sales/pitch-deck.html) (open in browser) and [`docs/sales/roi-calculator.html`](docs/sales/roi-calculator.html).
- **Architecture**: [`docs/architecture-diagram.md`](docs/architecture-diagram.md) — Mermaid diagrams of the full system.
