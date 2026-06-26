---
description: Preview or send the daily student job digest
argument-hint: "[dry-run|send] [--student <email>] — defaults to dry-run"
allowed-tools: Bash(.venv/bin/python -m jc_scripts.*), Bash(set -a:*), Bash(tail:*), Read
---

The digest emails each student their top job matches (cron: daily 18:00 IST, `--all --top-k 100
--window-hours 24`). Default here = **dry-run** (no mail). Only send when `$ARGUMENTS` says `send`.

Always source env first (SMTP creds + Mongo):
```bash
cd /Users/amishsingh/jobsconfirmed && set -a && . jc_backend/.env && set +a && \
PYTHONPATH=/Users/amishsingh/jobsconfirmed .venv/bin/python -m jc_scripts.core.digest.daily_digest <args>
```

- **dry-run**: append `--dry-run` (confirm the flag exists by Reading the script's argparse first;
  if absent, target a single test student instead of `--all`). Report match counts, don't send.
- **send**: real run; confirm scope (`--all` vs one `--student <email>`) with the user before firing.
- Today's run log: `debug/cron_logs/digest_<YYYYMMDD>.log`.
