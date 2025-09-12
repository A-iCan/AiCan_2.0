#!/bin/bash
# Enterprise Automation Startup Script
# Initializes complete automated workflow system with Claude ↔ ChatGPT bridge

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m'

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
LOGS_DIR="$PROJECT_ROOT/.claude/logs"
PIDS_DIR="$PROJECT_ROOT/.claude/pids"
CONFIG_DIR="$PROJECT_ROOT/.claude/config"

log() {
    echo -e "${CYAN}[$(date '+%H:%M:%S')]${NC} $1" | tee -a "$LOGS_DIR/startup.log"
}

log_success() {
    echo -e "${GREEN}[$(date '+%H:%M:%S')] ✅ $1${NC}" | tee -a "$LOGS_DIR/startup.log"
}

log_warning() {
    echo -e "${YELLOW}[$(date '+%H:%M:%S')] ⚠️  $1${NC}" | tee -a "$LOGS_DIR/startup.log"
}

log_error() {
    echo -e "${RED}[$(date '+%H:%M:%S')] ❌ $1${NC}" | tee -a "$LOGS_DIR/startup.log"
}

log_header() {
    echo -e "\n${PURPLE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${PURPLE}$1${NC}"
    echo -e "${PURPLE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}\n"
}

# Create necessary directories
setup_directories() {
    log "Setting up directory structure..."
    
    directories=(
        "$LOGS_DIR"
        "$PIDS_DIR" 
        "$CONFIG_DIR"
        "$PROJECT_ROOT/.claude/queues/chatgpt"
        "$PROJECT_ROOT/.claude/queues/chatgpt/completed"
        "$PROJECT_ROOT/.claude/queues/chatgpt/failed"
        "$PROJECT_ROOT/.claude/handoffs"
        "$PROJECT_ROOT/.claude/integrations"
        "$PROJECT_ROOT/.claude/escalations"
        "$PROJECT_ROOT/.claude/dashboards"
        "$PROJECT_ROOT/.claude/state"
        "$PROJECT_ROOT/.claude/temp"
        "$PROJECT_ROOT/.claude/agents"
        "$PROJECT_ROOT/.claude/triggers"
    )
    
    for dir in "${directories[@]}"; do
        mkdir -p "$dir"
        log "Created: $dir"
    done
    
    log_success "Directory structure ready"
}

# Check prerequisites
check_prerequisites() {
    log_header "🔍 CHECKING PREREQUISITES"
    
    local missing=false
    
    # Check Python
    if command -v python3 &> /dev/null; then
        log_success "Python 3 available"
    else
        log_error "Python 3 not found"
        missing=true
    fi
    
    # Check Node.js
    if command -v node &> /dev/null; then
        log_success "Node.js available"
    else
        log_error "Node.js not found"
        missing=true
    fi
    
    # Check required Python packages
    local python_packages=("selenium" "aiohttp" "asyncpg" "redis" "jinja2" "markdown")
    
    for package in "${python_packages[@]}"; do
        if python3 -c "import $package" 2>/dev/null; then
            log_success "Python package '$package' available"
        else
            log_warning "Python package '$package' missing - will install"
            pip3 install "$package" || true
        fi
    done
    
    # Check Chrome/Chromium for automation
    if command -v google-chrome &> /dev/null || command -v chromium-browser &> /dev/null; then
        log_success "Chrome/Chromium available for automation"
    else
        log_warning "Chrome/Chromium not found - ChatGPT automation may fail"
    fi
    
    # Check existing infrastructure
    if [[ -f "$PROJECT_ROOT/stable_event_bus_agent.py" ]]; then
        log_success "Existing agent infrastructure detected"
    else
        log_warning "Agent infrastructure not found - using standalone mode"
    fi
    
    if $missing; then
        log_error "Missing prerequisites. Please install missing components."
        exit 1
    fi
    
    log_success "All prerequisites satisfied"
}

# Start core services
start_core_services() {
    log_header "🚀 STARTING CORE SERVICES"
    
    # Start Redis if not running
    if ! pgrep redis-server > /dev/null; then
        log "Starting Redis server..."
        redis-server --daemonize yes --port 6379 || log_warning "Redis start failed - using fallback storage"
    else
        log_success "Redis already running"
    fi
    
    # Start PostgreSQL if not running (macOS with Homebrew)
    if command -v brew &> /dev/null && brew services list | grep postgresql | grep started > /dev/null; then
        log_success "PostgreSQL already running"
    else
        log_warning "PostgreSQL not detected - using fallback storage"
    fi
    
    log_success "Core services ready"
}

