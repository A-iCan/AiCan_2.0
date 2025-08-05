#!/bin/bash
# Start refactored architecture

echo "🚀 Starting Refactored Architecture..."

# Kill any existing instances
pkill -f run_tu_orchestrator.py 2>/dev/null
pkill -f run_notion_agent.py 2>/dev/null

# Start Tu Orchestrator
echo "Starting Tu Master Orchestrator..."
python3 /Users/nguythe/AiCan_2.0/run_tu_orchestrator.py > /Users/nguythe/AiCan_2.0/logs/tu_orchestrator.log 2>&1 &
echo "Tu PID: $!"

# Start Notion Agent
echo "Starting Notion Integration Agent..."
python3 /Users/nguythe/AiCan_2.0/run_notion_agent.py > /Users/nguythe/AiCan_2.0/logs/notion_agent.log 2>&1 &
echo "Notion PID: $!"

# Wait and check status
sleep 3
python3 /Users/nguythe/AiCan_2.0/monitor_refactored.py

echo "✅ Refactored architecture started!"
