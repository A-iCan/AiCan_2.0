#!/bin/bash
# macOS Persistent Agent Launcher
# Usage: ./deployment/macos/start_persistent_agents.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
LOG_DIR="$PROJECT_ROOT/logs"
PID_DIR="$PROJECT_ROOT/.aican"

# Create directories
mkdir -p "$LOG_DIR" "$PID_DIR"

cd "$PROJECT_ROOT"

echo "=== Starting Persistent Agents on macOS ==="
echo ""

# Function to start a daemon
start_daemon() {
    local name=$1
    local script=$2
    local pid_file="$PID_DIR/${name}.pid"
    local log_file="$LOG_DIR/${name}.log"
    
    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            echo "⚠️  $name is already running (PID: $pid)"
            return 1
        else
            echo "🧹 Cleaning stale PID file for $name"
            rm -f "$pid_file"
        fi
    fi
    
    echo "🚀 Starting $name..."
    nohup python3 "$script" --daemon > "$log_file" 2>&1 &
    local pid=$!
    echo "$pid" > "$pid_file"
    
    sleep 2
    if ps -p "$pid" > /dev/null 2>&1; then
        echo "✅ $name started (PID: $pid)"
        echo "   Log: $log_file"
        return 0
    else
        echo "❌ $name failed to start"
        rm -f "$pid_file"
        return 1
    fi
}

# Start Master TAA Agent
start_daemon "taa_agent" "aican/agents/master_taa_daemon.py"

# Start Master Tu Orchestrator
start_daemon "tu_orchestrator" "aican/agents/master_orchestrator_tu_daemon.py"

echo ""
echo "=== Agent Status ==="
echo ""
echo "To check status:"
echo "  ps aux | grep -E 'taa_daemon|tu_daemon'"
echo ""
echo "To stop agents:"
echo "  ./deployment/macos/stop_persistent_agents.sh"
echo ""
echo "To view logs:"
echo "  tail -f logs/taa_agent.log"
echo "  tail -f logs/tu_orchestrator.log"

