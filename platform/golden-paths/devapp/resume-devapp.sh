#!/usr/bin/env bash
# Golden Path: DevApp Resume - Enterprise IDP Pattern
# Aligned with Google/AWS/Microsoft platform engineering best practices

set -euo pipefail

# Configuration
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly AICAN_ROOT="/Users/nguythe/AiCan_2.0"
readonly SESSIONS_DIR="$HOME/.aican_sessions"
readonly TMUX_SESSION="devapp-workspace"
readonly LOG_FILE="$SESSIONS_DIR/devapp-golden-path.log"

# Enterprise logging function
log() {
    local level="$1"
    shift
    local message="$*"
    local timestamp
    timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    echo "[$timestamp] [$level] $message" | tee -a "$LOG_FILE"
}

# Health check function
health_check() {
    local service="$1"
    local port="$2"
    local max_attempts=5
    local attempt=1
    
    while [[ $attempt -le $max_attempts ]]; do
        if curl -s -f "http://localhost:$port/api/health" > /dev/null 2>&1; then
            log "INFO" "$service health check passed (port $port)"
            return 0
        fi
        log "WARN" "$service health check failed, attempt $attempt/$max_attempts"
        sleep 2
        ((attempt++))
    done
    
    log "ERROR" "$service health check failed after $max_attempts attempts"
    return 1
}

# Resource monitoring
check_system_resources() {
    local cpu_usage
    local memory_usage
    
    # Get CPU usage (macOS)
    cpu_usage=$(ps -A -o %cpu | awk '{s+=$1} END {print s}' | cut -d. -f1)
    
    # Get memory usage (macOS)  
    memory_usage=$(vm_stat | grep "Pages active" | awk '{print $3}' | sed 's/\.//')
    memory_usage=$((memory_usage * 4096 / 1024 / 1024)) # Convert to MB
    
    log "INFO" "System resources: CPU=${cpu_usage}%, Memory=${memory_usage}MB"
    
    # Alert if high usage
    if [[ $cpu_usage -gt 80 ]]; then
        log "WARN" "High CPU usage detected: ${cpu_usage}%"
    fi
}

# Initialize session directory
init_session_dir() {
    mkdir -p "$SESSIONS_DIR"
    log "INFO" "Initialized session directory: $SESSIONS_DIR"
}

# Kill conflicting processes
cleanup_processes() {
    log "INFO" "Cleaning up conflicting processes..."
    
    # Kill processes on our standard ports
    for port in 3000 3001 3002 3100 3101 3102 3200 3201 3202; do
        if lsof -ti:$port > /dev/null 2>&1; then
            log "INFO" "Killing process on port $port"
            kill -9 $(lsof -ti:$port) 2>/dev/null || true
        fi
    done
    
    # Clean up any orphaned node processes
    pkill -f "next dev" 2>/dev/null || true
    pkill -f "npm run dev" 2>/dev/null || true
    
    log "INFO" "Process cleanup completed"
}

# Start core services
start_core_services() {
    log "INFO" "Starting core AiCan services..."
    
    cd "$AICAN_ROOT/products/app-factory/frontend"
    
    # Start App Factory frontend
    log "INFO" "Starting App Factory frontend on port 3000"
    PORT=3000 npm run dev > "$SESSIONS_DIR/app-factory-frontend.log" 2>&1 &
    local app_factory_pid=$!
    echo $app_factory_pid > "$SESSIONS_DIR/app-factory-frontend.pid"
    
    # Wait for service to be ready
    sleep 5
    if health_check "App Factory Frontend" 3000; then
        log "INFO" "App Factory Frontend started successfully (PID: $app_factory_pid)"
    else
        log "ERROR" "App Factory Frontend failed to start properly"
        return 1
    fi
}

# Setup tmux workspace
setup_tmux_workspace() {
    log "INFO" "Setting up tmux workspace: $TMUX_SESSION"
    
    # Kill existing session if it exists
    tmux kill-session -t "$TMUX_SESSION" 2>/dev/null || true
    
    # Create new session
    tmux new-session -d -s "$TMUX_SESSION" -c "$AICAN_ROOT"
    
    # Window 1: Main development
    tmux rename-window -t "$TMUX_SESSION:0" "main"
    tmux send-keys -t "$TMUX_SESSION:main" "cd $AICAN_ROOT/products/app-factory/frontend" Enter
    
    # Window 2: Monitoring
    tmux new-window -t "$TMUX_SESSION" -n "monitoring" -c "$AICAN_ROOT"
    tmux send-keys -t "$TMUX_SESSION:monitoring" "watch -n 5 'ps aux | grep -E \"(node|npm)\" | grep -v grep'" Enter
    
    # Window 3: Logs
    tmux new-window -t "$TMUX_SESSION" -n "logs" -c "$SESSIONS_DIR"
    tmux send-keys -t "$TMUX_SESSION:logs" "tail -f $LOG_FILE" Enter
    
    log "INFO" "Tmux workspace configured with 3 windows"
}

# Attach to workspace
attach_workspace() {
    log "INFO" "Attaching to tmux workspace: $TMUX_SESSION"
    
    # Check if we're already in a tmux session
    if [[ -n "${TMUX:-}" ]]; then
        tmux switch-client -t "$TMUX_SESSION"
    else
        tmux attach-session -t "$TMUX_SESSION"
    fi
}

# Main execution
main() {
    log "INFO" "Starting DevApp Golden Path execution"
    log "INFO" "Using enterprise IDP patterns (Google/AWS/Microsoft aligned)"
    
    # Initialize
    init_session_dir
    check_system_resources
    
    # Cleanup and prepare
    cleanup_processes
    sleep 2
    
    # Start services
    start_core_services
    
    # Setup workspace
    setup_tmux_workspace
    
    # Final status
    log "INFO" "DevApp Golden Path execution completed successfully"
    log "INFO" "Services running: App Factory Frontend (port 3000)"
    log "INFO" "Tmux session: $TMUX_SESSION (3 windows: main, monitoring, logs)"
    
    # Attach to workspace
    attach_workspace
}

# Error handling
trap 'log "ERROR" "Script failed on line $LINENO"' ERR

# Help function
show_help() {
    cat << EOF
DevApp Golden Path - Resume Development Workspace

USAGE:
    $0 [OPTIONS]

OPTIONS:
    -h, --help      Show this help message
    --no-attach     Don't attach to tmux session after setup
    --dry-run       Show what would be done without executing

DESCRIPTION:
    Enterprise-grade development environment setup following IDP patterns.
    Provides standardized, reproducible workspace initialization with:
    
    - Automated process cleanup and port management
    - Health-checked service startup 
    - Resource monitoring and alerting
    - Structured logging and observability
    - Tmux-based workspace organization

EXAMPLES:
    $0                  # Standard workspace resume
    $0 --no-attach      # Setup without attaching to tmux
    $0 --dry-run        # Preview actions without execution

LOG FILES:
    Session logs: $SESSIONS_DIR/
    Main log: $LOG_FILE

EOF
}

# Parse command line arguments
NO_ATTACH=false
DRY_RUN=false

while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_help
            exit 0
            ;;
        --no-attach)
            NO_ATTACH=true
            shift
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        *)
            log "ERROR" "Unknown option: $1"
            show_help
            exit 1
            ;;
    esac
done

# Execute main function if not dry run
if [[ "$DRY_RUN" == "true" ]]; then
    log "INFO" "DRY RUN: Would execute DevApp Golden Path"
    log "INFO" "Would clean processes, start services, setup tmux workspace"
    exit 0
fi

# Execute main workflow
main

exit 0