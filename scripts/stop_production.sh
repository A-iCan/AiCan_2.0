#!/bin/bash
# Production Shutdown Script for AiCan Workflow System

echo "Shutting down AiCan Workflow System..."

# Read PIDs and kill processes gracefully
if [ -f "integrated_workflow.pid" ]; then
    PID=$(cat integrated_workflow.pid)
    if ps -p $PID > /dev/null; then
        echo "Stopping Integrated Workflow System (PID: $PID)"
        kill -TERM $PID
        wait $PID 2>/dev/null
    fi
    rm integrated_workflow.pid
fi

if [ -f "langgraph_orchestrator.pid" ]; then
    PID=$(cat langgraph_orchestrator.pid)
    if ps -p $PID > /dev/null; then
        echo "Stopping LangGraph Orchestrator (PID: $PID)"
        kill -TERM $PID
        wait $PID 2>/dev/null
    fi
    rm langgraph_orchestrator.pid
fi

if [ -f "webhook_server.pid" ]; then
    PID=$(cat webhook_server.pid)
    if ps -p $PID > /dev/null; then
        echo "Stopping Webhook Server (PID: $PID)"
        kill -TERM $PID
        wait $PID 2>/dev/null
    fi
    rm webhook_server.pid
fi

echo "All services stopped successfully"
