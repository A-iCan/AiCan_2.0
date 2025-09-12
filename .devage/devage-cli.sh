#!/bin/bash
# DevAge CLI - Redis + LaunchAgent Architecture
# Production-grade DevAge management interface

set -euo pipefail

# Source libraries
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/lib/shell_commons.sh"

# Configuration
DEVAGE_ROOT="/Users/nguythe/AiCan_2.0/.devage"
LAUNCHAGENT_TEMPLATES="$HOME/.devage_launchagents"
LAUNCHAGENT_DIR="$HOME/Library/LaunchAgents"
TEST_SUITE="/Users/nguythe/AiCan_2.0/comprehensive_88_test_suite.py"

# Services configuration
SERVICES=("notion_poller" "langgraph_runner" "truth_sentinel" "redis_monitor")

# Display banner
show_banner() {
    cat << 'EOF'
╔══════════════════════════════════════════════════════════════╗
║                        DevAge CLI                            ║
║              Redis + LaunchAgent Architecture                ║
║                                                              ║
║  Production-grade orchestration with enterprise resilience  ║
╚══════════════════════════════════════════════════════════════╝
EOF
}

# Install DevAge system
install_system() {
    log_info "Installing DevAge Redis + LaunchAgent system..."
    
    # Ensure directories exist
    mkdir -p "$DEVAGE_ROOT"/{services,lib,logs,pids}
    
    # Check Redis
    if ! redis_health_check; then
        log_error "Redis is not running. Please start Redis first: brew services start redis"
        return 1
    fi
    
    log_info "✅ Redis is running"
    
    # Install Python dependencies
    log_info "Installing Python dependencies..."
    pip3 install redis requests asyncio dataclasses || {
        log_warn "Failed to install some Python packages - continuing anyway"
    }
    
    # Copy LaunchAgent files
    log_info "Installing LaunchAgent configurations..."
    for service in "${SERVICES[@]}"; do
        local plist_file="com.devage.${service}.plist"
        if [[ -f "$LAUNCHAGENT_TEMPLATES/$plist_file" ]]; then
            cp "$LAUNCHAGENT_TEMPLATES/$plist_file" "$LAUNCHAGENT_DIR/"
            log_info "✅ Installed LaunchAgent: $service"
        else
            log_warn "LaunchAgent template not found: $plist_file"
        fi
    done
    
    log_info "✅ DevAge system installed successfully"
    log_info "Next steps:"
    log_info "  1. Run 'devage start' to start all services"
    log_info "  2. Run 'devage status' to check system health"
    log_info "  3. Run 'devage test' to validate with 88/88 test gate"
}

# Start services
start_services() {
    local service_filter="${1:-all}"
    
    log_info "Starting DevAge services..."
    
    # Start Redis if not running
    if ! redis_health_check; then
        log_info "Starting Redis..."
        brew services start redis
        sleep 3
        
        if ! redis_health_check; then
            log_error "Failed to start Redis"
            return 1
        fi
    fi
    
    # Start services
    if [[ "$service_filter" == "all" ]]; then
        for service in "${SERVICES[@]}"; do
            start_single_service "$service"
        done
    else
        start_single_service "$service_filter"
    fi
    
    log_info "✅ Service startup complete"
}

# Start single service
start_single_service() {
    local service="$1"
    local plist_file="$LAUNCHAGENT_DIR/com.devage.${service}.plist"
    
    if [[ ! -f "$plist_file" ]]; then
        log_error "LaunchAgent not found: $service"
        return 1
    fi
    
    log_info "Starting service: $service"
    
    # Load LaunchAgent
    /bin/launchctl load "$plist_file" 2>/dev/null || {
        # If already loaded, unload and reload
        /bin/launchctl unload "$plist_file" 2>/dev/null || true
        sleep 1
        /bin/launchctl load "$plist_file"
    }
    
    # Verify service started
    sleep 2
    local pid=$(pgrep -f "${service}.py" | head -1 || echo "")
    if [[ -n "$pid" ]]; then
        log_info "✅ Service started: $service (PID: $pid)"
    else
        log_warn "Service may not have started: $service"
    fi
}

