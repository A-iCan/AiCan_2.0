#!/usr/bin/env bash
# Lightweight S² service runner - no PM2 overhead
set -euo pipefail

SERVICE_NAME="${1:-s2-dashboard}"
PORT="${2:-9004}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "🚀 Starting $SERVICE_NAME on port $PORT (lightweight mode)"

case "$SERVICE_NAME" in
  "s2-dashboard")
    S2_PORT=$PORT node "$ROOT/services/s2-dashboard-enhanced.js" &
    echo $! > "/tmp/s2-dashboard.pid"
    echo "✅ S² Dashboard started (PID: $!)"
    ;;
  "s2-research")
    S2_RESEARCH_PORT=$PORT node "$ROOT/services/s2-research-hub.js" &
    echo $! > "/tmp/s2-research.pid"
    echo "✅ S² Research Hub started (PID: $!)"
    ;;
  "s2-data")
    S2_DATA_PORT=$PORT node "$ROOT/services/s2-data-integration.js" &
    echo $! > "/tmp/s2-data.pid"
    echo "✅ S² Data Integration started (PID: $!)"
    ;;
  *)
    echo "❌ Unknown service: $SERVICE_NAME"
    exit 1
    ;;
esac
