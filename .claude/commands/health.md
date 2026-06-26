---
description: Full system health — ports, daemons, queues, DB, recent cron errors
allowed-tools: Bash(lsof:*), Bash(ps:*), Bash(mongosh jobsconfirmed --quiet --eval:*), Bash(/opt/homebrew/opt/rabbitmq/sbin/rabbitmqctl list_queues:*), Bash(tail:*), Bash(grep:*), Bash(date:*)
---

Run a one-shot health check and report green/red per item:

1. **Web** — `lsof -ti :5000` (backend) and `:5173` (frontend dev). Down → suggest
   `jc_deployment/webapp_supervisor.sh`.
2. **people_scanner daemon** — `ps aux | grep people_scanner | grep -v grep`. Alive but idle is OK
   if `profiles_queue` is 0.
3. **Mongo** — `mongosh jobsconfirmed --quiet --eval 'db.runCommand({ping:1}).ok'`.
4. **RabbitMQ (ours only)** — `rabbitmqctl list_queues name messages`, report `profiles_queue` and
   `companies_queue` depths. Ignore all other queues (shared broker).
5. **Recent cron errors** — grep last ~50 lines of today's `debug/cron_logs/*` for
   `Traceback|ERROR|captcha|429|403`.

Summarize as a status table; for each red item give the one exact fix command. Do not start or
restart anything without being asked.
