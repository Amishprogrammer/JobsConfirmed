---
description: Show today's scheduled crons (IST) and parse their logs for stats
argument-hint: "[YYYYMMDD — optional, defaults to today]"
allowed-tools: Bash(crontab -l), Bash(date:*), Bash(ls:*), Bash(tail:*), Bash(grep:*), Bash(wc:*), Read
---

Report the cron picture for the target day. Default day = today; if `$ARGUMENTS` is a date
(YYYYMMDD) use that.

1. `date "+%Y-%m-%d %H:%M %A"` and `crontab -l` — map which entries fire on the target weekday.
2. For each scheduled cron, classify: **ran**, **running**, **pending** (fires later today),
   **missed** (should have fired, no fresh log — likely Mac asleep).
3. Parse the matching log in `debug/cron_logs/` (and `debug/webapp_logs/`) for outcome — counts
   scraped / emailed / messaged / errors. Per-day logs are suffixed `_<date>` (digest, insthyre).
4. Output a compact table: `Cron | Time IST | Status | Stat`. Flag anything missed or errored and
   give the exact catch-up command.

Cron→log map: indeed → `indeed_python*.log`; insthyre year-bucket → `insthyre_<date>.log`;
insthyre keyword → `insthyre_kw_*_<date>.log`; export → `export_keyword_fetchers.log`; digest →
`digest_<date>.log`; messenger → `messenger_{connect,message}.log`; company_scanner →
`company_scanner.log`; supervisors → `scanners_supervisor.log` / `webapp_logs/supervisor.log`.
