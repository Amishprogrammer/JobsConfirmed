#!/bin/sh
# Fires the submit pass (real Submit clicks on drafts you've already
# reviewed and flipped to status="approved") once a day, targeting ~23:00
# IST. Cron alone can't guarantee that if the machine is asleep/off at
# 23:00 — this script is invoked every 30 min all day via cron and
# self-checks a marker file so it only actually runs once per calendar
# day: at the first check at/after 23:00, or immediately at the first
# check after waking up if an entire day was missed (machine off overnight
# through the next 23:00) — it does not wait for the following night.

SUBMIT_PY=/Users/amishsingh/jobsconfirmed/.venv/bin/python
SUBMIT_ROOT=/Users/amishsingh/jobsconfirmed
MARKER=/Users/amishsingh/jobsconfirmed/jc_deployment/run/submit_runner_last_run_date.txt
LOGDIR=/Users/amishsingh/jobsconfirmed/debug/cron_logs
LOG="$LOGDIR/submit_runner_$(date +%Y%m%d).log"

mkdir -p "$(dirname "$MARKER")" "$LOGDIR"

today=$(date +%Y-%m-%d)
yesterday=$(date -v-1d +%Y-%m-%d)
hour=$(date +%H)
last_run=""
[ -f "$MARKER" ] && last_run=$(cat "$MARKER")

if [ "$last_run" = "$today" ]; then
    exit 0
fi

# hour>=23 (normal on-time nightly window) OR last successful run wasn't
# even yesterday (a full day was missed — catch up now, don't wait).
if [ "$hour" -ge 23 ] || [ "$last_run" != "$yesterday" ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] submit_runner_daily: running (last_run=${last_run:-none})" >> "$LOG"
    cd "$SUBMIT_ROOT" || exit 1
    PYTHONPATH="$SUBMIT_ROOT" MONGODB_URI=mongodb://localhost:27017 \
        "$SUBMIT_PY" -m jc_scripts.core.linkedin.apply.submit_runner --profile 20 --limit 5 --headless >> "$LOG" 2>&1
    echo "$today" > "$MARKER"
fi
