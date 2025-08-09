#!/bin/bash
# Health Check Script for AiCan Workflow System

echo "Checking AiCan Workflow System Health..."

HEALTHY=true

# Check if PID files exist and processes are running
if [ -f "integrated_workflow.pid" ]; then
    PID=$(cat integrated_workflow.pid)
    if ! ps -p $PID > /dev/null; then
        echo "❌ Integrated Workflow System not running"
        HEALTHY=false
    else
        echo "✅ Integrated Workflow System running (PID: $PID)"
    fi
else
    echo "❌ Integrated Workflow System PID file not found"
    HEALTHY=false
fi

if [ -f "langgraph_orchestrator.pid" ]; then
    PID=$(cat langgraph_orchestrator.pid)
    if ! ps -p $PID > /dev/null; then
        echo "❌ LangGraph Orchestrator not running"
        HEALTHY=false
    else
        echo "✅ LangGraph Orchestrator running (PID: $PID)"
    fi
else
    echo "❌ LangGraph Orchestrator PID file not found"
    HEALTHY=false
fi

if [ -f "webhook_server.pid" ]; then
    PID=$(cat webhook_server.pid)
    if ! ps -p $PID > /dev/null; then
        echo "❌ Webhook Server not running"
        HEALTHY=false
    else
        echo "✅ Webhook Server running (PID: $PID)"
    fi
else
    echo "❌ Webhook Server PID file not found"
    HEALTHY=false
fi

if [ "$HEALTHY" = true ]; then
    echo "🎉 System is healthy"
    exit 0
else
    echo "⚠️ System has issues"
    exit 1
fi
