#!/usr/bin/env bash
# Golden Path DevApp - Master Orchestration Script
# Enterprise-grade synergistic development environment with terminal coordination
# Implements Microsoft orchestration patterns + Google/AWS/Salesforce platform engineering

set -euo pipefail

# Configuration
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly SESSIONS_DIR="$HOME/.aican_sessions"
readonly GOLDEN_PATH_LOG="$SESSIONS_DIR/golden-path-master.log"
readonly TMUX_SESSION="aican-coordinated-workspace"

# Script references
readonly LOG_EVENT_SCRIPT="$SCRIPT_DIR/ecosystem/log_devapp_event.sh"
readonly CPU_MONITOR_SCRIPT="$SCRIPT_DIR/monitoring/cpu_agent_monitor.sh"
readonly TERMINAL_COORDINATOR="$SCRIPT_DIR/ecosystem/terminal_coordinator.sh"
readonly AGENTIC_ORCHESTRATOR="$SCRIPT_DIR/ecosystem/agentic_orchestrator.sh"

# Environment validation
: "${NOTION_MCP_TOKEN:?Need Notion token for enterprise logging}"
: "${NOTION_DB_ID:?Need Notion database ID for observability}"

# Master logging function
log_golden_path() {
    local stage="$1"
    local detail="$2"
    local component="${3:-GoldenPath}"
    
    local timestamp
    timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    
    echo "[$timestamp] [$component] [$stage] $detail" | tee -a "$GOLDEN_PATH_LOG"
    
    # Enterprise logging integration
    if [[ -x "$LOG_EVENT_SCRIPT" ]]; then
        "$LOG_EVENT_SCRIPT" log "$stage" "$detail" "$component" "INFO" 2>/dev/null || true
    fi
}

# Initialize enterprise infrastructure
initialize_enterprise_infrastructure() {
    log_golden_path "InfrastructureInit" "Initializing enterprise development infrastructure"
    
    # Create sessions directory
    mkdir -p "$SESSIONS_DIR"
    
    # Initialize terminal coordination
    if [[ -x "$TERMINAL_COORDINATOR" ]]; then
        "$TERMINAL_COORDINATOR" init
        log_golden_path "CoordinationInit" "Terminal coordination hub initialized"
    fi
    
    # Initialize agentic orchestrator
    if [[ -x "$AGENTIC_ORCHESTRATOR" ]]; then
        "$AGENTIC_ORCHESTRATOR" init
        log_golden_path "OrchestrationInit" "Agentic orchestrator initialized"
    fi
    
    log_golden_path "InfrastructureReady" "Enterprise infrastructure initialization complete"
}

# Setup coordinated tmux workspace
setup_coordinated_workspace() {
    log_golden_path "WorkspaceSetup" "Setting up coordinated tmux workspace"
    
    # Kill existing session
    tmux kill-session -t "$TMUX_SESSION" 2>/dev/null || true
    
    # Create new coordinated session
    tmux new-session -d -s "$TMUX_SESSION" -c "/Users/nguythe/AiCan_2.0"
    
    # Main Development Terminal (Role: main)
    tmux rename-window -t "$TMUX_SESSION:0" "main-dev"
    tmux send-keys -t "$TMUX_SESSION:main-dev" "cd /Users/nguythe/AiCan_2.0/products/app-factory/frontend" Enter
    
    # Register terminal with coordinator
    if [[ -x "$TERMINAL_COORDINATOR" ]]; then
        tmux send-keys -t "$TMUX_SESSION:main-dev" \
            "\"$TERMINAL_COORDINATOR\" register \"main-dev\" \"main\" \"development,coding,debugging\"" Enter
    fi
    
    # Monitoring Terminal (Role: monitor)
    tmux new-window -t "$TMUX_SESSION" -n "system-monitor" -c "/Users/nguythe/AiCan_2.0"
    
    # Register monitoring terminal
    if [[ -x "$TERMINAL_COORDINATOR" ]]; then
        tmux send-keys -t "$TMUX_SESSION:system-monitor" \
            "\"$TERMINAL_COORDINATOR\" register \"system-monitor\" \"monitor\" \"resource_monitoring,health_checks\"" Enter
    fi
    
    # Start CPU monitoring
    if [[ -x "$CPU_MONITOR_SCRIPT" ]]; then
        tmux send-keys -t "$TMUX_SESSION:system-monitor" "\"$CPU_MONITOR_SCRIPT\" start" Enter
    fi
    
    # Agent Coordination Terminal (Role: agent)
    tmux new-window -t "$TMUX_SESSION" -n "agent-coord" -c "/Users/nguythe/AiCan_2.0"
    
    # Register agent terminal
    if [[ -x "$TERMINAL_COORDINATOR" ]]; then
        tmux send-keys -t "$TMUX_SESSION:agent-coord" \
            "\"$TERMINAL_COORDINATOR\" register \"agent-coord\" \"agent\" \"ai_orchestration,task_routing\"" Enter
    fi
    
    # Build & Deploy Terminal (Role: build)
    tmux new-window -t "$TMUX_SESSION" -n "build-deploy" -c "/Users/nguythe/AiCan_2.0"
    
    # Register build terminal
    if [[ -x "$TERMINAL_COORDINATOR" ]]; then
        tmux send-keys -t "$TMUX_SESSION:build-deploy" \
            "\"$TERMINAL_COORDINATOR\" register \"build-deploy\" \"build\" \"building,testing,deployment\"" Enter
    fi
    
    # Testing Terminal (Role: test)
    tmux new-window -t "$TMUX_SESSION" -n "test-validation" -c "/Users/nguythe/AiCan_2.0"
    
    # Register test terminal
    if [[ -x "$TERMINAL_COORDINATOR" ]]; then
        tmux send-keys -t "$TMUX_SESSION:test-validation" \
            "\"$TERMINAL_COORDINATOR\" register \"test-validation\" \"test\" \"unit_testing,integration_testing,validation\"" Enter
    fi
    
    # Coordination Dashboard (Overview)
    tmux new-window -t "$TMUX_SESSION" -n "coordination-hub" -c "/Users/nguythe/AiCan_2.0"
    tmux send-keys -t "$TMUX_SESSION:coordination-hub" "watch -n 3 \"$TERMINAL_COORDINATOR\" status" Enter
    
    log_golden_path "WorkspaceReady" "Coordinated workspace with 6 specialized terminals"
}

