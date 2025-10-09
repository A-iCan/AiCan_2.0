#!/usr/bin/env bash
set -euo pipefail

PATTERN="${1:-}"
if [ -z "$PATTERN" ]; then
  echo "Usage: kill_duplicates.sh <pattern>"
  exit 1
fi

PIDS=$(pgrep -f "$PATTERN" 2>/dev/null || true)
COUNT=$(echo "$PIDS" | grep -c . || echo 0)

if [ "$COUNT" -gt 1 ]; then
  echo "[KillDupes] Found $COUNT processes matching '$PATTERN'"
  OLDEST=$(echo "$PIDS" | head -1)
  echo "[KillDupes] Keeping PID=$OLDEST, killing others…"
  echo "$PIDS" | tail -n +2 | xargs kill -9 2>/dev/null || true
  echo "[KillDupes] Cleanup complete"
else
  echo "[KillDupes] Only $COUNT process(es) found, no action needed"
fi
