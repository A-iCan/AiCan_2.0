#!/bin/bash
#
# Claude Code Orchestrator Production Startup Script
# Automatically deploys and manages multiple Claude Code instances
#

echo "=============================================="
echo "Starting Claude Code Orchestrator System"
echo "=============================================="

# Set environment
export AICAN_HOME="/Users/nguythe/AiCan_2.0"
export PYTHONPATH="$AICAN_HOME:$PYTHONPATH"
export CLAUDE_ORCHESTRATOR_LOG="$AICAN_HOME/data/claude_orchestrator/orchestrator.log"

# Create required directories
mkdir -p "$AICAN_HOME/data/claude_orchestrator"
mkdir -p "$AICAN_HOME/data/persistence"
mkdir -p "$AICAN_HOME/data/claude_orchestrator/instances"
mkdir -p "$AICAN_HOME/data/claude_orchestrator/worktrees"

# Check if already running
if pgrep -f "deploy_claude_orchestrator.py" > /dev/null; then
    echo "⚠️  Claude Orchestrator is already running!"
    echo "Run ./stop_claude_orchestrator.sh first to stop it."
    exit 1
fi

# Start persistence system first
echo "🔄 Starting persistence system..."
python3 "$AICAN_HOME/agent_persistence_system.py" &
PERSISTENCE_PID=$!
sleep 2

# Start Claude Code Orchestrator
echo "🚀 Deploying Claude Code Orchestrator..."
nohup python3 "$AICAN_HOME/deploy_claude_orchestrator.py" > "$CLAUDE_ORCHESTRATOR_LOG" 2>&1 &
ORCHESTRATOR_PID=$!

# Save PIDs for management
echo "$PERSISTENCE_PID" > "$AICAN_HOME/data/claude_orchestrator/persistence.pid"
echo "$ORCHESTRATOR_PID" > "$AICAN_HOME/data/claude_orchestrator/orchestrator.pid"

# Wait for initialization
echo "⏳ Waiting for system initialization..."
sleep 5

# Check status
if ps -p $ORCHESTRATOR_PID > /dev/null; then
    echo "✅ Claude Code Orchestrator started successfully!"
    echo ""
    echo "📊 System Information:"
    echo "   • Orchestrator PID: $ORCHESTRATOR_PID"
    echo "   • Persistence PID: $PERSISTENCE_PID"
    echo "   • Log file: $CLAUDE_ORCHESTRATOR_LOG"
    echo "   • Max instances: 4"
    echo "   • Status: Running"
    echo ""
    echo "📝 Available Commands:"
    echo "   • View logs: tail -f $CLAUDE_ORCHESTRATOR_LOG"
    echo "   • Check status: ./status_claude_orchestrator.sh"
    echo "   • Stop system: ./stop_claude_orchestrator.sh"
    echo "   • Monitor: ./monitor_claude_orchestrator.sh"
    echo ""
    echo "🎯 Ready to handle multiple Claude Code instances!"
else
    echo "❌ Failed to start Claude Code Orchestrator"
    echo "Check logs at: $CLAUDE_ORCHESTRATOR_LOG"
    exit 1
fi