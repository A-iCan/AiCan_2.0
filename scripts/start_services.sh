#!/bin/bash
#
# AiCan Production Service Starter
# Uses Unix daemon best practices for session-independent processes
#

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
PID_DIR="/tmp/aican_pids"

mkdir -p "$PID_DIR"

echo "======================================================================="
echo "🚀 Starting AiCan 2.0 Production Services"
echo "======================================================================="
echo ""

# Function to start a true daemon using nohup with proper redirection
start_daemon() {
    local name=$1
    local command=$2
    local log_file=$3
    local pid_file="$PID_DIR/${name}.pid"

    echo "Starting $name..."

    # Kill existing process if running
    if [ -f "$pid_file" ]; then
        old_pid=$(cat "$pid_file")
        if kill -0 "$old_pid" 2>/dev/null; then
            echo "  Stopping existing process (PID $old_pid)..."
            kill "$old_pid" 2>/dev/null || true
            sleep 1
        fi
        rm -f "$pid_file"
    fi

    # Start as true daemon: redirect stdin from /dev/null, detach from terminal
    nohup $command </dev/null >"$log_file" 2>&1 &
    local pid=$!

    # Save PID
    echo $pid > "$pid_file"

    # Verify it started
    sleep 1
    if kill -0 $pid 2>/dev/null; then
        echo "  ✅ Started successfully (PID $pid)"
        return 0
    else
        echo "  ❌ Failed to start"
        rm -f "$pid_file"
        return 1
    fi
}

# Start Redis if not running
if ! redis-cli ping >/dev/null 2>&1; then
    echo "Starting Redis..."
    redis-server --daemonize yes --port 6379
    echo "  ✅ Redis started"
else
    echo "Redis already running"
fi
echo ""

# Start Prometheus Metrics Server
start_daemon \
    "metrics_server" \
    "python3 -m aican.monitoring.golden_signals" \
    "/tmp/metrics_server.log"
echo ""

# Start Enhanced Orchestrator
start_daemon \
    "orchestrator" \
    "python3 /tmp/launch_enhanced_orchestrator.py" \
    "/tmp/orchestrator.log"
echo ""

# Start Core Agents
start_daemon \
    "core_agents" \
    "python3 /tmp/launch_core_agents.py" \
    "/tmp/core_agents.log"
echo ""

echo "======================================================================="
echo "✅ All Services Started"
echo "======================================================================="
echo ""
echo "Service Status:"
for service in metrics_server orchestrator core_agents; do
    pid_file="$PID_DIR/${service}.pid"
    if [ -f "$pid_file" ]; then
        pid=$(cat "$pid_file")
        if kill -0 $pid 2>/dev/null; then
            echo "  ✅ $service (PID $pid)"
        else
            echo "  ❌ $service (dead)"
        fi
    else
        echo "  ❌ $service (not started)"
    fi
done
echo ""

echo "View logs:"
echo "  tail -f /tmp/metrics_server.log"
echo "  tail -f /tmp/orchestrator.log"
echo "  tail -f /tmp/core_agents.log"
echo ""

echo "Stop all services:"
echo "  $SCRIPT_DIR/stop_services.sh"
echo ""
echo "======================================================================="
