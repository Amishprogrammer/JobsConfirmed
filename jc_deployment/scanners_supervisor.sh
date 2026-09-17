#!/bin/sh
# Recreated 2026-09-08 — the original file disappeared sometime around
# 2026-09-02 16:00-16:30 (last "already running" tick in
# debug/cron_logs/scanners_supervisor.log, then every subsequent cron firing
# failed with "No such file or directory") without ever being committed to
# git. Rebuilt from that log's own message format plus the JC_SCANNERS_BEGIN
# crontab block (people_scanner.py's own comments confirm the expected
# contract: "cron/systemd will respawn if process exits cleanly" — it
# self-halts via a 1h sleep when its daily cap is hit rather than exiting,
# so this only needs to restart it after a real crash, not every tick).
#
# Every 30 min via cron: ensure the people_scanner daemon (pinned account 19)
# is running; start it if not. PID-tracked (not a port check — it's not an
# HTTP server) so back-to-back ticks are idempotent.

SCAN_PY=/Users/amishsingh/jobsconfirmed/.venv/bin/python
SCAN_ROOT=/Users/amishsingh/jobsconfirmed
RUN_DIR=/Users/amishsingh/jobsconfirmed/jc_deployment/run
PEOPLE_LOG=/Users/amishsingh/jobsconfirmed/debug/scanner_logs/people_scanner.log
PID_FILE=$RUN_DIR/people_scanner.pid
LOCK_DIR=/tmp/jc_scanners_supervisor.lock

mkdir -p "$RUN_DIR"

now() { date '+%Y-%m-%d %H:%M:%S'; }

if ! mkdir "$LOCK_DIR" 2>/dev/null; then
    echo "[$(now)] another supervisor active; skip"
    exit 0
fi
trap 'rmdir "$LOCK_DIR" 2>/dev/null' EXIT

echo "[$(now)] === supervisor tick ==="

pid=""
if [ -f "$PID_FILE" ]; then
    pid=$(cat "$PID_FILE" 2>/dev/null)
fi

if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
    echo "[$(now)] people_scanner already running (pid=$pid)"
else
    echo "[$(now)] starting people_scanner (account 19, daily limit 200)"
    cd "$SCAN_ROOT" || exit 1
    set -a
    . "$SCAN_ROOT/jc_backend/.env"
    set +a
    JC_ADMIN_PROFILE=19 \
    PYTHONPATH="$SCAN_ROOT" \
    MONGODB_URI=mongodb://localhost:27017 \
    RABBITMQ_HOST=localhost \
    RABBITMQ_PORT=5672 \
    ENVIRONMENT=PRODUCTION \
    nohup "$SCAN_PY" -m jc_scripts.core.linkedin.peoples.people_scanner >> "$PEOPLE_LOG" 2>&1 &
    new_pid=$!
    echo "$new_pid" > "$PID_FILE"
    echo "[$(now)] people_scanner pid=$new_pid"
fi

echo "[$(now)] === done ==="
