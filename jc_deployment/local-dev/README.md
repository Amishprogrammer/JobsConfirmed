# local-dev — NOT for production

Local-only helpers for running account-20 referral_messenger on the developer's
mac. Hardcoded paths and account ids live here on purpose so they never leak
into prod deploys.

| File | Purpose |
|---|---|
| `cron.example` | macOS user crontab installed by `start_local.sh`. References hardcoded `/Users/amishsingh/...` paths, brew Python, and `JC_ADMIN_PROFILE=20`. |
| `start_local.sh` | One-shot helper: `bash start_local.sh install-cron` merges the JC_ACCOUNT20 block into the current user crontab. |

Production deploys must NOT use these. See `DEPLOYMENT.md` §8.3 for the real
`/etc/cron.d/jobsconfirmed` layout, env file at `/etc/jobsconfirmed/scripts.env`,
and systemd units in §8.2.
