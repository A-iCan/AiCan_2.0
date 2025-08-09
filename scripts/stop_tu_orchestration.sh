#!/bin/bash
# Tu Agent Orchestration Stop Script

echo "🛑 Stopping Tu Agent Orchestration System..."

if [ -f tu_agent.pid ]; then
    PID=$(cat tu_agent.pid)
    if ps -p $PID > /dev/null; then
        kill -SIGTERM $PID
        echo "✅ Sent termination signal to Tu Agent (PID: $PID)"
        
        # Wait for graceful shutdown
        for i in {1..10}; do
            if ! ps -p $PID > /dev/null; then
                echo "✅ Tu Agent Orchestration stopped gracefully"
                rm tu_agent.pid
                exit 0
            fi
            sleep 1
        done
        
        # Force kill if still running
        kill -SIGKILL $PID 2>/dev/null
        echo "⚠️  Tu Agent Orchestration force stopped"
    else
        echo "⚠️  Tu Agent process not found"
    fi
    rm -f tu_agent.pid
else
    echo "❌ Tu Agent PID file not found"
    
    # Try to find and kill by process name
    pkill -f "activate_tu_orchestration.py"
    echo "✅ Attempted to stop Tu Agent by process name"
fi
