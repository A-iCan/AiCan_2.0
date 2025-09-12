#!/usr/bin/env bash
# Terminal Coordination Hub - Synergistic Development Orchestration
# Ensures all terminals collaborate and communicate for coordinated development

set -euo pipefail

# Configuration
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly SESSIONS_DIR="$HOME/.aican_sessions"
readonly COORDINATION_HUB="$SESSIONS_DIR/terminal-coordination-hub.json"
readonly TERMINAL_REGISTRY="$SESSIONS_DIR/terminal-registry.json"
readonly COORDINATION_LOG="$SESSIONS_DIR/terminal-coordination.log"
readonly MESSAGE_QUEUE="$SESSIONS_DIR/terminal-messages.fifo"
readonly LOG_EVENT_SCRIPT="$SCRIPT_DIR/log_devapp_event.sh"

# Terminal roles and responsibilities
readonly ROLE_MAIN="main"           # Primary development terminal
readonly ROLE_MONITOR="monitor"     # System monitoring and health
readonly ROLE_AGENT="agent"         # AI agent coordination
readonly ROLE_BUILD="build"         # Build and deployment tasks
readonly ROLE_TEST="test"           # Testing and validation

# Coordination states
readonly STATE_IDLE="idle"
readonly STATE_WORKING="working"
readonly STATE_BLOCKED="blocked"
readonly STATE_COORDINATING="coordinating"

# Initialize coordination environment
init_coordination() {
    mkdir -p "$SESSIONS_DIR"
    
    # Create coordination hub
    cat > "$COORDINATION_HUB" << EOF
{
    "session_id": "$(date +%s)",
    "coordinator_pid": $$,
    "status": "active",
    "global_state": {
        "current_focus": "development",
        "active_tasks": [],
        "blocked_tasks": [],
        "shared_context": {}
    },
    "coordination_rules": {
        "max_concurrent_builds": 1,
        "require_approval_for": ["deployment", "critical_changes"],
        "auto_coordinate": ["testing", "monitoring", "logging"]
    },
    "metrics": {
        "coordination_events": 0,
        "successful_handoffs": 0,
        "conflict_resolutions": 0
    }
}
EOF

    # Initialize terminal registry
    cat > "$TERMINAL_REGISTRY" << EOF
{
    "terminals": {},
    "active_count": 0,
    "role_assignments": {},
    "communication_channels": {}
}
EOF

    # Create message queue (named pipe for inter-terminal communication)
    [[ ! -p "$MESSAGE_QUEUE" ]] && mkfifo "$MESSAGE_QUEUE"
    
    log_coordination "CoordinationInit" "Terminal coordination hub initialized"
}

# Enhanced logging with terminal context
log_coordination() {
    local event="$1"
    local detail="$2"
    local terminal_id="${3:-coordinator}"
    local priority="${4:-INFO}"
    
    local timestamp
    timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    
    # Local coordination log
    echo "[$timestamp] [$terminal_id] [$event] $detail" | tee -a "$COORDINATION_LOG"
    
    # Notion integration
    if [[ -x "$LOG_EVENT_SCRIPT" ]]; then
        "$LOG_EVENT_SCRIPT" log "$event" "$detail" "TerminalCoordinator:$terminal_id" "$priority" 2>/dev/null || true
    fi
}

# Register terminal with coordination hub
register_terminal() {
    local terminal_id="$1"
    local role="$2"
    local capabilities="$3"
    local pid="${4:-$$}"
    
    local timestamp
    timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    
    # Register in terminal registry
    jq --arg terminal_id "$terminal_id" \
       --arg role "$role" \
       --arg capabilities "$capabilities" \
       --arg pid "$pid" \
       --arg timestamp "$timestamp" \
       '.terminals[$terminal_id] = {
           role: $role,
           capabilities: $capabilities,
           pid: ($pid | tonumber),
           status: "idle",
           last_activity: $timestamp,
           current_task: null,
           message_queue: []
       } | .active_count += 1 | .role_assignments[$role] = $terminal_id' \
       "$TERMINAL_REGISTRY" > "${TERMINAL_REGISTRY}.tmp" && mv "${TERMINAL_REGISTRY}.tmp" "$TERMINAL_REGISTRY"
    
    log_coordination "TerminalRegistered" "Terminal $terminal_id registered with role $role" "$terminal_id"
    
    # Start message listener for this terminal
    start_message_listener "$terminal_id" &
}

