#!/bin/bash
# scripts/team_bus_auto_sync.sh
# Purpose: Auto-sync Team Bus every 5 minutes in background
# Usage: ./scripts/team_bus_auto_sync.sh

set -euo pipefail

SYNC_SCRIPT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/team_bus_sync.sh"
CACHE_DIR=".team_bus_cache"
PID_FILE="${CACHE_DIR}/sync_daemon.pid"
LOG_FILE="logs/bus_sync.log"

# Create directories
mkdir -p "${CACHE_DIR}" "logs"

# Check if already running
if [ -f "${PID_FILE}" ]; then
  OLD_PID=$(cat "${PID_FILE}")
  if ps -p "${OLD_PID}" > /dev/null 2>&1; then
    echo "⚠️  Auto-sync daemon already running (PID: ${OLD_PID})"
    exit 0
  else
    echo "🧹 Cleaning up stale PID file"
    rm -f "${PID_FILE}"
  fi
fi

# Start daemon
echo "🚀 Starting Team Bus auto-sync daemon..."
echo "   - Sync interval: 5 minutes"
echo "   - Log file: ${LOG_FILE}"
echo "   - PID file: ${PID_FILE}"

# Background loop
(
  echo "[$(date -u +"%Y-%m-%dT%H:%M:%SZ")] Auto-sync daemon started" >> "${LOG_FILE}"

  while true; do
    echo "[$(date -u +"%Y-%m-%dT%H:%M:%SZ")] Running sync..." >> "${LOG_FILE}"

    if "${SYNC_SCRIPT}" >> "${LOG_FILE}" 2>&1; then
      echo "[$(date -u +"%Y-%m-%dT%H:%M:%SZ")] Sync successful" >> "${LOG_FILE}"
    else
      echo "[$(date -u +"%Y-%m-%dT%H:%M:%SZ")] Sync failed" >> "${LOG_FILE}"
    fi

    sleep 300  # 5 minutes
  done
) &

# Save PID
DAEMON_PID=$!
echo "${DAEMON_PID}" > "${PID_FILE}"

echo "✅ Daemon started (PID: ${DAEMON_PID})"
echo ""
echo "To stop: kill ${DAEMON_PID}"
echo "To check logs: tail -f ${LOG_FILE}"
