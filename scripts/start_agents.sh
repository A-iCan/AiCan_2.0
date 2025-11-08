#!/usr/bin/env bash
# Start Core Subagents Supervisor
# Authority: Standard Operating Procedure v24.1
# Compliance: Coordination Pattern Protocol, AiDSM (NNP + F2S2 + H0M)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
LOG_DIR="$PROJECT_ROOT/logs"
PID_FILE="$LOG_DIR/agents_supervisor.pid"

mkdir -p "$LOG_DIR"

echo "🚀 Starting Core Subagents Supervisor..."
echo "   Authority: Standard Operating Procedure v24.1"
echo "   Script: scripts/run_core_subagents.py"
echo ""

# Check if already running
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if ps -p "$OLD_PID" > /dev/null 2>&1; then
        echo "⚠️  Supervisor already running (PID: $OLD_PID)"
        echo "   Stop it first: ./scripts/stop_agents.sh"
        exit 1
    else
        echo "🧹 Cleaning stale PID file..."
        rm -f "$PID_FILE"
    fi
fi

# Start supervisor with watchdog (auto-restart on crash)
(
    cd "$PROJECT_ROOT"
    while true; do
        echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] Starting supervisor..." >> "$LOG_DIR/watchdog.log"
        python3 scripts/run_core_subagents.py >> "$LOG_DIR/agents.log" 2>> "$LOG_DIR/agents.err.log"
        EXIT_CODE=$?
        echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] Supervisor exited with code $EXIT_CODE" >> "$LOG_DIR/watchdog.log"
        if [ $EXIT_CODE -eq 0 ]; then
            echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] Clean exit, stopping watchdog" >> "$LOG_DIR/watchdog.log"
            break
        fi
        echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] Crash detected, restarting in 3s..." >> "$LOG_DIR/watchdog.log"
        sleep 3
    done
) &

SUPERVISOR_PID=$!
echo $SUPERVISOR_PID > "$PID_FILE"

echo "✅ Core Subagents Supervisor started (PID: $SUPERVISOR_PID)"
echo ""
echo "Agents running:"
echo "  • Claude Developer Subagent"
echo "  • Claude Code Subagent"
echo "  • ChatGPT Subagent"
echo "  • GitHub Copilot Subagent"
echo "  • Cursor Subagent"
echo "  • Gemini Subagent (if available)"
echo ""
echo "Monitor logs:"
echo "  tail -f logs/agents.log        # Agent activity"
echo "  tail -f logs/agents.err.log    # Errors"
echo "  tail -f logs/watchdog.log      # Restarts"
echo ""
echo "Check status:"
echo "  sqlite3 aican/state/agent_state.db 'SELECT * FROM heartbeats'"
echo ""
echo "Stop agents:"
echo "  ./scripts/stop_agents.sh"