# Inter-terminal message passing
send_message() {
    local from_terminal="$1"
    local to_terminal="$2"
    local message_type="$3"
    local content="$4"
    local priority="${5:-normal}"
    
    local timestamp
    timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    
    local message
    message=$(jq -n \
        --arg from "$from_terminal" \
        --arg to "$to_terminal" \
        --arg type "$message_type" \
        --arg content "$content" \
        --arg priority "$priority" \
        --arg timestamp "$timestamp" \
        '{
            from: $from,
            to: $to,
            type: $type,
            content: $content,
            priority: $priority,
            timestamp: $timestamp
        }')
    
    # Add to target terminal's message queue
    jq --argjson message "$message" \
       --arg to_terminal "$to_terminal" \
       '.terminals[$to_terminal].message_queue += [$message]' \
       "$TERMINAL_REGISTRY" > "${TERMINAL_REGISTRY}.tmp" && mv "${TERMINAL_REGISTRY}.tmp" "$TERMINAL_REGISTRY"
    
    # Send via named pipe for immediate delivery
    echo "$message" > "$MESSAGE_QUEUE" &
    
    log_coordination "MessageSent" "$message_type message from $from_terminal to $to_terminal" "$from_terminal"
}

# Broadcast message to all terminals
broadcast_message() {
    local from_terminal="$1"
    local message_type="$2" 
    local content="$3"
    local priority="${4:-normal}"
    
    # Get all registered terminal IDs
    local terminal_ids
    terminal_ids=$(jq -r '.terminals | keys[]' "$TERMINAL_REGISTRY")
    
    while IFS= read -r terminal_id; do
        if [[ "$terminal_id" != "$from_terminal" ]]; then
            send_message "$from_terminal" "$terminal_id" "$message_type" "$content" "$priority"
        fi
    done <<< "$terminal_ids"
    
    log_coordination "MessageBroadcast" "$message_type broadcasted to all terminals" "$from_terminal"
}

# Task coordination and handoff
coordinate_task() {
    local requesting_terminal="$1"
    local task_type="$2"
    local task_details="$3"
    local required_role="${4:-any}"
    
    log_coordination "TaskCoordination" "Task request: $task_type from $requesting_terminal" "$requesting_terminal"
    
    # Check coordination rules
    local requires_approval
    requires_approval=$(jq -r --arg task "$task_type" '.coordination_rules.require_approval_for[] | select(. == $task)' "$COORDINATION_HUB" || echo "")
    
    if [[ -n "$requires_approval" ]]; then
        log_coordination "TaskApprovalRequired" "Task $task_type requires approval" "$requesting_terminal"
        
        # Broadcast approval request
        broadcast_message "$requesting_terminal" "approval_request" "Task: $task_type - $task_details" "high"
        
        return 1  # Task blocked pending approval
    fi
    
    # Find available terminal for the task
    local target_terminal
    if [[ "$required_role" != "any" ]]; then
        target_terminal=$(jq -r --arg role "$required_role" '.role_assignments[$role] // empty' "$TERMINAL_REGISTRY")
    else
        target_terminal=$(jq -r '.terminals | to_entries[] | select(.value.status == "idle") | .key' "$TERMINAL_REGISTRY" | head -1)
    fi
    
    if [[ -n "$target_terminal" && "$target_terminal" != "$requesting_terminal" ]]; then
        # Coordinate task handoff
        send_message "$requesting_terminal" "$target_terminal" "task_handoff" "$task_type: $task_details" "high"
        
        # Update task state
        update_task_state "$requesting_terminal" "$task_type" "handed_off"
        update_task_state "$target_terminal" "$task_type" "assigned"
        
        log_coordination "TaskHandoff" "Task $task_type handed off to $target_terminal" "$requesting_terminal"
        return 0
    else
        # Execute locally
        update_task_state "$requesting_terminal" "$task_type" "executing"
        log_coordination "TaskLocal" "Task $task_type executing locally" "$requesting_terminal"
        return 0
    fi
}

