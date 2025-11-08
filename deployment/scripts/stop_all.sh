#!/bin/bash
# Stop all AiCan services

echo "Stopping AiCan 2.0 services..."

pkill -f "tu_agent_supervisor" || true
pkill -f "deploy_code_improver" || true
pkill -f "code_quality_dashboard" || true
pkill -f "system_monitor" || true

echo "All services stopped."
