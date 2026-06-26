---
description: Check (or, if asked, restart) the backend :5000 + frontend :5173 supervisor
argument-hint: "[status|restart] — defaults to status"
allowed-tools: Bash(lsof:*), Bash(tail:*), Bash(jc_deployment/webapp_supervisor.sh)
---

Default action = **status** (read-only). Only run the supervisor if `$ARGUMENTS` says `restart` or
the user explicitly asks.

- **status**: `lsof -ti :5000` and `lsof -ti :5173`; `tail -20 debug/webapp_logs/supervisor.log`,
  and on a down port `tail -30` the matching `backend.log` / `frontend.log`. Report up/down + why.
- **restart**: run `jc_deployment/webapp_supervisor.sh`. It uses an mkdir-lock + port check, so it
  brings up only what's missing and never double-spawns. Re-check ports after.