# Update task state and notify coordination hub
update_task_state() {
    local terminal_id="$1"
    local task="$2"
    local state="$3"
    
    local timestamp
    timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    
    # Update terminal status
    jq --arg terminal_id "$terminal_id" \
       --arg task "$task" \
       --arg state "$state" \
       --arg timestamp "$timestamp" \
       '.terminals[$terminal_id].current_task = $task | 
        .terminals[$terminal_id].status = $state |
        .terminals[$terminal_id].last_activity = $timestamp' \
       "$TERMINAL_REGISTRY" > "${TERMINAL_REGISTRY}.tmp" && mv "${TERMINAL_REGISTRY}.tmp" "$TERMINAL_REGISTRY"
    
    # Update global coordination state
    jq --arg task "$task" \
       --arg state "$state" \
       --arg terminal_id "$terminal_id" \
       'if $state == "executing" then
           .global_state.active_tasks += [{"task": $task, "terminal": $terminal_id, "state": $state}]
        elif $state == "blocked" then
           .global_state.blocked_tasks += [{"task": $task, "terminal": $terminal_id, "state": $state}]
        else . end' \
       "$COORDINATION_HUB" > "${COORDINATION_HUB}.tmp" && mv "${COORDINATION_HUB}.tmp" "$COORDINATION_HUB"
    
    log_coordination "TaskStateUpdate" "Task $task state: $state" "$terminal_id"
}

# Message listener for individual terminals
start_message_listener() {
    local terminal_id="$1"
    
    while true; do
        # Check for messages in terminal's queue
        local message_count
        message_count=$(jq --arg terminal_id "$terminal_id" '.terminals[$terminal_id].message_queue | length' "$TERMINAL_REGISTRY")
        
        if [[ "$message_count" -gt 0 ]]; then
            # Process next message
            local message
            message=$(jq --arg terminal_id "$terminal_id" '.terminals[$terminal_id].message_queue[0]' "$TERMINAL_REGISTRY")
            
            # Remove processed message from queue
            jq --arg terminal_id "$terminal_id" '.terminals[$terminal_id].message_queue = .terminals[$terminal_id].message_queue[1:]' \
               "$TERMINAL_REGISTRY" > "${TERMINAL_REGISTRY}.tmp" && mv "${TERMINAL_REGISTRY}.tmp" "$TERMINAL_REGISTRY"
            
            # Process message
            process_terminal_message "$terminal_id" "$message"
        fi
        
        sleep 2
    done
}

# Process incoming messages for terminal
process_terminal_message() {
    local terminal_id="$1"
    local message="$2"
    
    local message_type
    message_type=$(jq -r '.type' <<< "$message")
    
    local content
    content=$(jq -r '.content' <<< "$message")
    
    local from_terminal
    from_terminal=$(jq -r '.from' <<< "$message")
    
    case "$message_type" in
        "task_handoff")
            log_coordination "MessageReceived" "Task handoff received: $content" "$terminal_id"
            # Terminal should process the handed-off task
            ;;
        "approval_request")
            log_coordination "MessageReceived" "Approval request: $content" "$terminal_id"
            # Terminal should prompt for approval
            ;;
        "status_update")
            log_coordination "MessageReceived" "Status update: $content" "$terminal_id"
            ;;
        "coordination_request")
            log_coordination "MessageReceived" "Coordination request: $content" "$terminal_id"
            ;;
        *)
            log_coordination "MessageReceived" "Unknown message type: $message_type" "$terminal_id"
            ;;
    esac
}

