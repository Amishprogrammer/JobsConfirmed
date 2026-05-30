#!/usr/bin/env bash
# LOCAL-DEV ONLY — do not ship to production hosts.
# Install macOS launchctl/user crontab for account-20 messenger schedules.
# Production cron lives at /etc/cron.d/jobsconfirmed per DEPLOYMENT.md §8.3.

set -euo pipefail

ROOT="/Users/amishsingh/jobsconfirmed"
CRON_FILE="$ROOT/jc_deployment/local-dev/cron.example"

if [[ "${1:-}" == "install-cron" ]]; then
  echo "Installing cron from $CRON_FILE"
  # Strip any prior JC_ACCOUNT20 block, then append fresh.
  (crontab -l 2>/dev/null | awk '/^# JC_ACCOUNT20_BEGIN/{f=1} !f; /^# JC_ACCOUNT20_END/{f=0}'; cat "$CRON_FILE") | crontab -
  echo "Done. Verify with: crontab -l"
  exit 0
fi

cat <<'EOF'
This is a local-dev helper. Not for production deployment.

Install local cron jobs:
  bash jc_deployment/local-dev/start_local.sh install-cron

Production cron lives at /etc/cron.d/jobsconfirmed (see DEPLOYMENT.md §8.3).
EOF
