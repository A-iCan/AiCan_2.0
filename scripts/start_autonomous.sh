#!/bin/bash

# AiCan 2.0 Autonomous Agent Launcher
# Starts all agents running autonomously under Tu Agent guidance

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║          🚀 AiCan 2.0 Autonomous Agent Launcher              ║"
echo "║               Tu Agent Orchestration System                  ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

# Check if already running
if pgrep -f "run_autonomous_agents.py" > /dev/null; then
    echo "⚠️  Autonomous agents already running!"
    echo "To check status: python3 run_autonomous_agents.py --status"
    exit 1
fi

# Start in background with logging
echo "🤖 Starting autonomous agents under Tu guidance..."
echo "📝 Logs will be written to: autonomous_agents.log"
echo ""

# Run in production mode by default
nohup python3 run_autonomous_agents.py --mode production > autonomous_startup.log 2>&1 &

# Get the PID
PID=$!
echo "✅ Autonomous agents started with PID: $PID"
echo ""

# Wait a moment for initialization
sleep 3

# Check if still running
if ps -p $PID > /dev/null; then
    echo "🎯 Agents are now running autonomously!"
    echo ""
    echo "📊 Monitor status with:"
    echo "   python3 run_autonomous_agents.py --status"
    echo ""
    echo "📋 View logs with:"
    echo "   tail -f autonomous_agents.log"
    echo ""
    echo "🛑 Stop agents with:"
    echo "   kill $PID"
    echo ""
    echo "🖥️  Dashboard available at:"
    echo "   http://localhost:8501"
else
    echo "❌ Failed to start autonomous agents"
    echo "Check autonomous_startup.log for errors"
    exit 1
fi
