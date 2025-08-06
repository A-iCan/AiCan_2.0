#!/bin/bash

echo "🛑 Stopping Real Workflow Automation System..."

# Stop services
for service in "real_n8n" "real_langgraph" "enhanced_bridge" "tu_agent"; do
    if [ -f "${service}.pid" ]; then
        PID=$(cat "${service}.pid")
        if kill "$PID" 2>/dev/null; then
            echo "✅ Stopped $service (PID: $PID)"
        else
            echo "⚠️ Process $PID for $service not found"
        fi
        rm -f "${service}.pid"
    fi
done

echo "All services stopped."