# Start agent hierarchy
start_agent_hierarchy() {
    log_header "🤖 STARTING AGENT HIERARCHY"
    
    # Start integrated enterprise orchestrator
    log "Starting Enterprise Orchestrator..."
    
    cd "$PROJECT_ROOT"
    
    nohup python3 .claude/bin/integrated-enterprise-orchestrator.py > "$LOGS_DIR/enterprise-orchestrator.log" 2>&1 &
    echo $! > "$PIDS_DIR/enterprise-orchestrator.pid"
    log_success "Enterprise Orchestrator started (PID: $!)"
    
    # Wait for orchestrator to initialize
    sleep 5
    
    # Verify orchestrator is running
    if kill -0 "$(cat "$PIDS_DIR/enterprise-orchestrator.pid")" 2>/dev/null; then
        log_success "Enterprise Orchestrator confirmed running"
    else
        log_error "Enterprise Orchestrator failed to start"
        return 1
    fi
    
    log_success "Agent hierarchy initialized"
}

# Start Claude-ChatGPT bridge
start_claude_chatgpt_bridge() {
    log_header "🌉 STARTING CLAUDE ↔ CHATGPT BRIDGE"
    
    # Start bridge monitor
    log "Starting Claude-ChatGPT Bridge..."
    
    nohup bash .claude/bin/claude-chatgpt-bridge.sh monitor > "$LOGS_DIR/claude-chatgpt-bridge.log" 2>&1 &
    echo $! > "$PIDS_DIR/claude-chatgpt-bridge.pid"
    log_success "Claude-ChatGPT Bridge started (PID: $!)"
    
    # Wait for bridge to initialize
    sleep 3
    
    # Verify bridge is running
    if kill -0 "$(cat "$PIDS_DIR/claude-chatgpt-bridge.pid")" 2>/dev/null; then
        log_success "Claude-ChatGPT Bridge confirmed running"
    else
        log_error "Claude-ChatGPT Bridge failed to start"
        return 1
    fi
    
    log_success "Cross-platform automation bridge active"
}

# Start project dashboard
start_project_dashboard() {
    log_header "📊 STARTING PROJECT DASHBOARD"
    
    # Generate initial dashboard
    log "Generating project dashboard..."
    
    python3 .claude/bin/project-level-dashboard.py > "$LOGS_DIR/dashboard-generation.log" 2>&1
    
    if [[ -f ".claude/dashboards/project_dashboard.html" ]]; then
        log_success "Project dashboard generated"
        log "Dashboard available at: file://$PROJECT_ROOT/.claude/dashboards/project_dashboard.html"
    else
        log_error "Dashboard generation failed"
        return 1
    fi
    
    # Start dashboard auto-refresh (every 5 minutes)
    log "Starting dashboard auto-refresh..."
    
    (
        while true; do
            sleep 300  # 5 minutes
            python3 .claude/bin/project-level-dashboard.py > "$LOGS_DIR/dashboard-refresh.log" 2>&1
        done
    ) &
    echo $! > "$PIDS_DIR/dashboard-refresh.pid"
    
    log_success "Dashboard auto-refresh started"
}

# Test automation system
test_automation() {
    log_header "🧪 TESTING AUTOMATION SYSTEM"
    
    log "Running system tests..."
    
    # Test enterprise orchestrator health
    if curl -s "http://localhost:8021/health" > /dev/null 2>&1; then
        log_success "Enterprise Orchestrator health check passed"
    else
        log_warning "Enterprise Orchestrator health check failed - may still be initializing"
    fi
    
    # Test Claude-ChatGPT bridge
    log "Testing Claude-ChatGPT bridge..."
    bash .claude/bin/claude-chatgpt-bridge.sh test > "$LOGS_DIR/bridge-test.log" 2>&1
    
    if [[ $? -eq 0 ]]; then
        log_success "Claude-ChatGPT bridge test passed"
    else
        log_warning "Claude-ChatGPT bridge test failed - check logs"
    fi
    
    # Test project dashboard
    if [[ -f ".claude/dashboards/project_dashboard.html" ]]; then
        log_success "Project dashboard test passed"
    else
        log_warning "Project dashboard test failed"
    fi
    
    log_success "System testing completed"
}

