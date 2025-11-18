#!/bin/bash
# macOS Persistent Agent Status Checker
# Usage: ./deployment/macos/status_persistent_agents.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
PID_DIR="$PROJECT_ROOT/.aican"

cd "$PROJECT_ROOT"

echo "=== Persistent Agent Status ==="
echo ""

check_daemon() {
    local name=$1
    local pid_file="$PID_DIR/${name}.pid"
    
    if [ ! -f "$pid_file" ]; then
        echo "❌ $name: NOT RUNNING (no PID file)"
        return 1
    fi
    
    local pid=$(cat "$pid_file")
    
    if ps -p "$pid" > /dev/null 2>&1; then
        local uptime=$(ps -p "$pid" -o etime= | tr -d ' ')
        echo "✅ $name: RUNNING (PID: $pid, Uptime: $uptime)"
        return 0
    else
        echo "⚠️  $name: NOT RUNNING (stale PID file)"
        rm -f "$pid_file"
        return 1
    fi
}

check_daemon "taa_agent"
check_daemon "tu_orchestrator"

echo ""
echo "=== Process List ==="
ps aux | grep -E "taa_daemon|tu_daemon" | grep -v grep || echo "No agent processes found"
