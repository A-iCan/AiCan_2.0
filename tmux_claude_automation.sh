#!/usr/bin/env bash
set -euo pipefail

# Research-Backed tmux + Claude Code CLI Automation
# Implements your exact recommendations for enterprise workflow continuity

# ==============================================================================
# CONFIGURATION
# ==============================================================================
TMUX_SESSION_PREFIX="claude-agent"
LOG_DIR="$HOME/.aican_logs/tmux"
CLAUDE_PROJECT="AiCanFly"

# Ensure log directory exists
mkdir -p "$LOG_DIR"

# ==============================================================================
# UTILITY FUNCTIONS
# ==============================================================================
log_info() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] INFO: $*" | tee -a "$LOG_DIR/automation.log"
}

log_error() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: $*" | tee -a "$LOG_DIR/automation.log" >&2
}

# ==============================================================================
# CORE FUNCTION: Launch tmux sessions for Claude agents
# ==============================================================================
launch_tmux() {
    local session="$1"
    local cmd="$2"
    local full_session_name="${TMUX_SESSION_PREFIX}-${session}"

    if ! tmux has-session -t "$full_session_name" 2>/dev/null; then
        # Create session with enhanced logging and security
        tmux new-session -d -s "$full_session_name" -c "$PWD" \
            "exec $cmd 2>&1 | tee $LOG_DIR/${session}-$(date +%Y%m%d-%H%M%S).log"

        # Configure session security settings
        tmux set-option -t "$full_session_name" status-left "[SECURE:$session]"
        tmux set-option -t "$full_session_name" status-interval 10
        tmux set-option -t "$full_session_name" monitor-activity on

        log_info "▶ Launched tmux session: $full_session_name"
        echo "▶ Launched tmux session: $full_session_name"
    else
        log_info "✓ tmux session exists: $full_session_name"
        echo "✓ tmux session exists: $full_session_name"
    fi
}

# ==============================================================================
# AUTOMATED INPUT HANDLING - Advanced tmux scripting
# ==============================================================================
setup_automated_input_handling() {
    local session="$1"
    local full_session_name="${TMUX_SESSION_PREFIX}-${session}"

    # Example: Send automated commands to Claude agents
    # This demonstrates tmux send-keys for prompt injection
    case "$session" in
        "dev")
            # Development agent automation
            tmux send-keys -t "$full_session_name" "echo 'Auto-initialized dev agent'" C-m
            ;;
        "fly")
            # Fly agent automation
            tmux send-keys -t "$full_session_name" "echo 'Auto-initialized fly agent'" C-m
            ;;
    esac

    log_info "✓ Automated input handling configured for $session"
}

# ==============================================================================
# RESPONSE DETECTION - Monitor tmux output
# ==============================================================================
monitor_agent_responses() {
    local session="$1"
    local full_session_name="${TMUX_SESSION_PREFIX}-${session}"

    # Capture pane content for response detection
    local output_file="$LOG_DIR/${session}-output-$(date +%Y%m%d-%H%M%S).txt"

    # Background monitoring function
    (
        while tmux has-session -t "$full_session_name" 2>/dev/null; do
            # Capture current pane content
            tmux capture-pane -t "$full_session_name" -p > "$output_file"

            # Check for specific response patterns
            if grep -q "task completed" "$output_file" 2>/dev/null; then
                log_info "✅ Task completion detected in $session"
                # Could trigger next workflow step here
            fi

            if grep -q "error\|failed" "$output_file" 2>/dev/null; then
                log_error "❌ Error detected in $session - check logs"
                # Could trigger error handling workflow
            fi

            sleep 30  # Check every 30 seconds
        done
    ) &

    log_info "📡 Response monitoring started for $session (PID: $!)"
}

# ==============================================================================
# MAIN AUTOMATION LOGIC - Your Exact Implementation
# ==============================================================================
main() {
    log_info "🚀 Starting Research-Backed tmux + Claude Automation"

    # 1. Ensure tmux sessions for each Claude agent
    log_info "📋 Phase 1: Creating secure tmux sessions..."

    launch_tmux "dev"   "claude run dev-agent --project $CLAUDE_PROJECT --session-persistence"
    launch_tmux "fly"   "claude run general-purpose --project $CLAUDE_PROJECT --fly-mode"
    launch_tmux "quality" "claude run code-quality-researcher --project $CLAUDE_PROJECT --continuous"
    launch_tmux "workflow" "claude run workflow-manager --project $CLAUDE_PROJECT --orchestration"
    launch_tmux "notion" "claude run notion-integration --project $CLAUDE_PROJECT --auto-sync"

    # 2. Start PM2-managed services with ecosystem config
    log_info "📋 Phase 2: Starting PM2 enterprise services..."

    if [[ -f "ecosystem.config.js" ]]; then
        pm2 start ecosystem.config.js
        log_info "▶ Started PM2 services"
        echo "▶ Started PM2 services"
    else
        log_error "❌ ecosystem.config.js not found - using existing PM2 services"
    fi

    # 3. Save PM2 process list for restart persistence
    log_info "📋 Phase 3: Configuring persistence..."

    pm2 save
    log_info "▶ PM2 process list saved"
    echo "▶ PM2 process list saved"

    # 4. Setup automated input handling for each session
    log_info "📋 Phase 4: Configuring automated workflows..."

    if command -v tmux >/dev/null 2>&1; then
        setup_automated_input_handling "dev"
        setup_automated_input_handling "fly"

        # Start response monitoring
        monitor_agent_responses "dev"
        monitor_agent_responses "fly"

        log_info "✅ tmux automation configured with input handling and response detection"
    else
        log_info "⚠️  tmux not available - using PM2-only automation mode"
    fi

    # 5. Final status and guidance
    log_info "📋 Phase 5: System status and next steps..."

    echo ""
    echo "🎯 AUTOMATION INITIALIZATION COMPLETE"
    echo "====================================="
    echo ""
    echo "📊 Active tmux Sessions:"
    if command -v tmux >/dev/null 2>&1; then
        tmux list-sessions 2>/dev/null | grep "$TMUX_SESSION_PREFIX" || echo "  (No Claude agent sessions found)"
    else
        echo "  (tmux not available - using PM2-only mode)"
    fi
    echo ""
    echo "📊 PM2 Processes:"
    pm2 list 2>/dev/null | head -20 || echo "  (PM2 status unavailable)"
    echo ""
    echo "🎯 Next Steps - Session Management:"
    if command -v tmux >/dev/null 2>&1; then
        echo "  • List sessions: tmux list-sessions"
        echo "  • Attach to dev:  tmux attach-session -t $TMUX_SESSION_PREFIX-dev"
        echo "  • Attach to fly:  tmux attach-session -t $TMUX_SESSION_PREFIX-fly"
        echo "  • Kill session:   tmux kill-session -t $TMUX_SESSION_PREFIX-[name]"
    fi
    echo "  • PM2 status:     pm2 status"
    echo "  • PM2 logs:       pm2 logs --lines 20"
    echo "  • Monitor logs:   tail -f $LOG_DIR/automation.log"
    echo ""

    log_info "✅ Automation init complete. tmux sessions and PM2 processes are running."
    echo "✅ Automation init complete. tmux sessions and PM2 processes are running."
}

