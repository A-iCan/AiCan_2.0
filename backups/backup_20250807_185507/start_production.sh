#!/bin/bash
# Production Startup Script for AiCan Workflow System

echo "Starting AiCan Workflow System - Production Environment"
echo "Version: 1.0.0"
echo "Environment: production"

# Set environment variables
export ENVIRONMENT=production
export VERSION=1.0.0
export PYTHONPATH=$PYTHONPATH:.

# Start services
echo "Starting Integrated Workflow System..."
python3 integrated_workflow_system.py &
INTEGRATED_PID=$!

echo "Starting LangGraph Orchestrator..."
python3 advanced_langgraph_orchestrator.py &
LANGGRAPH_PID=$!

echo "Starting Webhook Server..."
python3 webhook_configuration_system.py &
WEBHOOK_PID=$!

# Store PIDs for monitoring
echo "$INTEGRATED_PID" > integrated_workflow.pid
echo "$LANGGRAPH_PID" > langgraph_orchestrator.pid  
echo "$WEBHOOK_PID" > webhook_server.pid

echo "All services started successfully"
echo "Integrated Workflow System PID: $INTEGRATED_PID"
echo "LangGraph Orchestrator PID: $LANGGRAPH_PID"
echo "Webhook Server PID: $WEBHOOK_PID"

# Wait for services to be ready
sleep 5

echo "Production system is ready"
