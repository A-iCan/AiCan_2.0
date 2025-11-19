#!/bin/bash
# scripts/team_bus_auto_retry.sh
# Purpose: Auto-retry posting queued Team Bus messages every 5 minutes
# Usage: Run in background to continuously process pending posts

set -euo pipefail

CACHE_DIR=".team_bus_cache"
PENDING_FILE="${CACHE_DIR}/pending_posts.jsonl"
POST_SCRIPT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/post_to_team_bus.sh"
LOG_FILE="logs/bus_auto_retry.log"
PID_FILE="${CACHE_DIR}/auto_retry_daemon.pid"

# Create directories
mkdir -p "${CACHE_DIR}" "logs"

# Check if already running
if [ -f "${PID_FILE}" ]; then
  OLD_PID=$(cat "${PID_FILE}")
  if ps -p "${OLD_PID}" > /dev/null 2>&1; then
    echo "⚠️  Auto-retry daemon already running (PID: ${OLD_PID})"
    exit 0
  fi
fi

echo "🔄 Starting Team Bus auto-retry daemon..."
echo "   - Retry interval: 5 minutes"
echo "   - Log file: ${LOG_FILE}"

# Background loop
(
  echo "[$(date -u +"%Y-%m-%dT%H:%M:%SZ")] Auto-retry daemon started" >> "${LOG_FILE}"

  while true; do
    # Check if pending file exists and has content
    if [ -f "${PENDING_FILE}" ] && [ -s "${PENDING_FILE}" ]; then
      PENDING_COUNT=$(wc -l < "${PENDING_FILE}")

      if [ "${PENDING_COUNT}" -gt 0 ]; then
        echo "[$(date -u +"%Y-%m-%dT%H:%M:%SZ")] Found ${PENDING_COUNT} pending messages, attempting to post..." >> "${LOG_FILE}"

        # Try to post a dummy message (triggers pending queue processing)
        if "${POST_SCRIPT}" "AUTO_RETRY_CHECK" >> "${LOG_FILE}" 2>&1; then
          echo "[$(date -u +"%Y-%m-%dT%H:%M:%SZ")] Successfully processed pending queue" >> "${LOG_FILE}"
        else
          echo "[$(date -u +"%Y-%m-%dT%H:%M:%SZ")] Retry failed (GITHUB_TOKEN likely unavailable)" >> "${LOG_FILE}"
        fi
      fi
    fi

    sleep 300  # 5 minutes
  done
) &

# Save PID
DAEMON_PID=$!
echo "${DAEMON_PID}" > "${PID_FILE}"

echo "✅ Auto-retry daemon started (PID: ${DAEMON_PID})"
echo "To stop: kill ${DAEMON_PID}"
