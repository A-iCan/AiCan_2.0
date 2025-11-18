#!/bin/bash
# macOS Persistent Agent Stopper
# Usage: ./deployment/macos/stop_persistent_agents.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
PID_DIR="$PROJECT_ROOT/.aican"

cd "$PROJECT_ROOT"

echo "=== Stopping Persistent Agents ==="
echo ""

stop_daemon() {
    local name=$1
    local pid_file="$PID_DIR/${name}.pid"
    
    if [ ! -f "$pid_file" ]; then
        echo "⚠️  $name is not running (no PID file)"
        return 1
    fi
    
    local pid=$(cat "$pid_file")
    
    if ps -p "$pid" > /dev/null 2>&1; then
        echo "🛑 Stopping $name (PID: $pid)..."
        kill "$pid" 2>/dev/null || true
        sleep 2
        
        if ps -p "$pid" > /dev/null 2>&1; then
            echo "⚠️  $name did not stop gracefully, force killing..."
            kill -9 "$pid" 2>/dev/null || true
            sleep 1
        fi
        
        if ! ps -p "$pid" > /dev/null 2>&1; then
            echo "✅ $name stopped"
            rm -f "$pid_file"
            return 0
        else
            echo "❌ Failed to stop $name"
            return 1
        fi
    else
        echo "🧹 Cleaning stale PID file for $name"
        rm -f "$pid_file"
        return 1
    fi
}

# Stop Master TAA Agent
stop_daemon "taa_agent"

# Stop Master Tu Orchestrator
stop_daemon "tu_orchestrator"

echo ""
echo "=== Agent Status ==="
ps aux | grep -E "taa_daemon|tu_daemon" | grep -v grep || echo "No agents running"

