#!/usr/bin/env bash
set -euo pipefail

# AiCan TMUX Agent Session Manager
# Enterprise-grade session management with health monitoring

TMUX_SESSION_PREFIX="aican"
TMUX_LOG_DIR="$HOME/.aican_logs/tmux"
HEALTH_CHECK_INTERVAL=30

# Ensure log directory exists
mkdir -p "$TMUX_LOG_DIR"

log_info() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] INFO: $*" | tee -a "$TMUX_LOG_DIR/tmux_manager.log"
}

log_error() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: $*" | tee -a "$TMUX_LOG_DIR/tmux_manager.log" >&2
}

ensure_tmux_session() {
    local session="$1"
    local command="$2"
    local window_name="${3:-main}"

    if tmux has-session -t "$session" 2>/dev/null; then
        log_info "✓ TMUX session '$session' already exists"
        return 0
    else
        log_info "→ Creating TMUX session '$session' with command: $command"

        # Create session with logging
        tmux new-session -d -s "$session" -c "$PWD" \
            "exec $command 2>&1 | tee $TMUX_LOG_DIR/${session}.log"

        # Set window name
        tmux rename-window -t "$session:0" "$window_name"

        # Verify session was created
        if tmux has-session -t "$session" 2>/dev/null; then
            log_info "✅ Started TMUX session '$session' successfully"
            return 0
        else
            log_error "❌ Failed to create TMUX session '$session'"
            return 1
        fi
    fi
}

check_session_health() {
    local session="$1"

    if tmux has-session -t "$session" 2>/dev/null; then
        # Check if session has active panes
        local pane_count=$(tmux list-panes -t "$session" 2>/dev/null | wc -l)

        if [ "$pane_count" -gt 0 ]; then
            log_info "🟢 Session '$session' is healthy ($pane_count panes active)"
            return 0
        else
            log_error "🔴 Session '$session' has no active panes"
            return 1
        fi
    else
        log_error "🔴 Session '$session' does not exist"
        return 1
    fi
}

restart_failed_session() {
    local session="$1"
    local command="$2"
    local window_name="${3:-main}"

    log_info "🔄 Restarting failed session '$session'"

    # Kill existing session if it exists
    tmux kill-session -t "$session" 2>/dev/null || true

    # Wait a moment
    sleep 2

    # Recreate session
    ensure_tmux_session "$session" "$command" "$window_name"
}

monitor_sessions() {
    log_info "🏥 Starting session health monitoring (interval: ${HEALTH_CHECK_INTERVAL}s)"

    while true; do
        for session_info in "${AGENT_SESSIONS[@]}"; do
            IFS="|" read -r session command window_name <<< "$session_info"

            if ! check_session_health "$session"; then
                log_error "⚠️  Session '$session' failed health check, restarting..."
                restart_failed_session "$session" "$command" "$window_name"
            fi
        done

        sleep "$HEALTH_CHECK_INTERVAL"
    done
}

# Agent session configurations
AGENT_SESSIONS=(
    "${TMUX_SESSION_PREFIX}_orchestrator|python3 simple_production.py|production"
    "${TMUX_SESSION_PREFIX}_collab|bash -c 'while true; do claude run collab-agent --project AiCanFly || sleep 60; done'|collaboration"
    "${TMUX_SESSION_PREFIX}_research|bash -c 'while true; do claude run research-agent --project AiCanFly || sleep 120; done'|research"
    "${TMUX_SESSION_PREFIX}_design|bash -c 'while true; do claude run design-agent --project AiCanFly || sleep 180; done'|design"
    "${TMUX_SESSION_PREFIX}_dev|bash -c 'while true; do claude run dev-agent --project AiCanFly || sleep 90; done'|development"
    "${TMUX_SESSION_PREFIX}_qa|bash -c 'while true; do claude run qa-agent --project AiCanFly || sleep 150; done'|quality_assurance"
)

main() {
    log_info "🚀 Starting AiCan TMUX Agent Management System"

    # Check if tmux is available
    if ! command -v tmux >/dev/null 2>&1; then
        log_error "❌ tmux is not installed. Skipping tmux session management."
        log_info "💡 Agent management will rely on PM2 processes only."
        return 0
    fi

    # Create all agent sessions
    local success_count=0
    local total_count=${#AGENT_SESSIONS[@]}

    for session_info in "${AGENT_SESSIONS[@]}"; do
        IFS="|" read -r session command window_name <<< "$session_info"

        if ensure_tmux_session "$session" "$command" "$window_name"; then
            ((success_count++))
        fi
    done

    log_info "📊 Session Creation Summary: $success_count/$total_count sessions created"

    # Display session status
    log_info "📋 Active TMUX Sessions:"
    tmux list-sessions 2>/dev/null | grep "^${TMUX_SESSION_PREFIX}" | while read -r session_line; do
        log_info "  - $session_line"
    done

    # Start monitoring in background if requested
    if [[ "${1:-}" == "--monitor" ]]; then
        log_info "🔄 Starting background health monitoring..."
        monitor_sessions &
        monitor_pid=$!

        # Create PID file for monitoring process
        echo $monitor_pid > "$TMUX_LOG_DIR/monitor.pid"
        log_info "📝 Monitor PID: $monitor_pid (saved to $TMUX_LOG_DIR/monitor.pid)"

        # Trap signals for graceful shutdown
        trap 'log_info "🛑 Stopping health monitor..."; kill $monitor_pid 2>/dev/null; exit 0' INT TERM

        # Keep script running
        wait $monitor_pid
    fi

    log_info "✅ TMUX agent management setup complete"
}

# Command-line interface
case "${1:-start}" in
    start)
        main
        ;;
    monitor)
        main --monitor
        ;;
    status)
        echo "📊 TMUX Session Status:"
        tmux list-sessions 2>/dev/null | grep "^${TMUX_SESSION_PREFIX}" || echo "No AiCan sessions found"
        ;;
    stop)
        log_info "🛑 Stopping all AiCan TMUX sessions..."
        tmux list-sessions 2>/dev/null | grep "^${TMUX_SESSION_PREFIX}" | cut -d: -f1 | xargs -I {} tmux kill-session -t {}

        # Stop monitor if running
        if [[ -f "$TMUX_LOG_DIR/monitor.pid" ]]; then
            monitor_pid=$(cat "$TMUX_LOG_DIR/monitor.pid")
            kill "$monitor_pid" 2>/dev/null || true
            rm -f "$TMUX_LOG_DIR/monitor.pid"
        fi

        log_info "✅ All AiCan TMUX sessions stopped"
        ;;
    logs)
        echo "📋 Recent TMUX logs:"
        tail -n 20 "$TMUX_LOG_DIR/tmux_manager.log" 2>/dev/null || echo "No logs found"
        ;;
    attach)
        session="${2:-${TMUX_SESSION_PREFIX}_orchestrator}"
        if tmux has-session -t "$session" 2>/dev/null; then
            log_info "🔗 Attaching to session: $session"
            tmux attach-session -t "$session"
        else
            log_error "❌ Session '$session' not found"
            exit 1
        fi
        ;;
    help|*)
        echo "AiCan TMUX Agent Manager"
        echo "Usage: $0 [command]"
        echo ""
        echo "Commands:"
        echo "  start      - Start all agent sessions (default)"
        echo "  monitor    - Start with health monitoring"
        echo "  status     - Show session status"
        echo "  stop       - Stop all sessions"
        echo "  logs       - Show recent logs"
        echo "  attach [session] - Attach to session"
        echo "  help       - Show this help"
        ;;
esac
