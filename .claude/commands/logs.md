---
description: Tail/grep a cron or webapp log by short name
argument-hint: "<name> [grep-pattern] — e.g. 'digest', 'insthyre_kw_python', 'backend ERROR'"
allowed-tools: Bash(ls:*), Bash(tail:*), Bash(grep:*), Bash(wc:*)
---

`$ARGUMENTS` = a log name fragment, optionally followed by a grep pattern.

1. `ls -t debug/cron_logs/ debug/webapp_logs/` and resolve the name fragment to the newest matching
   file (per-day logs use `_<date>` suffix — pick the latest).
2. If a grep pattern was given, `grep -n -i` it; else `tail -50` the file.
3. Summarize what the tail shows: success/failure, last timestamp, any error or rate-limit signal.

Known names: `indeed_python`, `indeed_python_developer`, `insthyre`, `insthyre_kw_python`,
`insthyre_kw_python_developer`, `export_keyword_fetchers`, `digest`, `messenger_connect`,
`messenger_message`, `company_scanner`, `people_scanner`, `scanners_supervisor`, `dedup`,
`backend`, `frontend`, `supervisor` (last three live in `debug/webapp_logs/`).
