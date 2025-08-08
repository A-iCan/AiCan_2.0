#!/bin/bash
# Persistent Production Stop Script for AiCan Workflow System
# Version: 2.0.0

echo "🛑 Stopping AiCan Persistent Workflow System"
echo "============================================================"

# Function to stop service gracefully
stop_service() {
    local service_name=$1
    local pid_file=$2
    
    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        echo "🔄 Stopping $service_name (PID: $pid)..."
        
        if ps -p "$pid" > /dev/null 2>&1; then
            # Send SIGTERM for graceful shutdown
            kill -TERM "$pid" 2>/dev/null
            
            # Wait up to 10 seconds for graceful shutdown
            local count=0
            while [ $count -lt 10 ] && ps -p "$pid" > /dev/null 2>&1; do
                sleep 1
                count=$((count + 1))
                echo -n "."
            done
            
            # If still running, force kill
            if ps -p "$pid" > /dev/null 2>&1; then
                echo ""
                echo "   ⚠️  Graceful shutdown timeout, forcing termination..."
                kill -KILL "$pid" 2>/dev/null
                sleep 1
            fi
            
            # Check final status
            if ps -p "$pid" > /dev/null 2>&1; then
                echo "   ❌ Failed to stop $service_name"
                return 1
            else
                echo ""
                echo "   ✅ $service_name stopped successfully"
                rm -f "$pid_file"
                return 0
            fi
        else
            echo "   ⚠️  Process not running, removing stale PID file"
            rm -f "$pid_file"
            return 0
        fi
    else
        echo "   ℹ️  No PID file found for $service_name"
        return 0
    fi
}

# Stop all services
echo "📋 Stopping Services:"
echo ""

STOPPED_COUNT=0

# Stop Webhook Server
stop_service "Webhook Server" "persistent_webhook_server.pid" && STOPPED_COUNT=$((STOPPED_COUNT + 1))

# Stop Orchestrator Server
stop_service "Orchestrator Server" "persistent_orchestrator_server.pid" && STOPPED_COUNT=$((STOPPED_COUNT + 1))

# Stop Workflow Server
stop_service "Workflow Server" "persistent_workflow_server.pid" && STOPPED_COUNT=$((STOPPED_COUNT + 1))

echo ""
echo "🧹 Additional Cleanup:"

# Kill any processes still using our ports
echo "   🔌 Cleaning up port bindings..."
for port in 8000 8001 8080 9090; do
    if lsof -ti:$port > /dev/null 2>&1; then
        echo "      • Cleaning up port $port..."
        lsof -ti:$port | xargs kill -9 2>/dev/null || true
    fi
done

# Clean up any remaining Python processes for our services
echo "   🐍 Cleaning up service processes..."
pkill -f "persistent_integrated_workflow_server.py" 2>/dev/null || true
pkill -f "persistent_langgraph_orchestrator_server.py" 2>/dev/null || true  
pkill -f "persistent_webhook_server.py" 2>/dev/null || true

sleep 2

echo ""
echo "🔍 Verification:"

# Verify all services are stopped
STILL_RUNNING=0

for port in 8000 8001 8080; do
    if lsof -ti:$port > /dev/null 2>&1; then
        echo "   ⚠️  Port $port still in use"
        STILL_RUNNING=$((STILL_RUNNING + 1))
    else
        echo "   ✅ Port $port available"
    fi
done

# Remove coordination file
if [ -f "parallel_work_coordination.json" ]; then
    echo "   🤝 Removing coordination file..."
    rm -f "parallel_work_coordination.json"
fi

echo ""
echo "============================================================"
echo "🎯 Shutdown Summary:"
echo "   Services Stopped: $STOPPED_COUNT/3"

if [ $STILL_RUNNING -eq 0 ]; then
    echo "   Overall Status: ✅ CLEAN SHUTDOWN COMPLETE"
    echo ""
    echo "💡 System Information:"
    echo "   • All services stopped successfully"
    echo "   • All ports released"
    echo "   • PID files cleaned up"
    echo "   • Ready for restart: ./persistent_production_start.sh"
    echo ""
    echo "✅ System shutdown completed successfully!"
    
else
    echo "   Overall Status: ⚠️  PARTIAL SHUTDOWN ($STILL_RUNNING ports still in use)"
    echo ""
    echo "🔧 Manual Cleanup:"
    echo "   • Check remaining processes: lsof -i :8000-8080"
    echo "   • Force cleanup if needed: sudo fuser -k 8000/tcp 8001/tcp 8080/tcp"
fi

echo "============================================================"

# Return appropriate exit code
if [ $STILL_RUNNING -eq 0 ]; then
    exit 0
else
    exit 1
fi