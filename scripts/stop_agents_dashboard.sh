#!/usr/bin/env bash
# Stop Core Subagents and Dashboard
# Authority: Standard Operating Procedure v24.1

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
LOG_DIR="$PROJECT_ROOT/logs"

echo "🛑 Stopping Core Subagents and Dashboard..."
echo ""

STOPPED=0

# Stop Dashboard
if [ -f "$LOG_DIR/dashboard.pid" ]; then
    DASHBOARD_PID=$(cat "$LOG_DIR/dashboard.pid")
    if ps -p "$DASHBOARD_PID" > /dev/null 2>&1; then
        echo "   Stopping Dashboard (PID: $DASHBOARD_PID)..."
        kill "$DASHBOARD_PID" 2>/dev/null || true
        sleep 2
        if ps -p "$DASHBOARD_PID" > /dev/null 2>&1; then
            kill -9 "$DASHBOARD_PID" 2>/dev/null || true
        fi
        echo "   ✅ Dashboard stopped"
        STOPPED=$((STOPPED + 1))
    fi
    rm -f "$LOG_DIR/dashboard.pid"
fi

# Stop Supervisor
if [ -f "$LOG_DIR/agents_supervisor.pid" ]; then
    SUPERVISOR_PID=$(cat "$LOG_DIR/agents_supervisor.pid")
    if ps -p "$SUPERVISOR_PID" > /dev/null 2>&1; then
        echo "   Stopping Supervisor (PID: $SUPERVISOR_PID)..."
        kill "$SUPERVISOR_PID" 2>/dev/null || true
        sleep 2
        if ps -p "$SUPERVISOR_PID" > /dev/null 2>&1; then
            kill -9 "$SUPERVISOR_PID" 2>/dev/null || true
        fi
        echo "   ✅ Supervisor stopped"
        STOPPED=$((STOPPED + 1))
    fi
    rm -f "$LOG_DIR/agents_supervisor.pid"
fi

if [ $STOPPED -eq 0 ]; then
    echo "⚠️  No services were running"
else
    echo ""
    echo "✅ All services stopped ($STOPPED services)"
fi