# Stop services
stop_services() {
    local service_filter="${1:-all}"
    
    log_info "Stopping DevAge services..."
    
    if [[ "$service_filter" == "all" ]]; then
        for service in "${SERVICES[@]}"; do
            stop_single_service "$service"
        done
    else
        stop_single_service "$service_filter"
    fi
    
    log_info "✅ Service shutdown complete"
}

# Stop single service
stop_single_service() {
    local service="$1"
    local plist_file="$LAUNCHAGENT_DIR/com.devage.${service}.plist"
    
    log_info "Stopping service: $service"
    
    # Unload LaunchAgent
    /bin/launchctl unload "$plist_file" 2>/dev/null || true
    
    # Kill any remaining processes
    local pids=$(pgrep -f "${service}.py" || echo "")
    if [[ -n "$pids" ]]; then
        for pid in $pids; do
            log_info "Killing process: $pid"
            kill -TERM "$pid" 2>/dev/null || true
        done
        
        # Wait for graceful shutdown
        sleep 3
        
        # Force kill if still running
        for pid in $pids; do
            if kill -0 "$pid" 2>/dev/null; then
                log_warn "Force killing process: $pid"
                kill -KILL "$pid" 2>/dev/null || true
            fi
        done
    fi
    
    log_info "✅ Service stopped: $service"
}

# Show system status
show_status() {
    log_info "DevAge System Status"
    echo "===================="
    
    # Redis status
    if redis_health_check; then
        local queue_size=$(redis_queue_size "devage:notion_tasks")
        local results_size=$(redis_queue_size "devage:results")
        echo "✅ Redis: Running (Tasks: $queue_size, Results: $results_size)"
    else
        echo "❌ Redis: Not running"
    fi
    
    # Service status
    echo ""
    echo "Services:"
    for service in "${SERVICES[@]}"; do
        local pid=$(pgrep -f "${service}.py" | head -1 || echo "")
        local agent_loaded="No"
        
        if /bin/launchctl list | grep -q "com.devage.${service}"; then
            agent_loaded="Yes"
        fi
        
        if [[ -n "$pid" ]]; then
            echo "  ✅ $service: Running (PID: $pid, Agent: $agent_loaded)"
        else
            echo "  ❌ $service: Stopped (Agent: $agent_loaded)"
        fi
    done
    
    # Queue status
    if redis_health_check; then
        echo ""
        echo "Queue Status:"
        echo "  Notion Tasks: $(redis_queue_size 'devage:notion_tasks')"
        echo "  Results: $(redis_queue_size 'devage:results')"
    fi
    
    # System metrics
    echo ""
    echo "System Metrics:"
    local metrics=$(get_system_metrics)
    echo "$metrics" | python3 -m json.tool 2>/dev/null || echo "$metrics"
}

# Run health check
health_check() {
    log_info "Running DevAge health check..."
    
    local issues=0
    
    # Redis health
    if ! redis_health_check; then
        log_error "❌ Redis health check failed"
        ((issues++))
    else
        log_info "✅ Redis health check passed"
    fi
    
    # Service health
    local running_services=0
    for service in "${SERVICES[@]}"; do
        local pid=$(pgrep -f "${service}.py" | head -1 || echo "")
        if [[ -n "$pid" ]]; then
            ((running_services++))
            log_info "✅ Service $service is running"
        else
            log_error "❌ Service $service is not running"
            ((issues++))
        fi
    done
    
    # Overall health
    echo ""
    if [[ $issues -eq 0 ]]; then
        log_info "🎉 All health checks passed!"
        log_info "   Services running: $running_services/${#SERVICES[@]}"
        return 0
    else
        log_error "⚠️  Health check failed with $issues issues"
        log_error "   Services running: $running_services/${#SERVICES[@]}"
        return 1
    fi
}

