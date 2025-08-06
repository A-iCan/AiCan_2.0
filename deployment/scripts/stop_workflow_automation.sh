#!/bin/bash

echo "🛑 Stopping Workflow Automation Services..."

# Stop n8n simulator
if [ -f n8n_simulator.pid ]; then
    kill $(cat n8n_simulator.pid) 2>/dev/null
    rm n8n_simulator.pid
    echo "✅ n8n Simulator stopped"
fi

# Stop LangGraph server
if [ -f langgraph_server.pid ]; then
    kill $(cat langgraph_server.pid) 2>/dev/null
    rm langgraph_server.pid
    echo "✅ LangGraph Server stopped"
fi

# Stop Bridge server
if [ -f bridge_server.pid ]; then
    kill $(cat bridge_server.pid) 2>/dev/null
    rm bridge_server.pid
    echo "✅ Bridge Server stopped"
fi

echo "All services stopped."
