#!/bin/bash
# scanners_supervisor.sh — keep LinkedIn people_scanner running as a single
# daemon with the pinned admin account (profile 19) and 200/day cap.
#
# Invoked by cron every 30 min. Idempotent:
#   - mkdir lockfile prevents concurrent supervisor ticks (stale lock cleared
#     if older than 25 min — webapp_supervisor.sh uses the same trick).
#   - pgrep check prevents launching a duplicate consumer.
#
# company_scanner is NOT supervised here; it runs as a one-shot via its own
# daily cron entry, gated on profiles_queue being fully drained.

set -u

ROOT=/Users/amishsingh/jobsconfirmed
PY=$ROOT/.venv/bin/python
LOGDIR=$ROOT/debug/cron_logs
LOCK=/tmp/jc_scanners_supervisor.lock
PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
export PATH

mkdir -p "$LOGDIR"

# Per-day pause flag. Operator writes today's YYYY-MM-DD into this file to
# halt the daemon for the rest of the day; the supervisor auto-resumes once
# the date rolls over (no manual cleanup needed). Use:
#   echo "$(date '+%Y-%m-%d')" > /tmp/jc_scanners_paused
PAUSE_FLAG=/tmp/jc_scanners_paused
if [ -f "$PAUSE_FLAG" ]; then
  PAUSE_DATE=$(tr -d '[:space:]' < "$PAUSE_FLAG")
  TODAY=$(date '+%Y-%m-%d')
  if [ "$PAUSE_DATE" = "$TODAY" ]; then
    echo "[$(date '+%F %T')] paused for today ($PAUSE_DATE); skip" \
      >> "$LOGDIR/scanners_supervisor.log"
    exit 0
  fi
fi

# Stale lock cleanup: remove if older than 25 min (cron fires every 30 min).
if [ -d "$LOCK" ]; then
  if [ -n "$(find "$LOCK" -maxdepth 0 -mmin +25 2>/dev/null)" ]; then
    rmdir "$LOCK" 2>/dev/null
  fi
fi
mkdir "$LOCK" 2>/dev/null || {
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] another supervisor active; skip" \
    >> "$LOGDIR/scanners_supervisor.log"
  exit 0
}
trap 'rmdir "$LOCK" 2>/dev/null' EXIT

log() {
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" >> "$LOGDIR/scanners_supervisor.log"
}

# Match the full -m module path so we don't false-positive on grep/cron entries.
PEOPLE_MODULE="jc_scripts.core.linkedin.peoples.people_scanner"

people_scanner_running() {
  pgrep -f "$PEOPLE_MODULE" >/dev/null 2>&1
}

start_people_scanner() {
  if people_scanner_running; then
    local pid
    pid=$(pgrep -f "$PEOPLE_MODULE" | head -1)
    log "people_scanner already running (pid=$pid)"
    return 0
  fi

  log "starting people_scanner (account 19, daily limit 200)"
  cd "$ROOT" || { log "ERR: cd $ROOT failed"; return 1; }

  # Source jc_backend env (mailers credentials etc.) without leaking to the log.
  if [ -f "$ROOT/jc_backend/.env" ]; then
    set -a; . "$ROOT/jc_backend/.env"; set +a
  fi

  nohup env \
    PYTHONPATH="$ROOT" \
    JC_ADMIN_PROFILE=19 \
    JC_PROFILE_DAILY_LIMIT=200 \
    MONGODB_URI="${MONGODB_URI:-mongodb://localhost:27017}" \
    RABBITMQ_HOST="${RABBITMQ_HOST:-localhost}" \
    RABBITMQ_PORT="${RABBITMQ_PORT:-5672}" \
    ENVIRONMENT="${ENVIRONMENT:-PRODUCTION}" \
    "$PY" -m "$PEOPLE_MODULE" \
    >> "$LOGDIR/people_scanner.log" 2>&1 &

  local pid=$!
  log "people_scanner pid=$pid"
}

log "=== supervisor tick ==="
start_people_scanner
log "=== done ==="
