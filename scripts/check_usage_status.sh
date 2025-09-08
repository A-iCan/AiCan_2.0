#!/bin/bash

# Check Usage Monitor Status

AICAN_ROOT="/Users/nguythe/AiCan_2.0"

echo "📊 AiCan Usage Limit Monitor Status"
echo "==================================="
echo ""

# Check if monitor is running
MONITOR_PID=$(pgrep -f "usage_limit_monitor_standalone")
if [ -n "$MONITOR_PID" ]; then
    echo "✅ Monitor Status: RUNNING (PID: $MONITOR_PID)"
else
    echo "❌ Monitor Status: NOT RUNNING"
fi

# Check state file
if [ -f "$AICAN_ROOT/data/usage_monitor_state.json" ]; then
    echo ""
    echo "📋 Current State:"
    cat "$AICAN_ROOT/data/usage_monitor_state.json" | python3 -m json.tool
fi

# Check pause marker
if [ -f "$AICAN_ROOT/data/agents_paused.marker" ]; then
    echo ""
    echo "⚠️ AGENTS PAUSED DUE TO USAGE LIMIT"
    cat "$AICAN_ROOT/data/agents_paused.marker" | python3 -m json.tool
fi

# Show recent logs
echo ""
echo "📜 Recent Log Entries:"
tail -5 "$AICAN_ROOT/logs/monitoring/usage_limit_monitor.log" 2>/dev/null || echo "No logs available"

echo ""
echo "🔍 Active Agents:"
ps aux | grep -E "(deployment_monitor|task_processor|streamlit)" | grep -v grep | wc -l | xargs echo "   Total running:"