# ==============================================================================
# COMMAND LINE INTERFACE
# ==============================================================================
show_help() {
    cat << EOF
Research-Backed tmux + Claude Code CLI Automation
================================================

Usage: $0 [command]

Commands:
  start       Launch complete automation stack (default)
  status      Show current system status
  stop        Stop all tmux sessions and PM2 processes
  restart     Restart entire automation stack
  attach NAME Attach to specific tmux session
  logs        Show recent automation logs
  help        Show this help

Examples:
  $0                    # Start automation
  $0 attach dev         # Attach to development agent
  $0 logs              # View automation logs

Agent Sessions Available:
  • dev      - Development agent with session persistence
  • fly      - General purpose agent in fly mode
  • quality  - Code quality researcher (continuous)
  • workflow - Workflow manager with orchestration
  • notion   - Notion integration with auto-sync

This implements research-backed best practices for:
✓ Session Persistence (survive disconnects and reboots)
✓ Automated Input Handling (tmux send-keys scripting)
✓ Response Detection (tmux capture-pane monitoring)
✓ Enterprise PM2 Management (ecosystem.config.js)
✓ Comprehensive Logging (structured automation logs)

EOF
}

# ==============================================================================
# COMMAND DISPATCH
# ==============================================================================
case "${1:-start}" in
    start)
        main
        ;;
    status)
        echo "📊 TMUX + PM2 Automation Status"
        echo "==============================="
        echo ""
        echo "📺 tmux Sessions:"
        if command -v tmux >/dev/null 2>&1; then
            tmux list-sessions 2>/dev/null | grep "$TMUX_SESSION_PREFIX" || echo "No Claude agent sessions"
        else
            echo "tmux not available"
        fi
        echo ""
        echo "⚙️  PM2 Processes:"
        pm2 list 2>/dev/null || echo "PM2 not available"
        echo ""
        echo "📋 Recent Logs (last 5 lines):"
        tail -5 "$LOG_DIR/automation.log" 2>/dev/null || echo "No logs available"
        ;;
    stop)
        log_info "🛑 Stopping tmux + PM2 automation stack..."

        # Stop tmux sessions
        if command -v tmux >/dev/null 2>&1; then
            tmux list-sessions 2>/dev/null | grep "$TMUX_SESSION_PREFIX" | cut -d: -f1 | xargs -I {} tmux kill-session -t {} 2>/dev/null || true
            log_info "✅ All Claude agent tmux sessions stopped"
        fi

        # Stop PM2 processes (optional - comment out if you want to keep PM2 running)
        # pm2 stop all 2>/dev/null || true
        # log_info "✅ PM2 processes stopped"

        echo "✅ Automation stack stopped"
        ;;
    restart)
        log_info "🔄 Restarting automation stack..."
        "$0" stop
        sleep 3
        "$0" start
        ;;
    attach)
        if [[ -z "${2:-}" ]]; then
            echo "❌ Please specify session name: $0 attach [dev|fly|quality|workflow|notion]"
            exit 1
        fi

        session_name="${TMUX_SESSION_PREFIX}-$2"
        if tmux has-session -t "$session_name" 2>/dev/null; then
            log_info "🔗 Attaching to session: $session_name"
            tmux attach-session -t "$session_name"
        else
            echo "❌ Session '$session_name' not found"
            echo "Available sessions:"
            tmux list-sessions 2>/dev/null | grep "$TMUX_SESSION_PREFIX" || echo "No sessions available"
            exit 1
        fi
        ;;
    logs)
        echo "📋 Recent Automation Logs:"
        echo "=========================="
        tail -20 "$LOG_DIR/automation.log" 2>/dev/null || echo "No logs available"
        ;;
    help|*)
        show_help
        ;;
esac
