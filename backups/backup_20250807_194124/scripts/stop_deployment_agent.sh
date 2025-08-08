#!/bin/bash

# Deployment Agent Stop Script
# This script stops the deployment agent and all related services

set -e

echo "🛑 Stopping AiCan Deployment Agent System..."

# Stop deployment agent service
if [ -f ".deployment_agent.pid" ]; then
    DEPLOYMENT_PID=$(cat .deployment_agent.pid)
    if kill -0 $DEPLOYMENT_PID 2>/dev/null; then
        echo "🔄 Stopping Deployment Agent Service (PID: $DEPLOYMENT_PID)..."
        kill $DEPLOYMENT_PID
        echo "✅ Deployment Agent Service stopped"
    else
        echo "⚠️  Deployment Agent Service not running"
    fi
    rm -f .deployment_agent.pid
else
    echo "⚠️  No deployment agent PID file found"
fi

# Stop workflow integration
if [ -f ".deployment_workflow.pid" ]; then
    WORKFLOW_PID=$(cat .deployment_workflow.pid)
    if kill -0 $WORKFLOW_PID 2>/dev/null; then
        echo "🔄 Stopping Deployment Workflow Integration (PID: $WORKFLOW_PID)..."
        kill $WORKFLOW_PID
        echo "✅ Deployment Workflow Integration stopped"
    else
        echo "⚠️  Deployment Workflow Integration not running"
    fi
    rm -f .deployment_workflow.pid
else
    echo "⚠️  No workflow integration PID file found"
fi

# Clean up any remaining processes
pkill -f "deployment_service.py" 2>/dev/null || true
pkill -f "deployment_integration.py" 2>/dev/null || true

echo "🎉 Deployment Agent System stopped successfully!"
