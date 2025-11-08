#!/usr/bin/env bash
# Stop Core Subagents Supervisor
# Authority: Standard Operating Procedure v24.1

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
LOG_DIR="$PROJECT_ROOT/logs"
PID_FILE="$LOG_DIR/agents_supervisor.pid"

echo "🛑 Stopping Core Subagents Supervisor..."

if [ ! -f "$PID_FILE" ]; then
    echo "⚠️  No PID file found. Supervisor may not be running."
    exit 0
fi

SUPERVISOR_PID=$(cat "$PID_FILE")

if ! ps -p "$SUPERVISOR_PID" > /dev/null 2>&1; then
    echo "⚠️  Supervisor (PID: $SUPERVISOR_PID) not running."
    rm -f "$PID_FILE"
    exit 0
fi

echo "   Sending SIGTERM to PID $SUPERVISOR_PID..."
kill "$SUPERVISOR_PID" 2>/dev/null || true

# Wait up to 10 seconds for graceful shutdown
for i in {1..10}; do
    if ! ps -p "$SUPERVISOR_PID" > /dev/null 2>&1; then
        echo "✅ Supervisor stopped gracefully"
        rm -f "$PID_FILE"
        exit 0
    fi
    sleep 1
done

# Force kill if still running
echo "⚠️  Graceful shutdown failed, sending SIGKILL..."
kill -9 "$SUPERVISOR_PID" 2>/dev/null || true
rm -f "$PID_FILE"

echo "✅ Supervisor stopped (forced)"

