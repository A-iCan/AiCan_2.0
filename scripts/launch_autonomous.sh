#!/bin/bash

# AiCan 2.0 Autonomous Agents - Background Launcher

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║     🤖 Launching AiCan 2.0 Autonomous Agents                 ║"
echo "║         Under Tu Agent Guidance (19,594+ IQ)                 ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

# Check if already running
if pgrep -f "autonomous_agents_simple.py" > /dev/null; then
    echo "✅ Autonomous agents are already running!"
    echo ""
    echo "📊 View logs: tail -f autonomous_agents_simple.log"
    echo "🛑 Stop agents: pkill -f autonomous_agents_simple.py"
    exit 0
fi

# Start in background
echo "🚀 Starting autonomous agents in background..."
nohup python3 autonomous_agents_simple.py > /dev/null 2>&1 &
PID=$!

# Wait a moment for initialization
sleep 2

# Check if running
if ps -p $PID > /dev/null; then
    echo "✅ Autonomous agents launched successfully!"
    echo ""
    echo "🤖 5 Agents now running autonomously:"
    echo "   • ResearchAgent - AI orchestration research (5 min intervals)"
    echo "   • OptimizationAgent - System optimization (10 min intervals)"
    echo "   • MonitoringAgent - Real-time monitoring (1 min intervals)"
    echo "   • SecurityAgent - Security scanning (2 min intervals)"
    echo "   • CoordinationAgent - Tu system coordination (3 min intervals)"
    echo ""
    echo "📝 Logs: tail -f autonomous_agents_simple.log"
    echo "📊 Dashboard: http://localhost:8501"
    echo "🛑 Stop: kill $PID"
    echo ""
    echo "✨ Agents are now operating under Tu's guidance!"
else
    echo "❌ Failed to start autonomous agents"
    exit 1
fi
