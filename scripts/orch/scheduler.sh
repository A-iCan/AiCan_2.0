#!/usr/bin/env bash
# S² Platform Scheduler - runs every 5 minutes via launchd
set -Eeuo pipefail

LOG_FILE="$HOME/.aican/scheduler.log"
echo "[$(date -Iseconds)] Scheduler check..." >> "$LOG_FILE"

# Only run if prompts queue has files
if [[ -d "prompts/queue" ]] && ls prompts/queue/*.txt >/dev/null 2>&1; then
  echo "[$(date -Iseconds)] Found queued prompts - starting automation..." >> "$LOG_FILE"
  scripts/orch/full-automation.sh >> "$LOG_FILE" 2>&1
else
  echo "[$(date -Iseconds)] No queued prompts - skipping..." >> "$LOG_FILE"
fi
