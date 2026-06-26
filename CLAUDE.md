# JobsConfirmed — project guide

Placement/recruitment SaaS: scrapes jobs + LinkedIn profiles, surfaces keyword alerts to
students, emails digests, tracks engagement for college admins.

## Stack & layout

| Tier | Path | Runtime | Port |
|---|---|---|---|
| Backend API | `jc_backend/` | Node 22, Express 5, Mongoose | `:5000` |
| Frontend | `jc_frontend/` | React 19 + Vite | dev `:5173`, docker `:3000` |
| Scrapers / jobs | `jc_scripts/` | Python 3.11 | — |
| Deployment | `jc_deployment/` | Docker compose, crons, supervisors | — |

Data tier: **MongoDB** `localhost:27017` db=`jobsconfirmed` · **RabbitMQ** `localhost:5672`
· **Redis** · **MinIO/S3**. Docs: `LOCAL_DEV.md`, `DEPLOYMENT.md`, `SECURITY.md`, `PRODUCT.md`.

## Running Python scripts — non-negotiable

Always `.venv` python, repo root on `PYTHONPATH`, invoked as a module:

```bash
cd /Users/amishsingh/jobsconfirmed && PYTHONPATH=/Users/amishsingh/jobsconfirmed \
  .venv/bin/python -m jc_scripts.core.<pkg>.<module> [args]
```

- `.venv/bin/python` has `curl_cffi` / `ddddocr` / `openpyxl` / `undetected-chromedriver`. System
  `python3.11` does **not** — only the legacy acct-20 messenger crons use it.
- Scripts needing creds/email must source backend env first:
  `set -a && . jc_backend/.env && set +a`.

## Pinned LinkedIn accounts — DO NOT ROTATE

| Profile | Role |
|---|---|
| `18` | `company_scanner` — one-shot, Mon–Fri 12:30, gated on a drained queue |
| `19` | `people_scanner` — supervised daemon, **200 profiles/day** cap |
| `20` | `referral_messenger` — connect-follow 12:00, message 14:00 (Mon–Fri) |

Rule: don't scan the next company until the prior company's `profiles_queue` is fully drained.

## Scraper safety

Scrapers are **outward-facing and rate-limit sensitive** (LinkedIn / Indeed / Insthyre).
Never bulk-fire them on a whim — they have built-in 4xx/captcha abort; let it trip. Cookies live
in `jc_scripts/cookies/*.pkl` (secret — never commit). Crons stagger runs off-peak on purpose.

## RabbitMQ is shared

The broker hosts unrelated queues too. **Ours: `profiles_queue`, `companies_queue` only.**
Never purge/inspect the others.

## Conventions & gotchas

- **Click events** (`jobclicks`, `profileclicks`) are append-only event logs — window metrics by
  `clickedAt`, never `_id`. "jobs clicked" = total event count.
- Cron logs: `debug/cron_logs/`. Webapp supervisor logs: `debug/webapp_logs/`.
- Mac sleep skips overnight crons (e.g. 04:00 dedup) — a stale log mtime ≠ a broken job.
- Supervisors (`jc_deployment/{webapp,scanners}_supervisor.sh`) use mkdir-lock + port check; safe
  to re-run, won't double-spawn.
- Machine clock is **IST** — crontab times are literal IST.

## Git

Branch before committing on `main`. Don't push or open PRs unless asked. Never commit `.env`,
`*.pkl` cookies, or secrets.