# Run truth gate validation
truth_gate() {
    log_info "Running DevAge Truth Gate validation..."
    
    # Check if Truth Sentinel is running
    local sentinel_pid=$(pgrep -f "truth_sentinel.py" | head -1 || echo "")
    if [[ -z "$sentinel_pid" ]]; then
        log_warn "Truth Sentinel is not running - starting it first"
        start_single_service "truth_sentinel"
        sleep 5
    fi
    
    # Wait for Truth Sentinel to complete a validation cycle
    log_info "Waiting for Truth Sentinel validation cycle..."
    sleep 10
    
    # Check Redis for latest validation results
    if redis_health_check; then
        local validation_data=$(redis-cli get "devage:truth_sentinel:summary" 2>/dev/null || echo "{}")
        
        if [[ "$validation_data" != "{}" ]] && [[ "$validation_data" != "" ]]; then
            log_info "Latest Truth Sentinel validation:"
            echo "$validation_data" | python3 -m json.tool 2>/dev/null || echo "$validation_data"
        else
            log_warn "No validation data available from Truth Sentinel"
        fi
    fi
    
    log_info "✅ Truth Gate validation complete"
}

# Run 88/88 test suite
run_tests() {
    log_info "Running 88/88 Test Gate validation..."
    
    if [[ ! -f "$TEST_SUITE" ]]; then
        log_error "Test suite not found: $TEST_SUITE"
        return 1
    fi
    
    # Run comprehensive test suite
    if run_88_gate; then
        log_info "🎉 88/88 Test Gate: PASSED"
        return 0
    else
        log_error "❌ 88/88 Test Gate: FAILED"
        return 1
    fi
}

# Show logs
show_logs() {
    local service="${1:-all}"
    local logs_dir="$DEVAGE_ROOT/logs"
    
    if [[ "$service" == "all" ]]; then
        log_info "DevAge Service Logs:"
        echo "====================="
        
        for svc in "${SERVICES[@]}"; do
            local log_file="$logs_dir/${svc}.log"
            if [[ -f "$log_file" ]]; then
                echo ""
                echo "=== $svc ==="
                tail -5 "$log_file" 2>/dev/null || echo "No recent logs"
            fi
        done
    else
        local log_file="$logs_dir/${service}.log"
        if [[ -f "$log_file" ]]; then
            log_info "Showing logs for: $service"
            tail -20 "$log_file"
        else
            log_error "Log file not found: $log_file"
            return 1
        fi
    fi
}

# Main command dispatcher
main() {
    local command="${1:-help}"
    
    case "$command" in
        "install")
            show_banner
            install_system
            ;;
        "start")
            start_services "${2:-all}"
            ;;
        "stop")
            stop_services "${2:-all}"
            ;;
        "restart")
            stop_services "${2:-all}"
            sleep 2
            start_services "${2:-all}"
            ;;
        "status")
            show_status
            ;;
        "health")
            health_check
            ;;
        "truth")
            truth_gate
            ;;
        "test")
            run_tests
            ;;
        "logs")
            show_logs "${2:-all}"
            ;;
        "help"|"--help"|"-h")
            show_banner
            echo ""
            echo "Usage: devage <command> [options]"
            echo ""
            echo "Commands:"
            echo "  install           Install DevAge system and LaunchAgents"
            echo "  start [service]   Start all services or specific service"
            echo "  stop [service]    Stop all services or specific service"
            echo "  restart [service] Restart all services or specific service"
            echo "  status            Show system status"
            echo "  health            Run health check"
            echo "  truth             Run Truth Gate validation"
            echo "  test              Run 88/88 test suite"
            echo "  logs [service]    Show logs for all or specific service"
            echo "  help              Show this help"
            echo ""
            echo "Services: ${SERVICES[*]}"
            echo ""
            echo "Examples:"
            echo "  devage install              # Install system"
            echo "  devage start               # Start all services"
            echo "  devage start notion_poller # Start specific service"
            echo "  devage status              # Show system status"
            echo "  devage test                # Run test validation"
            ;;
        *)
            log_error "Unknown command: $command"
            echo "Run 'devage help' for usage information"
            exit 1
            ;;
    esac
}

# Execute main function
main "$@"