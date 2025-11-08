#!/usr/bin/env bash
# Stop ALL AiCan Agents
# Authority: Standard Operating Procedure v24.1

set -euo pipefail

LOG_DIR="${1:-logs}"

echo "🛑 Stopping ALL AiCan Agents..."
echo ""

STOPPED=0

for pidfile in "$LOG_DIR"/*.pid; do
    [ -f "$pidfile" ] || continue
    
    PID=$(cat "$pidfile")
    AGENT=$(basename "$pidfile" .pid)
    
    if ps -p "$PID" > /dev/null 2>&1; then
        echo "   Stopping $AGENT (PID: $PID)..."
        kill "$PID" 2>/dev/null || true
        sleep 1
        if ps -p "$PID" > /dev/null 2>&1; then
            kill -9 "$PID" 2>/dev/null || true
        fi
        STOPPED=$((STOPPED + 1))
    fi
    rm -f "$pidfile"
done

if [ $STOPPED -eq 0 ]; then
    echo "⚠️  No agents were running"
else
    echo ""
    echo "✅ Stopped $STOPPED agent(s)"
fi

