#!/bin/bash
# AiCan 2.0 Complete System Startup Script

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(dirname "$(dirname "$SCRIPT_DIR")")"
LOG_DIR="$BASE_DIR/logs"

echo "Starting AiCan 2.0 Complete System..."
echo "=================================="

# Function to check if process is running
check_process() {
    local pattern="$1"
    if pgrep -f "$pattern" > /dev/null; then
        echo "✓ $2 is already running"
        return 0
    else
        echo "✗ $2 is not running"
        return 1
    fi
}

# Create necessary directories
mkdir -p "$LOG_DIR"/{code-improver,dashboard,tu-agent,monitoring}

# Start Tu Agent Supervisor (if not running)
if ! check_process "tu_agent_supervisor" "Tu Agent Supervisor"; then
    echo "Starting Tu Agent Supervisor..."
    cd "$BASE_DIR"
    nohup python3 -m aican.agents.tu_agent_supervisor >> "$LOG_DIR/tu-agent/supervisor.log" 2>&1 &
    sleep 5
fi

# Start Autonomous Code Improver
if ! check_process "deploy_code_improver" "Code Improver"; then
    echo "Starting Autonomous Code Improver..."
    cd "$BASE_DIR"
    nohup python3 deploy_code_improver.py "$BASE_DIR" \
        --interval 300 \
        --log-level INFO >> "$LOG_DIR/code-improver/startup.log" 2>&1 &
    sleep 3
fi

# Start Code Quality Dashboard
if ! check_process "code_quality_dashboard" "Code Quality Dashboard"; then
    echo "Starting Code Quality Dashboard..."
    cd "$BASE_DIR"
    nohup python3 code_quality_dashboard.py >> "$LOG_DIR/dashboard/startup.log" 2>&1 &
    sleep 3
fi

# Start System Monitor
if ! check_process "system_monitor" "System Monitor"; then
    echo "Starting System Monitor..."
    cd "$BASE_DIR"
    nohup python3 "$BASE_DIR/deployment/scripts/system_monitor.py" >> "$LOG_DIR/monitoring/monitor.log" 2>&1 &
    sleep 2
fi

# Wait and check status
echo ""
echo "Waiting for services to initialize..."
sleep 10

echo ""
echo "System Status:"
echo "=============="
check_process "tu_agent_supervisor" "Tu Agent Supervisor"
check_process "deploy_code_improver" "Code Improver"
check_process "code_quality_dashboard" "Code Quality Dashboard"
check_process "system_monitor" "System Monitor"

echo ""
echo "Dashboard URL: http://localhost:5555"
echo ""
echo "Logs available at: $LOG_DIR"
echo ""
echo "To stop all services, run: $SCRIPT_DIR/stop_all.sh"
