#!/bin/bash
#
# Claude Code Orchestrator Status Script
#

AICAN_HOME="/Users/nguythe/AiCan_2.0"
PID_DIR="$AICAN_HOME/data/claude_orchestrator"

echo "=============================================="
echo "Claude Code Orchestrator System Status"
echo "=============================================="
echo ""

# Check orchestrator
if [ -f "$PID_DIR/orchestrator.pid" ]; then
    ORCHESTRATOR_PID=$(cat "$PID_DIR/orchestrator.pid")
    if ps -p $ORCHESTRATOR_PID > /dev/null 2>&1; then
        echo "✅ Orchestrator: Running (PID: $ORCHESTRATOR_PID)"
        MEM=$(ps -o rss= -p $ORCHESTRATOR_PID | awk '{print $1/1024 " MB"}')
        echo "   Memory: $MEM"
    else
        echo "❌ Orchestrator: Not running"
    fi
else
    echo "❌ Orchestrator: No PID file found"
fi

# Check persistence
if [ -f "$PID_DIR/persistence.pid" ]; then
    PERSISTENCE_PID=$(cat "$PID_DIR/persistence.pid")
    if ps -p $PERSISTENCE_PID > /dev/null 2>&1; then
        echo "✅ Persistence: Running (PID: $PERSISTENCE_PID)"
    else
        echo "❌ Persistence: Not running"
    fi
else
    echo "❌ Persistence: No PID file found"
fi

# Check for Claude instances
echo ""
echo "📊 Claude Instances:"
CLAUDE_COUNT=$(ps aux | grep -E "claude" | grep -v grep | wc -l)
echo "   Active instances: $CLAUDE_COUNT"

# Check data files
if [ -d "$AICAN_HOME/data/claude_orchestrator" ]; then
    echo ""
    echo "📁 Data Files:"
    if [ -f "$AICAN_HOME/data/claude_orchestrator/deployment_state.json" ]; then
        echo "   ✓ Deployment state exists"
    fi
    if [ -f "$AICAN_HOME/data/persistence/agent_registry.json" ]; then
        echo "   ✓ Agent registry exists"
    fi
fi

# Recent logs
if [ -f "$AICAN_HOME/data/claude_orchestrator/orchestrator.log" ]; then
    echo ""
    echo "📝 Recent Log Entries:"
    tail -5 "$AICAN_HOME/data/claude_orchestrator/orchestrator.log" | sed 's/^/   /'
fi

echo ""
echo "=============================================="