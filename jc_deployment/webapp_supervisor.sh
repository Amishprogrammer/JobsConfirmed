#!/bin/bash
# Webapp supervisor: starts jc_backend (5000) + jc_frontend (5173) if missing.
# Run via cron every 30 min. flock prevents concurrent supervisor runs;
# lsof per-port check prevents duplicate app instances.

set -u
ROOT=/Users/amishsingh/jobsconfirmed
LOGDIR=$ROOT/debug/webapp_logs
LOCK=/tmp/jc_webapp_supervisor.lock
PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
export PATH

mkdir -p "$LOGDIR"

# Acquire non-blocking lock via mkdir (atomic, POSIX, no flock dependency).
# Stale lock cleanup: remove if older than 25 min (cron fires every 30 min).
if [ -d "$LOCK" ]; then
  if [ -n "$(find "$LOCK" -maxdepth 0 -mmin +25 2>/dev/null)" ]; then
    rmdir "$LOCK" 2>/dev/null
  fi
fi
mkdir "$LOCK" 2>/dev/null || { echo "[$(date)] another supervisor active; skip" >> "$LOGDIR/supervisor.log"; exit 0; }
trap 'rmdir "$LOCK" 2>/dev/null' EXIT

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" >> "$LOGDIR/supervisor.log"; }

# port_in_use returns 0 if any process is listening on the port.
port_in_use() { lsof -nP -iTCP:"$1" -sTCP:LISTEN -t >/dev/null 2>&1; }

start_backend() {
  if port_in_use 5000; then
    log "backend already listening on :5000 (skip)"
    return 0
  fi
  log "starting backend (node server.js) on :5000"
  cd "$ROOT/jc_backend" || { log "ERR: cd jc_backend failed"; return 1; }
  set -a; . "$ROOT/jc_backend/.env"; set +a
  nohup /opt/homebrew/bin/node server.js >> "$LOGDIR/backend.log" 2>&1 &
  log "backend pid=$!"
}

start_frontend() {
  if port_in_use 5173; then
    log "frontend already listening on :5173 (skip)"
    return 0
  fi
  log "starting frontend (vite) on :5173"
  cd "$ROOT/jc_frontend" || { log "ERR: cd jc_frontend failed"; return 1; }
  nohup /opt/homebrew/bin/npm run dev -- --host 127.0.0.1 --port 5173 >> "$LOGDIR/frontend.log" 2>&1 &
  log "frontend pid=$!"
}

log "=== supervisor tick ==="
start_backend
start_frontend
log "=== done ==="
