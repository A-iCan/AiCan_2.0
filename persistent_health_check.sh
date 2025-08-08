#!/bin/bash
# Persistent Health Check Script for AiCan Workflow System
# Version: 2.0.0

echo "🔍 AiCan Persistent Workflow System - Health Check"
echo "============================================================"

# Health check function
check_health() {
    local url=$1
    local service=$2
    local pid_file=$3
    
    # Check if PID file exists and process is running
    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            echo -n "   Process: ✅ Running (PID: $pid) | "
        else
            echo -n "   Process: ❌ Not Running (Stale PID: $pid) | "
        fi
    else
        echo -n "   Process: ❌ No PID file | "
    fi
    
    # Check HTTP health endpoint
    if curl -s -f "$url" > /dev/null 2>&1; then
        echo "HTTP: ✅ Healthy"
        return 0
    else
        echo "HTTP: ❌ Not Responding"
        return 1
    fi
}

# Check all services
echo "📋 Service Health Status:"
echo ""

WORKFLOW_OK=0
ORCHESTRATOR_OK=0
WEBHOOK_OK=0

echo "🔧 Workflow Server (Port 8000):"
check_health "http://localhost:8000/health" "Workflow Server" "persistent_workflow_server.pid" && WORKFLOW_OK=1

echo ""
echo "🧠 Orchestrator Server (Port 8001):"
check_health "http://localhost:8001/health" "Orchestrator Server" "persistent_orchestrator_server.pid" && ORCHESTRATOR_OK=1

echo ""
echo "🪝 Webhook Server (Port 8080):"
check_health "http://localhost:8080/health" "Webhook Server" "persistent_webhook_server.pid" && WEBHOOK_OK=1

TOTAL_OK=$((WORKFLOW_OK + ORCHESTRATOR_OK + WEBHOOK_OK))

echo ""
echo "============================================================"
echo "🎯 Overall System Status: $TOTAL_OK/3 Services Healthy"

if [ $TOTAL_OK -eq 3 ]; then
    echo "   Status: ✅ ALL SERVICES OPERATIONAL"
    
    # Test API endpoints
    echo ""
    echo "🧪 API Endpoint Testing:"
    
    # Test workflow server
    if curl -s "http://localhost:8000/status" | grep -q "Persistent Integrated Workflow Server"; then
        echo "   ✅ Workflow API: Responding"
    else
        echo "   ⚠️  Workflow API: Limited response"
    fi
    
    # Test orchestrator server  
    if curl -s "http://localhost:8001/status" | grep -q "Persistent LangGraph Orchestrator Server"; then
        echo "   ✅ Orchestrator API: Responding"
    else
        echo "   ⚠️  Orchestrator API: Limited response"  
    fi
    
    # Test webhook server
    if curl -s "http://localhost:8080/status" | grep -q "Persistent Webhook Server"; then
        echo "   ✅ Webhook API: Responding"
    else
        echo "   ⚠️  Webhook API: Limited response"
    fi
    
    echo ""
    echo "🎉 System is healthy and ready for production workloads!"
    
elif [ $TOTAL_OK -gt 0 ]; then
    echo "   Status: ⚠️  PARTIAL OPERATION ($TOTAL_OK/3 services)"
    echo ""
    echo "🔧 Suggested Actions:"
    echo "   • Restart failed services: ./persistent_production_start.sh"
    echo "   • Check logs: tail -f logs/production/*.log"
    echo "   • Verify dependencies: pip3 install aiohttp aiohttp-cors"
    
else
    echo "   Status: ❌ SYSTEM DOWN (0/3 services)"
    echo ""
    echo "🚨 Critical Actions Needed:"
    echo "   • Start system: ./persistent_production_start.sh"
    echo "   • Check system resources: df -h && free -h"
    echo "   • Verify network: netstat -tulpn | grep :800"
fi

# Show resource usage
echo ""
echo "📊 System Resources:"
if command -v free > /dev/null 2>&1; then
    MEMORY_USAGE=$(free | grep Mem | awk '{printf "%.1f", $3/$2 * 100.0}')
    echo "   Memory Usage: ${MEMORY_USAGE}%"
fi

if command -v df > /dev/null 2>&1; then
    DISK_USAGE=$(df / | tail -1 | awk '{print $5}')
    echo "   Disk Usage: ${DISK_USAGE}"
fi

# Show uptime if available
if [ -f "persistent_workflow_server.pid" ]; then
    WORKFLOW_PID=$(cat persistent_workflow_server.pid)
    if ps -p "$WORKFLOW_PID" > /dev/null 2>&1; then
        echo "   System Uptime: $(ps -o etime= -p "$WORKFLOW_PID" | tr -d ' ')"
    fi
fi

echo "============================================================"

# Return appropriate exit code
if [ $TOTAL_OK -eq 3 ]; then
    exit 0
else
    exit 1
fi