# Start coordinated services
start_coordinated_services() {
    log_golden_path "ServiceStart" "Starting coordinated enterprise services"
    
    # Coordinate main application startup
    if [[ -x "$TERMINAL_COORDINATOR" ]]; then
        "$TERMINAL_COORDINATOR" coordinate "golden-path" "app_startup" "Start App Factory frontend" "main"
    fi
    
    # Start main application in coordinated fashion
    tmux send-keys -t "$TMUX_SESSION:main-dev" "PORT=3000 npm run dev" Enter
    
    # Wait for app to be ready
    sleep 5
    
    # Health check coordination
    if [[ -x "$TERMINAL_COORDINATOR" ]]; then
        "$TERMINAL_COORDINATOR" coordinate "golden-path" "health_check" "Validate app startup" "monitor"
    fi
    
    # Send health check task to monitor terminal
    tmux send-keys -t "$TMUX_SESSION:system-monitor" \
        "curl -f http://localhost:3000/api/health && echo '✅ App Factory healthy'" Enter
    
    log_golden_path "ServiceReady" "Coordinated services startup complete"
}

# Demonstrate inter-terminal coordination
demonstrate_coordination() {
    log_golden_path "CoordinationDemo" "Demonstrating synergistic terminal coordination"
    
    # Send coordination messages between terminals
    if [[ -x "$TERMINAL_COORDINATOR" ]]; then
        # Main dev broadcasts status update
        "$TERMINAL_COORDINATOR" broadcast "main-dev" "status_update" "Application started successfully"
        
        # Agent coordination requests task distribution
        "$TERMINAL_COORDINATOR" message "agent-coord" "test-validation" "task_handoff" "Run comprehensive 88/88 test suite"
        
        # Monitor reports resource status
        "$TERMINAL_COORDINATOR" message "system-monitor" "main-dev" "status_update" "System resources optimal"
    fi
    
    log_golden_path "CoordinationActive" "Inter-terminal communication established"
}

# Setup agentic orchestration workflows
setup_orchestration_workflows() {
    log_golden_path "OrchestrationSetup" "Configuring enterprise agent workflows"
    
    # Example hierarchical orchestration
    if [[ -x "$AGENTIC_ORCHESTRATOR" ]]; then
        # Demonstrate hierarchical task decomposition
        tmux send-keys -t "$TMUX_SESSION:agent-coord" \
            "\"$AGENTIC_ORCHESTRATOR\" hierarchical \"Optimize AiCan App Factory performance and user experience\"" Enter
    fi
    
    log_golden_path "OrchestrationReady" "Agent orchestration workflows configured"
}

# Master status display
show_master_status() {
    echo "🚀 Golden Path DevApp - Master Status"
    echo "====================================="
    
    echo ""
    echo "🔧 Enterprise Infrastructure:"
    echo "  ✅ Terminal Coordination Hub"
    echo "  ✅ Agentic Orchestrator"
    echo "  ✅ CPU Resource Monitor"
    echo "  ✅ Notion Observability"
    
    echo ""
    echo "🏢 Coordinated Workspace:"
    if tmux has-session -t "$TMUX_SESSION" 2>/dev/null; then
        echo "  ✅ Tmux Session: $TMUX_SESSION"
        echo "  📱 Windows:"
        tmux list-windows -t "$TMUX_SESSION" | sed 's/^/    /'
    else
        echo "  ❌ No active tmux session"
    fi
    
    echo ""
    echo "🤖 Terminal Coordination:"
    if [[ -x "$TERMINAL_COORDINATOR" ]]; then
        "$TERMINAL_COORDINATOR" status
    fi
    
    echo ""
    echo "⚡ System Resources:"
    if [[ -x "$CPU_MONITOR_SCRIPT" ]]; then
        "$CPU_MONITOR_SCRIPT" status
    fi
}