# Display status
show_status() {
    log_header "📈 SYSTEM STATUS"
    
    echo -e "${BLUE}Enterprise Automation System Status:${NC}\n"
    
    # Check running processes
    local processes=(
        "enterprise-orchestrator:Enterprise Orchestrator"
        "claude-chatgpt-bridge:Claude-ChatGPT Bridge" 
        "dashboard-refresh:Dashboard Refresh"
    )
    
    for process_info in "${processes[@]}"; do
        IFS=':' read -r pid_file display_name <<< "$process_info"
        
        if [[ -f "$PIDS_DIR/$pid_file.pid" ]] && kill -0 "$(cat "$PIDS_DIR/$pid_file.pid")" 2>/dev/null; then
            echo -e "✅ ${GREEN}$display_name${NC} - Running (PID: $(cat "$PIDS_DIR/$pid_file.pid"))"
        else
            echo -e "❌ ${RED}$display_name${NC} - Not running"
        fi
    done
    
    echo
    
    # Show key files
    echo -e "${BLUE}Key Files:${NC}"
    echo "📊 Dashboard: file://$PROJECT_ROOT/.claude/dashboards/project_dashboard.html"
    echo "📝 Logs: $LOGS_DIR/"
    echo "⚙️  Config: $CONFIG_DIR/"
    echo "📋 Bridge Queue: $PROJECT_ROOT/.claude/queues/chatgpt/"
    
    echo
    
    # Show automation metrics
    if [[ -f ".claude/dashboards/project_dashboard_raw.json" ]]; then
        echo -e "${BLUE}Automation Metrics:${NC}"
        local efficiency=$(jq -r '.executive_summary.automation_efficiency // "N/A"' .claude/dashboards/project_dashboard_raw.json)
        local quality=$(jq -r '.executive_summary.quality_score // "N/A"' .claude/dashboards/project_dashboard_raw.json)
        local health=$(jq -r '.executive_summary.overall_health // "N/A"' .claude/dashboards/project_dashboard_raw.json)
        
        echo "🎯 Automation Efficiency: $efficiency"
        echo "⭐ Quality Score: $quality"
        echo "💚 Overall Health: $health"
    fi
    
    echo
    echo -e "${GREEN}🚀 Enterprise automation system is now running!${NC}"
    echo -e "${CYAN}Tasks will be automatically handled by the agent hierarchy.${NC}"
    echo -e "${CYAN}You will only be notified for strategic decisions or critical issues.${NC}"
}

# Stop all services
stop_services() {
    log_header "🛑 STOPPING SERVICES"
    
    local pids=(
        "enterprise-orchestrator"
        "claude-chatgpt-bridge"
        "dashboard-refresh"
    )
    
    for pid_file in "${pids[@]}"; do
        if [[ -f "$PIDS_DIR/$pid_file.pid" ]]; then
            local pid=$(cat "$PIDS_DIR/$pid_file.pid")
            if kill -0 "$pid" 2>/dev/null; then
                log "Stopping $pid_file (PID: $pid)..."
                kill "$pid"
                rm -f "$PIDS_DIR/$pid_file.pid"
                log_success "$pid_file stopped"
            else
                log_warning "$pid_file not running"
                rm -f "$PIDS_DIR/$pid_file.pid"
            fi
        fi
    done
    
    log_success "All services stopped"
}

# Main execution
main() {
    case "${1:-start}" in
        "start")
            log_header "🚀 AICAN ENTERPRISE AUTOMATION STARTUP"
            setup_directories
            check_prerequisites
            start_core_services
            start_agent_hierarchy
            start_claude_chatgpt_bridge
            start_project_dashboard
            test_automation
            show_status
            ;;
        "stop")
            stop_services
            ;;
        "restart")
            stop_services
            sleep 2
            main start
            ;;
        "status")
            show_status
            ;;
        "test")
            test_automation
            ;;
        "dashboard")
            python3 .claude/bin/project-level-dashboard.py
            echo "Dashboard updated: file://$PROJECT_ROOT/.claude/dashboards/project_dashboard.html"
            ;;
        "bridge-status")
            bash .claude/bin/claude-chatgpt-bridge.sh status
            ;;
        "logs")
            echo "Available logs:"
            ls -la "$LOGS_DIR/"
            ;;
        "help"|*)
            echo "AiCan Enterprise Automation Control"
            echo ""
            echo "Usage: $0 {start|stop|restart|status|test|dashboard|bridge-status|logs|help}"
            echo ""
            echo "Commands:"
            echo "  start        - Start all automation services (default)"
            echo "  stop         - Stop all automation services"
            echo "  restart      - Restart all automation services"
            echo "  status       - Show system status"
            echo "  test         - Run system tests"
            echo "  dashboard    - Update project dashboard"
            echo "  bridge-status - Show Claude-ChatGPT bridge status"
            echo "  logs         - List available log files"
            echo "  help         - Show this help"
            echo ""
            echo "After starting, the system operates autonomously:"
            echo "- Tasks are delegated through Manager → Reviewer → Orchestrator → Tu hierarchy"
            echo "- Failed Claude Code tasks automatically trigger ChatGPT-5 Canvas analysis"
            echo "- Project dashboard provides high-level oversight"
            echo "- You're only notified for strategic decisions or critical issues"
            ;;
    esac
}

# Handle interrupts gracefully
trap 'stop_services; exit 0' SIGINT SIGTERM

# Execute main function
main "$@"