#!/bin/bash

# AiKara Autonomous Maintenance Agent Startup Script
# This script starts the maintenance agent and ensures it stays running

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AGENT_SCRIPT="$SCRIPT_DIR/aikara-autonomous-maintenance-agent.py"
PID_FILE="/tmp/aikara_maintenance_agent.pid"
LOG_FILE="/tmp/aikara_maintenance_agent.log"
VENV_PATH="$SCRIPT_DIR/venv"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🤖 AiKara Autonomous Maintenance Agent${NC}"
echo -e "${BLUE}=====================================${NC}"

# Function to print colored output
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if agent is already running
check_running() {
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p "$PID" > /dev/null 2>&1; then
            return 0  # Running
        else
            rm -f "$PID_FILE"
            return 1  # Not running
        fi
    fi
    return 1  # Not running
}

# Stop the maintenance agent
stop_agent() {
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p "$PID" > /dev/null 2>&1; then
            log_info "Stopping maintenance agent (PID: $PID)..."
            kill "$PID"
            
            # Wait for graceful shutdown
            for i in {1..10}; do
                if ! ps -p "$PID" > /dev/null 2>&1; then
                    break
                fi
                sleep 1
            done
            
            # Force kill if still running
            if ps -p "$PID" > /dev/null 2>&1; then
                log_warn "Force killing maintenance agent..."
                kill -9 "$PID"
            fi
        fi
        rm -f "$PID_FILE"
        log_info "Maintenance agent stopped"
    else
        log_warn "Maintenance agent is not running"
    fi
}

# Install Python dependencies
install_dependencies() {
    log_info "Checking Python dependencies..."
    
    # Create virtual environment if it doesn't exist
    if [ ! -d "$VENV_PATH" ]; then
        log_info "Creating Python virtual environment..."
        python3 -m venv "$VENV_PATH"
    fi
    
    # Activate virtual environment
    source "$VENV_PATH/bin/activate"
    
    # Install/upgrade dependencies
    pip install --quiet --upgrade pip
    pip install --quiet requests psutil pyyaml asyncio
    
    log_info "Dependencies installed successfully"
}

# Start the maintenance agent
start_agent() {
    if check_running; then
        log_warn "Maintenance agent is already running (PID: $(cat "$PID_FILE"))"
        return 0
    fi
    
    log_info "Installing dependencies..."
    install_dependencies
    
    log_info "Starting maintenance agent..."
    
    # Activate virtual environment
    source "$VENV_PATH/bin/activate"
    
    # Start the agent in background
    nohup python3 "$AGENT_SCRIPT" > "$LOG_FILE" 2>&1 &
    AGENT_PID=$!
    
    # Save PID
    echo "$AGENT_PID" > "$PID_FILE"
    
    # Wait a moment to check if it started successfully
    sleep 2
    
    if ps -p "$AGENT_PID" > /dev/null 2>&1; then
        log_info "Maintenance agent started successfully (PID: $AGENT_PID)"
        log_info "Log file: $LOG_FILE"
        return 0
    else
        log_error "Failed to start maintenance agent"
        rm -f "$PID_FILE"
        return 1
    fi
}

# Restart the maintenance agent
restart_agent() {
    log_info "Restarting maintenance agent..."
    stop_agent
    sleep 2
    start_agent
}

# Show agent status
show_status() {
    echo -e "${BLUE}Maintenance Agent Status:${NC}"
    echo "========================="
    
    if check_running; then
        PID=$(cat "$PID_FILE")
        echo -e "Status: ${GREEN}RUNNING${NC} (PID: $PID)"
        
        # Show process info
        if command -v ps > /dev/null; then
            PS_INFO=$(ps -p "$PID" -o pid,ppid,pcpu,pmem,etime,cmd --no-headers 2>/dev/null || echo "Process info unavailable")
            echo "Process: $PS_INFO"
        fi
        
        # Show recent log entries
        if [ -f "$LOG_FILE" ]; then
            echo -e "\nRecent Log Entries:"
            echo "==================="
            tail -10 "$LOG_FILE"
        fi
        
        # Show status report if available
        if [ -f "/tmp/aikara_status_report.json" ]; then
            echo -e "\nLatest Status Report:"
            echo "===================="
            python3 -c "
import json
try:
    with open('/tmp/aikara_status_report.json', 'r') as f:
        data = json.load(f)
    print(f\"Report Time: {data.get('timestamp', 'Unknown')}\")
    print(f\"Agent Uptime: {data.get('uptime', 'Unknown')}\")
    print(f\"Total Checks: {data.get('metrics', {}).get('total_checks', 0)}\")
    print(f\"Success Rate: {(data.get('metrics', {}).get('successful_checks', 0) / max(data.get('metrics', {}).get('total_checks', 1), 1) * 100):.1f}%\")
    print(f\"Auto Fixes: {data.get('metrics', {}).get('auto_fixes', 0)}\")
    print(f\"Alerts Sent: {data.get('metrics', {}).get('alerts_sent', 0)}\")
except:
    print('Status report not available')
" 2>/dev/null
        fi
        
    else
        echo -e "Status: ${RED}NOT RUNNING${NC}"
    fi
    
    echo -e "\nFiles:"
    echo "======"
    echo "PID File: $PID_FILE"
    echo "Log File: $LOG_FILE"
    echo "Agent Script: $AGENT_SCRIPT"
    echo "Config File: $SCRIPT_DIR/maintenance_config.yaml"
}

# Show logs
show_logs() {
    if [ -f "$LOG_FILE" ]; then
        echo -e "${BLUE}Maintenance Agent Logs:${NC}"
        echo "======================="
        tail -f "$LOG_FILE"
    else
        log_warn "Log file not found: $LOG_FILE"
    fi
}

# Install as system service (systemd)
install_service() {
    if ! command -v systemctl > /dev/null; then
        log_error "systemctl not found. This function requires systemd."
        return 1
    fi
    
    SERVICE_FILE="/etc/systemd/system/aikara-maintenance.service"
    
    log_info "Installing systemd service..."
    
    sudo tee "$SERVICE_FILE" > /dev/null <<EOF
[Unit]
Description=AiKara Autonomous Maintenance Agent
After=network.target
Wants=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$SCRIPT_DIR
ExecStart=$VENV_PATH/bin/python $AGENT_SCRIPT
Restart=always
RestartSec=10
StandardOutput=append:$LOG_FILE
StandardError=append:$LOG_FILE

[Install]
WantedBy=multi-user.target
EOF

    sudo systemctl daemon-reload
    sudo systemctl enable aikara-maintenance.service
    
    log_info "Service installed successfully"
    log_info "Use 'sudo systemctl start aikara-maintenance' to start"
    log_info "Use 'sudo systemctl status aikara-maintenance' to check status"
}

# Main command handling
case "${1:-start}" in
    start)
        start_agent
        ;;
    stop)
        stop_agent
        ;;
    restart)
        restart_agent
        ;;
    status)
        show_status
        ;;
    logs)
        show_logs
        ;;
    install)
        install_service
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status|logs|install}"
        echo ""
        echo "Commands:"
        echo "  start    - Start the maintenance agent"
        echo "  stop     - Stop the maintenance agent"
        echo "  restart  - Restart the maintenance agent"
        echo "  status   - Show agent status and recent activity"
        echo "  logs     - Show and follow log output"
        echo "  install  - Install as system service (requires sudo)"
        echo ""
        echo "Examples:"
        echo "  $0 start           # Start the agent"
        echo "  $0 status          # Check if running"
        echo "  $0 logs            # Monitor logs"
        exit 1
        ;;
esac