#!/bin/bash
#
# Claude Code Orchestrator Stop Script
#

echo "=============================================="
echo "Stopping Claude Code Orchestrator System"
echo "=============================================="

AICAN_HOME="/Users/nguythe/AiCan_2.0"
PID_DIR="$AICAN_HOME/data/claude_orchestrator"

# Stop orchestrator
if [ -f "$PID_DIR/orchestrator.pid" ]; then
    ORCHESTRATOR_PID=$(cat "$PID_DIR/orchestrator.pid")
    if ps -p $ORCHESTRATOR_PID > /dev/null 2>&1; then
        echo "🛑 Stopping Orchestrator (PID: $ORCHESTRATOR_PID)..."
        kill -TERM $ORCHESTRATOR_PID
        sleep 2
        if ps -p $ORCHESTRATOR_PID > /dev/null 2>&1; then
            kill -KILL $ORCHESTRATOR_PID
        fi
        echo "✅ Orchestrator stopped"
    else
        echo "⚠️  Orchestrator not running"
    fi
    rm -f "$PID_DIR/orchestrator.pid"
fi

# Stop persistence system
if [ -f "$PID_DIR/persistence.pid" ]; then
    PERSISTENCE_PID=$(cat "$PID_DIR/persistence.pid")
    if ps -p $PERSISTENCE_PID > /dev/null 2>&1; then
        echo "🛑 Stopping Persistence System (PID: $PERSISTENCE_PID)..."
        kill -TERM $PERSISTENCE_PID
        echo "✅ Persistence system stopped"
    fi
    rm -f "$PID_DIR/persistence.pid"
fi

# Clean up any stray processes
pkill -f "deploy_claude_orchestrator.py" 2>/dev/null
pkill -f "agent_persistence_system.py" 2>/dev/null

echo "✅ Claude Code Orchestrator system stopped"