# Show coordination status
show_coordination_status() {
    echo "🤝 Terminal Coordination Hub Status"
    echo "===================================="
    
    echo "Registered Terminals:"
    jq -r '.terminals | to_entries[] | "  \(.key): \(.value.role) (\(.value.status)) - PID \(.value.pid)"' "$TERMINAL_REGISTRY"
    
    echo ""
    echo "Active Tasks:"
    jq -r '.global_state.active_tasks[] | "  \(.task) -> \(.terminal) (\(.state))"' "$COORDINATION_HUB" 2>/dev/null || echo "  None"
    
    echo ""
    echo "Blocked Tasks:"
    jq -r '.global_state.blocked_tasks[] | "  \(.task) -> \(.terminal) (\(.state))"' "$COORDINATION_HUB" 2>/dev/null || echo "  None"
    
    echo ""
    echo "Coordination Metrics:"
    jq -r '.metrics | "  Events: \(.coordination_events)\n  Handoffs: \(.successful_handoffs)\n  Conflicts Resolved: \(.conflict_resolutions)"' "$COORDINATION_HUB"
}

# Main command interface
case "${1:-help}" in
    "init")
        init_coordination
        echo "✅ Terminal coordination hub initialized"
        ;;
    "register")
        if [[ $# -ge 3 ]]; then
            register_terminal "$2" "$3" "$4" "${5:-$$}"
        else
            echo "Usage: $0 register <terminal_id> <role> <capabilities> [pid]"
        fi
        ;;
    "message")
        if [[ $# -ge 4 ]]; then
            send_message "$2" "$3" "$4" "$5" "${6:-normal}"
        else
            echo "Usage: $0 message <from> <to> <type> <content> [priority]"
        fi
        ;;
    "broadcast")
        if [[ $# -ge 3 ]]; then
            broadcast_message "$2" "$3" "$4" "${5:-normal}"
        else
            echo "Usage: $0 broadcast <from> <type> <content> [priority]"
        fi
        ;;
    "coordinate")
        if [[ $# -ge 3 ]]; then
            coordinate_task "$2" "$3" "$4" "${5:-any}"
        else
            echo "Usage: $0 coordinate <terminal> <task_type> <details> [required_role]"
        fi
        ;;
    "status")
        show_coordination_status
        ;;
    "help"|*)
        cat << EOF
Terminal Coordination Hub - Synergistic Development Orchestration

USAGE:
    $0 <command> [args...]

COMMANDS:
    init                                           Initialize coordination hub
    register <terminal_id> <role> <capabilities>   Register terminal
    message <from> <to> <type> <content>          Send inter-terminal message
    broadcast <from> <type> <content>             Broadcast to all terminals
    coordinate <terminal> <task> <details>        Coordinate task execution
    status                                        Show coordination status
    help                                         Show this help message

TERMINAL ROLES:
    main     - Primary development terminal
    monitor  - System monitoring and health
    agent    - AI agent coordination
    build    - Build and deployment tasks
    test     - Testing and validation

MESSAGE TYPES:
    task_handoff         - Hand off task to another terminal
    approval_request     - Request approval for critical task
    status_update        - Share status information
    coordination_request - Request coordination assistance

EXAMPLES:
    $0 init
    $0 register "dev-main" "main" "development,coding,debugging"
    $0 message "dev-main" "test-runner" "task_handoff" "Run unit tests"
    $0 broadcast "monitor" "status_update" "High CPU usage detected"
    $0 coordinate "dev-main" "deployment" "Deploy to staging" "build"

FEATURES:
    - Inter-terminal message passing
    - Task coordination and handoff
    - Role-based terminal assignment  
    - Approval workflows for critical tasks
    - Shared state management
    - Conflict resolution
    - Performance metrics tracking

LOG FILES:
    Coordination log: $COORDINATION_LOG
    Terminal registry: $TERMINAL_REGISTRY
    Coordination hub: $COORDINATION_HUB

EOF
        ;;
esac

exit 0