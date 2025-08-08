#!/bin/bash
# Persistent Production Startup Script for AiCan Workflow System
# Version: 2.0.0 - Production-ready with persistent servers

echo "🚀 Starting AiCan Persistent Workflow System - Production Environment"
echo "Version: 2.0.0"
echo "Environment: production"
echo "============================================================"

# Set environment variables
export ENVIRONMENT=production
export VERSION=2.0.0
export PYTHONPATH=$PYTHONPATH:.

# Install required dependencies
echo "📦 Installing required dependencies..."
pip3 install aiohttp aiohttp-cors > /dev/null 2>&1

# Create logs directory
mkdir -p logs/production

# Kill any existing processes on our ports to avoid conflicts
echo "🧹 Cleaning up existing processes..."
lsof -ti:8000 | xargs kill -9 2>/dev/null || true
lsof -ti:8001 | xargs kill -9 2>/dev/null || true
lsof -ti:8080 | xargs kill -9 2>/dev/null || true
lsof -ti:9090 | xargs kill -9 2>/dev/null || true

sleep 2

echo "🏁 Starting persistent services..."

# Start Persistent Integrated Workflow Server
echo "   ⚡ Starting Persistent Integrated Workflow Server (Port 8000)..."
nohup python3 persistent_integrated_workflow_server.py > logs/production/workflow_server.log 2>&1 &
WORKFLOW_PID=$!
echo "      • PID: $WORKFLOW_PID"

# Start Persistent LangGraph Orchestrator Server  
echo "   ⚡ Starting Persistent LangGraph Orchestrator Server (Port 8001)..."
nohup python3 persistent_langgraph_orchestrator_server.py > logs/production/orchestrator_server.log 2>&1 &
ORCHESTRATOR_PID=$!
echo "      • PID: $ORCHESTRATOR_PID"

# Start Persistent Webhook Server
echo "   ⚡ Starting Persistent Webhook Server (Port 8080)..."
nohup python3 persistent_webhook_server.py > logs/production/webhook_server.log 2>&1 &
WEBHOOK_PID=$!
echo "      • PID: $WEBHOOK_PID"

# Store PIDs for monitoring
echo "$WORKFLOW_PID" > persistent_workflow_server.pid
echo "$ORCHESTRATOR_PID" > persistent_orchestrator_server.pid  
echo "$WEBHOOK_PID" > persistent_webhook_server.pid

echo ""
echo "📋 Service Status:"
echo "   • Persistent Workflow Server PID: $WORKFLOW_PID"
echo "   • Persistent Orchestrator Server PID: $ORCHESTRATOR_PID"
echo "   • Persistent Webhook Server PID: $WEBHOOK_PID"

# Wait for services to start
echo ""
echo "⏳ Waiting for services to initialize..."
sleep 5

echo ""
echo "🔍 Verifying service health..."

# Health check function
check_health() {
    local url=$1
    local service=$2
    
    if curl -s -f "$url" > /dev/null 2>&1; then
        echo "   ✅ $service: HEALTHY"
        return 0
    else
        echo "   ❌ $service: NOT RESPONDING"
        return 1
    fi
}

# Check all services
WORKFLOW_OK=0
ORCHESTRATOR_OK=0
WEBHOOK_OK=0

check_health "http://localhost:8000/health" "Workflow Server" && WORKFLOW_OK=1
check_health "http://localhost:8001/health" "Orchestrator Server" && ORCHESTRATOR_OK=1
check_health "http://localhost:8080/health" "Webhook Server" && WEBHOOK_OK=1

TOTAL_OK=$((WORKFLOW_OK + ORCHESTRATOR_OK + WEBHOOK_OK))

echo ""
echo "🎯 Production System Status:"
echo "============================================================"
echo "   Services Running: $TOTAL_OK/3"

if [ $TOTAL_OK -eq 3 ]; then
    echo "   Overall Status: ✅ ALL SERVICES OPERATIONAL"
    echo ""
    echo "🔗 Access Points:"
    echo "   • Workflow API:     http://localhost:8000"
    echo "   • Orchestrator API: http://localhost:8001"
    echo "   • Webhook API:      http://localhost:8080"
    echo ""
    echo "🔧 Management Commands:"
    echo "   • Health Check:     ./persistent_health_check.sh"
    echo "   • Stop Services:    ./persistent_production_stop.sh"
    echo "   • View Logs:        tail -f logs/production/*.log"
    echo ""
    echo "✅ Production system is ready and fully operational!"
    
    # Create parallel work coordination file
    echo "🤝 Setting up parallel work coordination..."
    cat > parallel_work_coordination.json << EOF
{
  "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%S.%fZ")",
  "system_status": "operational",
  "services": {
    "workflow_server": {
      "pid": $WORKFLOW_PID,
      "port": 8000,
      "status": "running",
      "endpoint": "http://localhost:8000"
    },
    "orchestrator_server": {
      "pid": $ORCHESTRATOR_PID,
      "port": 8001,
      "status": "running", 
      "endpoint": "http://localhost:8001"
    },
    "webhook_server": {
      "pid": $WEBHOOK_PID,
      "port": 8080,
      "status": "running",
      "endpoint": "http://localhost:8080"
    }
  },
  "work_coordination": {
    "primary_claude": "workflow_integration_focus",
    "secondary_claude": "monitoring_and_optimization_focus",
    "shared_resources": [
      "persistent_workflow_server.py",
      "persistent_langgraph_orchestrator_server.py", 
      "persistent_webhook_server.py"
    ],
    "coordination_method": "api_based_communication"
  },
  "parallel_work_setup": "ready"
}
EOF
    
    echo "   📄 Coordination file: parallel_work_coordination.json"
    echo ""
    echo "🎉 System ready for parallel Claude Code work!"
    
else
    echo "   Overall Status: ⚠️  PARTIAL DEPLOYMENT ($TOTAL_OK/3 services)"
    echo ""
    echo "🔧 Troubleshooting:"
    echo "   • Check logs: tail -f logs/production/*.log"
    echo "   • Verify dependencies: pip3 install aiohttp aiohttp-cors"
    echo "   • Check port availability: lsof -i :8000-8080"
    exit 1
fi

echo "============================================================"