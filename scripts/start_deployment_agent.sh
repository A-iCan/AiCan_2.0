#!/bin/bash

# Deployment Agent Startup Script
# This script starts the deployment agent and all related services

set -e

echo "🚀 Starting AiCan Deployment Agent System..."

# Check if we're in the right directory
if [ ! -f "pyproject.toml" ]; then
    echo "❌ Error: Must run from AiCan_2.0 root directory"
    exit 1
fi

# Create necessary directories
echo "📁 Creating deployment directories..."
mkdir -p logs/deployment
mkdir -p logs/workflow  
mkdir -p logs/orchestrator
mkdir -p logs/notion
mkdir -p data/deployments

# Load environment variables
if [ -f ".env.deployment" ]; then
    echo "🔧 Loading deployment environment..."
    export $(cat .env.deployment | grep -v '^#' | xargs)
fi

# Start the deployment agent service
echo "🔄 Starting Deployment Agent Service..."
python scripts/deployment_service.py &
DEPLOYMENT_PID=$!

echo "✅ Deployment Agent Service started (PID: $DEPLOYMENT_PID)"

# Start the workflow integration
echo "🔄 Starting Deployment Workflow Integration..."
python -c "
import asyncio
from aican.workflows.deployment_integration import DeploymentWorkflowIntegration

async def start_integration():
    integration = DeploymentWorkflowIntegration()
    await integration.monitor_workflow_signals()

asyncio.run(start_integration())
" &
WORKFLOW_PID=$!

echo "✅ Deployment Workflow Integration started (PID: $WORKFLOW_PID)"

# Save PIDs for cleanup
echo $DEPLOYMENT_PID > .deployment_agent.pid
echo $WORKFLOW_PID > .deployment_workflow.pid

echo "🎉 Deployment Agent System started successfully!"
echo ""
echo "📊 Services:"
echo "   - Deployment Agent: PID $DEPLOYMENT_PID"
echo "   - Workflow Integration: PID $WORKFLOW_PID"
echo ""
echo "📝 Log files:"
echo "   - Deployment logs: logs/deployment/"
echo "   - Service log: logs/deployment/deployment_service.log"
echo ""
echo "🛑 To stop all services, run: ./scripts/stop_deployment_agent.sh"

# Wait for interrupt
trap 'echo "🛑 Stopping services..."; kill $DEPLOYMENT_PID $WORKFLOW_PID; rm -f .deployment_agent.pid .deployment_workflow.pid; exit 0' INT

wait
