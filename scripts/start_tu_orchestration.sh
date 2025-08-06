#!/bin/bash
# Tu Agent Orchestration Launch Script

echo "🚀 Starting Tu Agent Orchestration System..."

# Set environment
export PYTHONPATH="/Users/nguythe/AiCan_2.0:$PYTHONPATH"
export TU_AGENT_LOG_LEVEL="INFO"

# Check if already running
if pgrep -f "activate_tu_orchestration.py" > /dev/null; then
    echo "⚠️  Tu Agent Orchestration is already running"
    exit 1
fi

# Start the orchestration system
nohup python3 activate_tu_orchestration.py > logs/tu_agent/orchestration.log 2>&1 &
TU_PID=$!

echo "✅ Tu Agent Orchestration started (PID: $TU_PID)"
echo $TU_PID > tu_agent.pid

# Wait for initialization
sleep 5

# Check if running
if ps -p $TU_PID > /dev/null; then
    echo "✅ Tu Agent Orchestration is running successfully"
    echo ""
    echo "📊 Monitor logs: tail -f logs/tu_agent/orchestration.log"
    echo "🛑 Stop service: ./stop_tu_orchestration.sh"
else
    echo "❌ Tu Agent Orchestration failed to start"
    echo "Check logs: cat logs/tu_agent/orchestration.log"
    exit 1
fi
