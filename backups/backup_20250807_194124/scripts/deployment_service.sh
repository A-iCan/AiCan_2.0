#!/bin/bash
"""
Deployment Agent Service Startup Script
"""

# Set script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# Load environment variables
if [ -f "$PROJECT_ROOT/config/deployment.env" ]; then
    export $(cat "$PROJECT_ROOT/config/deployment.env" | grep -v '^#' | xargs)
fi

# Set Python path
export PYTHONPATH="$PROJECT_ROOT:$PYTHONPATH"

# Function to start deployment agent
start_agent() {
    echo "Starting Deployment Agent..."
    cd "$PROJECT_ROOT"
    python -m aican.agents.deployment_agent &
    echo $! > /tmp/deployment_agent.pid
    echo "Deployment Agent started with PID: $(cat /tmp/deployment_agent.pid)"
}

# Function to start deployment monitor
start_monitor() {
    echo "Starting Deployment Monitor..."
    cd "$PROJECT_ROOT"
    python -m aican.agents.deployment_monitor &
    echo $! > /tmp/deployment_monitor.pid
    echo "Deployment Monitor started with PID: $(cat /tmp/deployment_monitor.pid)"
}

# Function to start webhook server
start_webhook() {
    echo "Starting Deployment Webhook Server..."
    cd "$PROJECT_ROOT"
    python -m aican.agents.deployment_webhook &
    echo $! > /tmp/deployment_webhook.pid
    echo "Deployment Webhook Server started with PID: $(cat /tmp/deployment_webhook.pid)"
}

# Function to start scheduler
start_scheduler() {
    echo "Starting Deployment Scheduler..."
    cd "$PROJECT_ROOT"
    python -m aican.agents.deployment_scheduler &
    echo $! > /tmp/deployment_scheduler.pid
    echo "Deployment Scheduler started with PID: $(cat /tmp/deployment_scheduler.pid)"
}

# Function to stop all services
stop_all() {
    echo "Stopping all deployment services..."
    
    if [ -f /tmp/deployment_agent.pid ]; then
        kill $(cat /tmp/deployment_agent.pid) 2>/dev/null
        rm /tmp/deployment_agent.pid
    fi
    
    if [ -f /tmp/deployment_monitor.pid ]; then
        kill $(cat /tmp/deployment_monitor.pid) 2>/dev/null
        rm /tmp/deployment_monitor.pid
    fi
    
    if [ -f /tmp/deployment_webhook.pid ]; then
        kill $(cat /tmp/deployment_webhook.pid) 2>/dev/null
        rm /tmp/deployment_webhook.pid
    fi
    
    if [ -f /tmp/deployment_scheduler.pid ]; then
        kill $(cat /tmp/deployment_scheduler.pid) 2>/dev/null
        rm /tmp/deployment_scheduler.pid
    fi
    
    echo "All deployment services stopped"
}

# Function to check status
status() {
    echo "Deployment Services Status:"
    
    if [ -f /tmp/deployment_agent.pid ] && kill -0 $(cat /tmp/deployment_agent.pid) 2>/dev/null; then
        echo "  ✅ Deployment Agent: Running (PID: $(cat /tmp/deployment_agent.pid))"
    else
        echo "  ❌ Deployment Agent: Stopped"
    fi
    
    if [ -f /tmp/deployment_monitor.pid ] && kill -0 $(cat /tmp/deployment_monitor.pid) 2>/dev/null; then
        echo "  ✅ Deployment Monitor: Running (PID: $(cat /tmp/deployment_monitor.pid))"
    else
        echo "  ❌ Deployment Monitor: Stopped"
    fi
    
    if [ -f /tmp/deployment_webhook.pid ] && kill -0 $(cat /tmp/deployment_webhook.pid) 2>/dev/null; then
        echo "  ✅ Deployment Webhook: Running (PID: $(cat /tmp/deployment_webhook.pid))"
    else
        echo "  ❌ Deployment Webhook: Stopped"
    fi
    
    if [ -f /tmp/deployment_scheduler.pid ] && kill -0 $(cat /tmp/deployment_scheduler.pid) 2>/dev/null; then
        echo "  ✅ Deployment Scheduler: Running (PID: $(cat /tmp/deployment_scheduler.pid))"
    else
        echo "  ❌ Deployment Scheduler: Stopped"
    fi
}

# Main command handling
case "$1" in
    start)
        start_agent
        start_monitor
        start_webhook
        start_scheduler
        ;;
    stop)
        stop_all
        ;;
    restart)
        stop_all
        sleep 2
        start_agent
        start_monitor
        start_webhook
        start_scheduler
        ;;
    status)
        status
        ;;
    agent)
        start_agent
        ;;
    monitor)
        start_monitor
        ;;
    webhook)
        start_webhook
        ;;
    scheduler)
        start_scheduler
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status|agent|monitor|webhook|scheduler}"
        echo ""
        echo "Commands:"
        echo "  start     - Start all deployment services"
        echo "  stop      - Stop all deployment services"
        echo "  restart   - Restart all deployment services"
        echo "  status    - Show status of all services"
        echo "  agent     - Start only the deployment agent"
        echo "  monitor   - Start only the deployment monitor"
        echo "  webhook   - Start only the webhook server"
        echo "  scheduler - Start only the scheduler"
        exit 1
        ;;
esac