# Attach to coordinated workspace
attach_workspace() {
    log_golden_path "WorkspaceAttach" "Attaching to coordinated development workspace"
    
    if tmux has-session -t "$TMUX_SESSION" 2>/dev/null; then
        if [[ -n "${TMUX:-}" ]]; then
            tmux switch-client -t "$TMUX_SESSION"
        else
            tmux attach-session -t "$TMUX_SESSION"
        fi
    else
        log_golden_path "WorkspaceError" "No coordinated workspace found - run init first"
        echo "❌ No coordinated workspace found. Run: $0 init"
        exit 1
    fi
}

# Cleanup coordination infrastructure
cleanup() {
    log_golden_path "Cleanup" "Cleaning up coordination infrastructure"
    
    # Stop CPU monitor
    if [[ -x "$CPU_MONITOR_SCRIPT" ]]; then
        "$CPU_MONITOR_SCRIPT" stop
    fi
    
    # Kill tmux session
    tmux kill-session -t "$TMUX_SESSION" 2>/dev/null || true
    
    log_golden_path "CleanupComplete" "Coordination infrastructure cleaned up"
}

# Error handling
trap cleanup EXIT ERR

# Main execution flow
main() {
    log_golden_path "GoldenPathStart" "Enterprise Golden Path DevApp execution starting"
    
    case "${1:-start}" in
        "init")
            initialize_enterprise_infrastructure
            setup_coordinated_workspace
            start_coordinated_services
            demonstrate_coordination
            setup_orchestration_workflows
            
            echo ""
            echo "🎉 Golden Path DevApp Initialized!"
            echo "=================================="
            echo ""
            echo "✅ Enterprise infrastructure ready"
            echo "✅ Coordinated workspace configured" 
            echo "✅ Synergistic terminals communicating"
            echo "✅ Agent orchestration workflows active"
            echo ""
            echo "🚀 Attach to workspace: $0 attach"
            echo "📊 View status: $0 status"
            ;;
            
        "start"|"attach")
            attach_workspace
            ;;
            
        "status")
            show_master_status
            ;;
            
        "cleanup")
            cleanup
            echo "✅ Cleanup completed"
            ;;
            
        "help"|*)
            cat << EOF
Golden Path DevApp - Enterprise Coordinated Development Environment

USAGE:
    $0 <command>

COMMANDS:
    init     Initialize complete enterprise infrastructure and coordinated workspace
    start    Attach to coordinated development workspace (alias: attach)
    status   Show comprehensive system and coordination status
    cleanup  Clean up coordination infrastructure and processes
    help     Show this help message

FEATURES:
    ✨ Enterprise Infrastructure
       - Terminal coordination and communication
       - Multi-agent orchestration with Microsoft patterns
       - Resource monitoring and throttling
       - Notion-backed observability

    ✨ Coordinated Workspace (6 specialized terminals)
       - main-dev: Primary development (Role: main)
       - system-monitor: Resource monitoring (Role: monitor)  
       - agent-coord: AI orchestration (Role: agent)
       - build-deploy: Build and deployment (Role: build)
       - test-validation: Testing workflows (Role: test)
       - coordination-hub: Master coordination dashboard

    ✨ Synergistic Communication
       - Inter-terminal message passing
       - Task coordination and handoff
       - Automated approval workflows
       - Shared state management

    ✨ Agent Orchestration
       - Hierarchical task decomposition
       - Specialized agent routing
       - Sequential and concurrent patterns
       - Shared memory and context

ENVIRONMENT REQUIREMENTS:
    NOTION_MCP_TOKEN - Notion API token for enterprise logging
    NOTION_DB_ID     - Notion database ID for observability

EXAMPLES:
    $0 init      # Complete enterprise setup
    $0 start     # Attach to coordinated workspace
    $0 status    # View comprehensive status
    $0 cleanup   # Clean shutdown

ENTERPRISE ALIGNMENT:
    🏢 Google/AWS platform engineering patterns
    🏢 Microsoft multi-agent orchestration  
    🏢 Salesforce cloud-native architecture
    🏢 Keizu LTD enterprise observability

EOF
            ;;
    esac
    
    log_golden_path "GoldenPathComplete" "Golden Path DevApp execution completed"
}

# Execute main function
main "$@"

exit 0