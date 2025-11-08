#!/usr/bin/env bash
# Start Core Subagents with Dashboard on Port 8002
# Authority: Standard Operating Procedure v24.1
# Configuration: Same as docker-compose.autonomous.yml deployment

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
LOG_DIR="$PROJECT_ROOT/logs"
PID_DIR="$LOG_DIR"

mkdir -p "$LOG_DIR"

echo "🚀 Starting Core Subagents with Dashboard..."
echo "   Port: 8002"
echo "   Config: docker-compose.autonomous.yml (Code Agent)"
echo "   Authority: Standard Operating Procedure v24.1"
echo ""

# Check port 8002 availability
if lsof -i :8002 > /dev/null 2>&1; then
    echo "⚠️  Port 8002 already in use"
    echo "   Current process:"
    lsof -i :8002
    echo ""
    echo "   Stop it first or use a different port"
    exit 1
fi

# Start Core Subagents Supervisor
echo "1️⃣  Starting Core Subagents Supervisor..."
(
    cd "$PROJECT_ROOT"
    export PYTHONPATH="$PROJECT_ROOT${PYTHONPATH:+:$PYTHONPATH}"
    while true; do
        echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] Starting supervisor..." >> "$LOG_DIR/watchdog.log"
        python3 scripts/run_core_subagents.py >> "$LOG_DIR/agents.log" 2>> "$LOG_DIR/agents.err.log"
        EXIT_CODE=$?
        if [ $EXIT_CODE -eq 0 ]; then
            break
        fi
        echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] Restarting in 3s..." >> "$LOG_DIR/watchdog.log"
        sleep 3
    done
) &
SUPERVISOR_PID=$!
echo $SUPERVISOR_PID > "$PID_DIR/agents_supervisor.pid"
echo "   ✅ Supervisor started (PID: $SUPERVISOR_PID)"

# Start Dashboard on Port 8002
echo "2️⃣  Starting Dashboard on port 8002..."
(
    cd "$PROJECT_ROOT"
    export PYTHONPATH="$PROJECT_ROOT${PYTHONPATH:+:$PYTHONPATH}"
    export DASHBOARD_PORT=8002
    export WEBSOCKET_PORT=8003
    export DASHBOARD_HOST=0.0.0.0
    export LOG_LEVEL=INFO
    while true; do
        echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] Starting dashboard..." >> "$LOG_DIR/dashboard_watchdog.log"
        python3 -m aican.monitoring.dashboard >> "$LOG_DIR/dashboard.log" 2>> "$LOG_DIR/dashboard.err.log"
        EXIT_CODE=$?
        if [ $EXIT_CODE -eq 0 ]; then
            break
        fi
        echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] Dashboard restarting in 3s..." >> "$LOG_DIR/dashboard_watchdog.log"
        sleep 3
    done
) &
DASHBOARD_PID=$!
echo $DASHBOARD_PID > "$PID_DIR/dashboard.pid"
echo "   ✅ Dashboard started (PID: $DASHBOARD_PID)"

# Wait for dashboard to be ready
echo ""
echo "⏳ Waiting for dashboard to be ready..."
for i in {1..30}; do
    if curl -s http://localhost:8002/health > /dev/null 2>&1; then
        echo "✅ Dashboard is ready!"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "⚠️  Dashboard health check timeout (may still be starting)"
    fi
    sleep 1
done

echo ""
echo "✅ All services started successfully!"
echo ""
echo "📊 Dashboard Access:"
echo "   URL: http://localhost:8002"
echo "   Health: http://localhost:8002/health"
echo ""
echo "👥 Agents Running:"
echo "   • Claude Developer Subagent"
echo "   • Claude Code Subagent"
echo "   • ChatGPT Subagent"
echo "   • GitHub Copilot Subagent"
echo "   • Cursor Subagent"
echo "   • Gemini Subagent (if available)"
echo ""
echo "📁 Logs:"
echo "   Agents: tail -f logs/agents.log"
echo "   Dashboard: tail -f logs/dashboard.log"
echo "   Errors: tail -f logs/*.err.log"
echo ""
echo "🛑 Stop All:"
echo "   ./scripts/stop_agents_dashboard.sh"
echo ""
echo "💾 PIDs saved:"
echo "   Supervisor: logs/agents_supervisor.pid ($SUPERVISOR_PID)"
echo "   Dashboard: logs/dashboard.pid ($DASHBOARD_PID)"

