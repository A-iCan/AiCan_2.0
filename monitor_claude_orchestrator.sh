#!/bin/bash
#
# Claude Code Orchestrator Real-time Monitor
#

AICAN_HOME="/Users/nguythe/AiCan_2.0"
LOG_FILE="$AICAN_HOME/data/claude_orchestrator/orchestrator.log"

clear
echo "=============================================="
echo "Claude Code Orchestrator - Live Monitor"
echo "Press Ctrl+C to exit"
echo "=============================================="

# Function to display status
show_status() {
    echo -e "\n📊 System Status ($(date '+%H:%M:%S')):"
    
    # Check orchestrator
    if [ -f "$AICAN_HOME/data/claude_orchestrator/orchestrator.pid" ]; then
        ORCHESTRATOR_PID=$(cat "$AICAN_HOME/data/claude_orchestrator/orchestrator.pid")
        if ps -p $ORCHESTRATOR_PID > /dev/null 2>&1; then
            echo "  ✅ Orchestrator: Running"
            CPU=$(ps -o %cpu= -p $ORCHESTRATOR_PID)
            MEM=$(ps -o rss= -p $ORCHESTRATOR_PID | awk '{print $1/1024}')
            echo "     CPU: ${CPU}% | Memory: ${MEM} MB"
        else
            echo "  ❌ Orchestrator: Stopped"
        fi
    fi
    
    # Count Claude instances
    CLAUDE_COUNT=$(ps aux | grep -E "claude" | grep -v grep | wc -l)
    echo "  🤖 Claude Instances: $CLAUDE_COUNT/4"
    
    # Task queue size (if available)
    if [ -f "$AICAN_HOME/data/claude_orchestrator/deployment_state.json" ]; then
        INSTANCES=$(python3 -c "import json; data=json.load(open('$AICAN_HOME/data/claude_orchestrator/deployment_state.json')); print(data.get('instances', 0))" 2>/dev/null || echo "0")
        echo "  📋 Configured Instances: $INSTANCES"
    fi
    
    echo -e "\n📝 Recent Activity:"
}

# Monitor loop
while true; do
    clear
    echo "=============================================="
    echo "Claude Code Orchestrator - Live Monitor"
    echo "Press Ctrl+C to exit"
    echo "=============================================="
    
    show_status
    
    if [ -f "$LOG_FILE" ]; then
        echo ""
        tail -10 "$LOG_FILE" | grep -E "(Spawned|Terminated|distributed|Task|ERROR|WARNING)" | tail -5
    fi
    
    sleep 5
done