#!/bin/bash

# AiCan Agent Deployment Script
# Deploys all 5 required autonomous agents with proper persistence

echo "════════════════════════════════════════════════════════════════"
echo "     AiCan Autonomous Agent Deployment System v2.0"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
AICAN_DIR="/Users/nguythe/AiCan_2.0"
LOG_DIR="/var/tmp/aican_logs"
PID_DIR="/var/tmp/aican_pids"

# Create directories
mkdir -p "$LOG_DIR"
mkdir -p "$PID_DIR"

# Function to check if process is running
check_process() {
    local pid=$1
    if ps -p "$pid" > /dev/null 2>&1; then
        return 0
    else
        return 1
    fi
}

# Function to kill zombies
kill_zombies() {
    echo -e "${YELLOW}Cleaning up zombie processes...${NC}"
    ps aux | grep "ag06-controller" | grep -v grep | awk '{print $2}' | xargs -I {} kill -9 {} 2>/dev/null
    echo -e "${GREEN}✅ Zombie processes cleaned${NC}"
}

# Function to stop existing agents
stop_existing() {
    echo -e "${YELLOW}Stopping existing agents...${NC}"
    
    # Kill any existing AiCan agents
    pkill -f "aican.*agent" 2>/dev/null
    
    # Kill specific agent processes
    pkill -f "code-quality-researcher" 2>/dev/null
    pkill -f "workflow-manager" 2>/dev/null
    pkill -f "general-purpose" 2>/dev/null
    pkill -f "email-triage" 2>/dev/null
    pkill -f "notion-integration" 2>/dev/null
    
    echo -e "${GREEN}✅ Existing agents stopped${NC}"
}

# Function to deploy agents
deploy_agents() {
    echo -e "${YELLOW}Deploying AiCan autonomous agents...${NC}"
    
    cd "$AICAN_DIR"
    
    # Start the main agent system
    echo "Starting AiCan Agent Persistence Manager..."
    nohup python3 aican_autonomous_agents.py > "$LOG_DIR/aican_agents.log" 2>&1 &
    local main_pid=$!
    echo $main_pid > "$PID_DIR/aican_main.pid"
    
    # Wait for initialization
    sleep 3
    
    if check_process $main_pid; then
        echo -e "${GREEN}✅ Agent Persistence Manager started (PID: $main_pid)${NC}"
    else
        echo -e "${RED}❌ Failed to start Agent Persistence Manager${NC}"
        return 1
    fi
    
    return 0
}

# Function to verify deployment
verify_deployment() {
    echo -e "${YELLOW}Verifying deployment...${NC}"
    
    sleep 5  # Give agents time to initialize
    
    # Check registry
    if [ -f "/var/tmp/aican_agent_registry.json" ]; then
        echo -e "${GREEN}✅ Agent registry created${NC}"
        
        # Count active agents
        agent_count=$(python3 -c "
import json
try:
    with open('/var/tmp/aican_agent_registry.json') as f:
        data = json.load(f)
        print(len(data.get('agents', {})))
except:
    print(0)
")
        
        if [ "$agent_count" -eq 5 ]; then
            echo -e "${GREEN}✅ All 5 agents registered successfully${NC}"
        else
            echo -e "${YELLOW}⚠️  Only $agent_count/5 agents registered${NC}"
        fi
    else
        echo -e "${RED}❌ Agent registry not found${NC}"
    fi
    
    # Check processes
    echo ""
    echo "Active AiCan Processes:"
    ps aux | grep -E "aican.*agent" | grep -v grep | while read line; do
        echo "  ✅ $line" | cut -c1-100
    done
    
    return 0
}

# Function to show status
show_status() {
    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo "                    DEPLOYMENT STATUS"
    echo "════════════════════════════════════════════════════════════════"
    
    python3 aican_workflow_monitor.py 2>/dev/null || echo "Monitor not available"
}

# Main deployment flow
main() {
    echo "Step 1: Cleaning environment..."
    kill_zombies
    
    echo ""
    echo "Step 2: Stopping existing agents..."
    stop_existing
    
    echo ""
    echo "Step 3: Deploying new agents..."
    if deploy_agents; then
        echo ""
        echo "Step 4: Verifying deployment..."
        verify_deployment
        
        echo ""
        show_status
        
        echo ""
        echo "════════════════════════════════════════════════════════════════"
        echo -e "${GREEN}           DEPLOYMENT SUCCESSFUL!${NC}"
        echo "════════════════════════════════════════════════════════════════"
        echo ""
        echo "Monitoring Commands:"
        echo "  View status:     python3 $AICAN_DIR/aican_workflow_monitor.py"
        echo "  Live monitor:    python3 $AICAN_DIR/aican_workflow_monitor.py --continuous"
        echo "  View logs:       tail -f $LOG_DIR/aican_agents.log"
        echo ""
        echo "Agent Registry:    /var/tmp/aican_agent_registry.json"
        echo "Process ID File:   $PID_DIR/aican_main.pid"
        echo ""
    else
        echo ""
        echo -e "${RED}════════════════════════════════════════════════════════════════${NC}"
        echo -e "${RED}           DEPLOYMENT FAILED!${NC}"
        echo -e "${RED}════════════════════════════════════════════════════════════════${NC}"
        echo ""
        echo "Check logs at: $LOG_DIR/aican_agents.log"
        exit 1
    fi
}

# Handle command line arguments
case "$1" in
    stop)
        echo "Stopping all AiCan agents..."
        stop_existing
        kill_zombies
        echo "All agents stopped"
        ;;
    status)
        show_status
        ;;
    restart)
        echo "Restarting AiCan agents..."
        stop_existing
        kill_zombies
        sleep 2
        main
        ;;
    *)
        main
        ;;
esac