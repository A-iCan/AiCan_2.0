#!/bin/bash

# OpenAI Deployment Launch Script
# Deploys and monitors OpenAI integration with persistence

echo "========================================="
echo "OpenAI Deployment System Launcher"
echo "========================================="
echo "Time: $(date)"
echo ""

# Configuration
SCRIPT_DIR="/Users/nguythe/AiCan_2.0"
LOG_DIR="$SCRIPT_DIR/logs/openai_deployment"
STATUS_FILE="$SCRIPT_DIR/openai_deployment_status.json"

# Create directories
mkdir -p "$LOG_DIR"

# Function to check dependencies
check_dependencies() {
    echo "Checking dependencies..."
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        echo "❌ Python3 not found"
        exit 1
    fi
    
    # Check for required files
    if [ ! -f "$SCRIPT_DIR/agent_persistence_system.py" ]; then
        echo "❌ Agent persistence system not found"
        exit 1
    fi
    
    if [ ! -f "$SCRIPT_DIR/deploy_openai_system.py" ]; then
        echo "❌ OpenAI deployment system not found"
        exit 1
    fi
    
    echo "✅ All dependencies found"
}

# Function to stop existing agents
stop_existing() {
    echo "Stopping existing OpenAI agents..."
    pkill -f "openai.*integration" 2>/dev/null || true
    pkill -f "vscode_openai" 2>/dev/null || true
    sleep 2
}

# Function to verify deployment
verify_deployment() {
    echo ""
    echo "Verifying deployment..."
    
    # Count actual running processes
    RUNNING=$(ps aux | grep -E "openai.*integration|vscode_openai" | grep -v grep | wc -l)
    echo "Actual running processes: $RUNNING"
    
    # Check status file
    if [ -f "$STATUS_FILE" ]; then
        echo "Status file contents:"
        cat "$STATUS_FILE" | python3 -m json.tool | head -20
    fi
    
    # Return success if at least one agent is running
    if [ "$RUNNING" -gt 0 ]; then
        echo "✅ Deployment verified: $RUNNING agents running"
        return 0
    else
        echo "❌ No agents running"
        return 1
    fi
}

# Main deployment
main() {
    check_dependencies
    
    # Ask user about stopping existing
    read -p "Stop existing agents? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        stop_existing
    fi
    
    echo ""
    echo "Starting OpenAI deployment..."
    
    # Run deployment
    cd "$SCRIPT_DIR"
    python3 deploy_openai_system.py 2>&1 | tee "$LOG_DIR/deployment_$(date +%Y%m%d_%H%M%S).log"
    
    # Verify deployment
    sleep 3
    if verify_deployment; then
        echo ""
        echo "========================================="
        echo "✅ OpenAI Deployment Successful"
        echo "========================================="
        
        # Show monitoring command
        echo ""
        echo "To monitor agents:"
        echo "  ps aux | grep openai"
        echo ""
        echo "To check status:"
        echo "  cat $STATUS_FILE | python3 -m json.tool"
        echo ""
        echo "To stop all agents:"
        echo "  pkill -f openai"
    else
        echo ""
        echo "========================================="
        echo "❌ OpenAI Deployment Failed"
        echo "========================================="
        echo "Check logs at: $LOG_DIR"
    fi
}

# Handle interrupts
trap "echo 'Interrupted'; exit 1" INT TERM

# Run main function
main