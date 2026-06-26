---
description: Run a scraper/job script the correct way (.venv + PYTHONPATH + module form)
argument-hint: "<scraper> [extra args] — indeed|insthyre|insthyre-kw|export|digest|people|company|messenger|dedup"
allowed-tools: Bash(.venv/bin/python -m jc_scripts.*), Bash(set -a:*), Read
---

Build and run the correct invocation for `$ARGUMENTS`. These are **outward-facing, rate-limited**
network jobs — confirm the exact command with the user before firing, and never loop/bulk-fire.
Always: `cd /Users/amishsingh/jobsconfirmed`, `PYTHONPATH=/Users/amishsingh/jobsconfirmed`,
`.venv/bin/python -m ...`. Jobs that email or need creds first run
`set -a && . jc_backend/.env && set +a`.

Canonical commands (match the production crontab — adjust args from `$ARGUMENTS`):

| name | module + default args |
|---|---|
| `indeed` | `jc_scripts.core.indeed.jobs.job_scanner --keyword "Python Developer" --max-pages 5 --rate 3` |
| `insthyre` | `jc_scripts.core.insthyre.jobs.job_scanner --years 0-4 --max-pages-per-year 5` |
| `insthyre-kw` | `jc_scripts.core.insthyre.jobs.job_scanner --keyword "python" --max-pages 20` |
| `export` | `jc_scripts/core/linkedin/jobs/export_jobs_by_keyword.py --keywords "python,python developer" --experience-levels 1,2 --posted-within 24h --cookies jc_scripts/cookies/linkedin_cookies18.pkl --pages 40 --headless --email-to <addr>` (needs `.env`) |
| `digest` | `jc_scripts.core.digest.daily_digest --all --top-k 100 --window-hours 24` (needs `.env`; add `--dry-run` to preview) |
| `people` | `jc_scripts.core.linkedin.peoples.people_scanner` (acct 19 daemon — usually supervisor-managed; don't start a second one) |
| `company` | `jc_scripts.core.linkedin.peoples.company_scanner --one-shot` (acct 18; needs `.env` + `JC_ADMIN_PROFILE=18`) |
| `messenger` | `jc_scripts.core.linkedin.peoples.referral_messenger --profile 20 --limit 8 --headless --mode connect-follow` |
| `dedup` | `jc_scripts.core.linkedin.helpers.removing_duplicate_from_queue` |

If unsure of a script's flags, Read its `argparse` block first rather than guessing.
