#!/usr/bin/env bash
# Description: AiCan Fly project management and monitoring commands

# Initialize the Nexus environment
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -z "${NEXUS_ROOT:-}" ]]; then
    export NEXUS_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
fi
source "${NEXUS_ROOT}/tools/lib/_init.sh"

usage() {
    cat << 'EOF'
AiCan Fly - 24-Hour AI App Factory

USAGE:
  ./dev aican <command> [options]

COMMANDS:
  start <project>     Start new project with tmux orchestration
  status [project]    Show project status and logs
  attach <project>    Attach to project tmux session
  logs <project>      Show project logs
  phase <project> <phase>  Run specific phase
  stop <project>      Stop project and cleanup
  list                List all active projects
  monitor             Start monitoring dashboard
  webhook <project>   Test webhook integration

PHASES:
  capture             Requirements and setup
  enrich              Content and asset generation
  research            Validation and analysis
  build               Implementation and testing
  deploy              Production deployment

EXAMPLES:
  ./dev aican start MyApp
  ./dev aican phase MyApp capture
  ./dev aican status MyApp
  ./dev aican logs MyApp

INTEGRATION:
  Auto-Responder:     Automatic prompt handling
  Notion Webhooks:    Phase notifications
  tmux Orchestration: Multi-terminal management
  Claude Code CLI:    AI-powered development

For more info: cat NOTION_AI_OPS_PROMPTS.md
EOF
}

main() {
    local cmd="${1:-}"

    case "$cmd" in
        start)
            start_project "${2:-}"
            ;;
        status)
            show_status "${2:-}"
            ;;
        attach)
            attach_project "${2:-}"
            ;;
        logs)
            show_logs "${2:-}"
            ;;
        phase)
            run_phase "${2:-}" "${3:-}"
            ;;
        stop)
            stop_project "${2:-}"
            ;;
        list)
            list_projects
            ;;
        monitor)
            start_monitor
            ;;
        webhook)
            test_webhook "${2:-}"
            ;;
        help|--help|-h)
            usage
            ;;
        "")
            usage
            ;;
        *)
            log::error "Unknown command: $cmd"
            usage
            exit 1
            ;;
    esac
}

start_project() {
    local project="${1:-}"

    if [[ -z "$project" ]]; then
        die "Project name required. Usage: ./dev aican start <project>"
    fi

    log::info "Starting AiCan project: $project"

    # Check if bootstrap script exists
    if [[ ! -f "$NEXUS_ROOT/aican_boot.sh" ]]; then
        die "Bootstrap script not found. Run from project root directory."
    fi

    # Run the bootstrap script
    cd "$NEXUS_ROOT"
    exec bash aican_boot.sh "$project"
}

show_status() {
    local project="${1:-}"

    if [[ -z "$project" ]]; then
        log::info "Showing status for all projects"
        list_projects
        return
    fi

    local session="aican_${project}"
    local logdir="$NEXUS_ROOT/.aican_logs/${project}"

    echo "📊 AiCan Status - Project: $project"
    echo "🖥️  Session: $session"
    echo "📁 Logs: $logdir"
    echo

    if tmux has-session -t "$session" 2>/dev/null; then
        echo "✅ tmux session active"
        echo "🪟 Windows:"
        tmux list-windows -t "$session" -F "   #{window_name}: #{window_active}" 2>/dev/null || echo "   Unable to list windows"
    else
        echo "❌ tmux session not found"
    fi

    echo
    echo "📊 Recent activity:"
    if [[ -f "$logdir/pipeline.log" ]]; then
        tail -5 "$logdir/pipeline.log" | sed 's/^/   /'
    else
        echo "   No pipeline activity yet"
    fi

    echo
    echo "🔧 Commands:"
    echo "   Attach: ./dev aican attach $project"
    echo "   Phase:  ./dev aican phase $project <capture|enrich|research|build|deploy>"
    echo "   Logs:   ./dev aican logs $project"
    echo "   Stop:   ./dev aican stop $project"
}

attach_project() {
    local project="${1:-}"

    if [[ -z "$project" ]]; then
        die "Project name required. Usage: ./dev aican attach <project>"
    fi

    local session="aican_${project}"

    if tmux has-session -t "$session" 2>/dev/null; then
        log::info "Attaching to project: $project"
        exec tmux attach -t "$session"
    else
        die "Project session not found: $session. Start it with: ./dev aican start $project"
    fi
}

show_logs() {
    local project="${1:-}"

    if [[ -z "$project" ]]; then
        die "Project name required. Usage: ./dev aican logs <project>"
    fi

    local logdir="$NEXUS_ROOT/.aican_logs/${project}"

    if [[ ! -d "$logdir" ]]; then
        die "Log directory not found: $logdir"
    fi

    echo "📊 AiCan Logs - Project: $project"
    echo "📁 Directory: $logdir"
    echo

    # Show available log files
    if ls "$logdir"/*.log >/dev/null 2>&1; then
        echo "📄 Available logs:"
        ls -la "$logdir"/*.log | awk '{print "   " $9 " (" $5 " bytes, " $6 " " $7 " " $8 ")"}'
        echo

        # Show recent pipeline activity
        if [[ -f "$logdir/pipeline.log" ]]; then
            echo "🔄 Recent pipeline activity:"
            tail -10 "$logdir/pipeline.log" | sed 's/^/   /'
            echo
        fi

        # Offer to tail a specific log
        echo "💡 To follow logs: tail -f $logdir/<log_file>"
        echo "💡 To follow all:  tail -f $logdir/*.log"
    else
        echo "   No log files found yet"
    fi
}

run_phase() {
    local project="${1:-}"
    local phase="${2:-}"

    if [[ -z "$project" ]]; then
        die "Project name required. Usage: ./dev aican phase <project> <phase>"
    fi

    if [[ -z "$phase" ]]; then
        die "Phase required. Usage: ./dev aican phase $project <capture|enrich|research|build|deploy>"
    fi

    local session="aican_${project}"

    # Validate phase
    case "$phase" in
        capture|enrich|research|build|deploy)
            ;;
        *)
            die "Invalid phase: $phase. Valid phases: capture, enrich, research, build, deploy"
            ;;
    esac

    if ! tmux has-session -t "$session" 2>/dev/null; then
        die "Project session not found: $session. Start it with: ./dev aican start $project"
    fi

    log::info "Running phase '$phase' for project '$project'"

    # Switch to the phase window if it exists
    tmux select-window -t "$session:$phase" 2>/dev/null || true

    # Check for Auto-Responder
    local approve_cmd=""
    if [[ -f "$NEXUS_ROOT/tools/commands/approve.sh" ]] && [[ -x "$NEXUS_ROOT/tools/commands/approve.sh" ]]; then
        approve_cmd="$NEXUS_ROOT/tools/commands/approve.sh "
    fi

    # Run the phase
    cd "$NEXUS_ROOT"
    ${approve_cmd}claude run "$phase"
}

stop_project() {
    local project="${1:-}"

    if [[ -z "$project" ]]; then
        die "Project name required. Usage: ./dev aican stop <project>"
    fi

    local session="aican_${project}"

    if tmux has-session -t "$session" 2>/dev/null; then
        log::info "Stopping project: $project"
        tmux kill-session -t "$session"
        log::info "✅ Project stopped: $project"
    else
        log::warn "Project session not found: $session"
    fi
}

list_projects() {
    echo "📊 AiCan Projects"
    echo

    # List tmux sessions that match our pattern
    local sessions=$(tmux list-sessions -F "#{session_name}" 2>/dev/null | grep "^aican_" || true)

    if [[ -z "$sessions" ]]; then
        echo "   No active projects found"
        echo
        echo "💡 Start a new project: ./dev aican start <project_name>"
        return
    fi

    echo "🖥️  Active Sessions:"
    for session in $sessions; do
        local project=${session#aican_}
        local windows=$(tmux list-windows -t "$session" -F "#{window_name}" 2>/dev/null | wc -l || echo "0")
        echo "   $project ($windows windows)"
    done

    echo
    echo "📁 Log Directories:"
    if [[ -d "$NEXUS_ROOT/.aican_logs" ]]; then
        ls -1 "$NEXUS_ROOT/.aican_logs" 2>/dev/null | sed 's/^/   /' || echo "   No log directories found"
    else
        echo "   No log directories found"
    fi
}

start_monitor() {
    log::info "Starting AiCan monitoring dashboard..."

    # Check for active projects
    local sessions=$(tmux list-sessions -F "#{session_name}" 2>/dev/null | grep "^aican_" || true)

    if [[ -z "$sessions" ]]; then
        log::warn "No active AiCan projects found"
        echo "💡 Start a project first: ./dev aican start <project_name>"
        return
    fi

    # Create monitor session if it doesn't exist
    local monitor_session="aican_monitor"

    if tmux has-session -t "$monitor_session" 2>/dev/null; then
        log::info "Attaching to existing monitor session"
        exec tmux attach -t "$monitor_session"
    else
        log::info "Creating new monitor session"
        tmux new-session -d -s "$monitor_session" -n overview \
            "bash -lc 'watch -n 5 \"./dev aican list\"; exec bash'"

        # Add window for each active project
        for session in $sessions; do
            local project=${session#aican_}
            tmux new-window -t "$monitor_session" -n "$project" \
                "bash -lc 'echo Monitor: $project; tail -f .aican_logs/$project/*.log 2>/dev/null || echo No logs yet; exec bash'"
        done

        tmux select-window -t "$monitor_session:overview"
        exec tmux attach -t "$monitor_session"
    fi
}

test_webhook() {
    local project="${1:-TestProject}"

    log::info "Testing webhook integration for project: $project"

    if [[ -z "${N8N_URL:-}" ]]; then
        log::warn "N8N_URL not set. Webhook testing requires configuration."
        echo "💡 Set N8N_URL environment variable"
        return
    fi

    local phases=("capture" "enrich" "research" "build" "deploy")

    for phase in "${phases[@]}"; do
        local webhook_url="${N8N_URL%/}/webhook/aican-${phase}"
        local payload=$(jq -n \
            --arg project "$project" \
            --arg phase "$phase" \
            --arg timestamp "$(date -u +"%Y-%m-%dT%H:%M:%S.%3NZ")" \
            --arg status "test" \
            '{project: $project, phase: $phase, timestamp: $timestamp, status: $status}')

        echo "🔗 Testing webhook: $webhook_url"
        if curl -s -f -X POST "$webhook_url" \
            -H "Content-Type: application/json" \
            -d "$payload" >/dev/null 2>&1; then
            echo "   ✅ $phase webhook successful"
        else
            echo "   ❌ $phase webhook failed"
        fi
    done
}

main "$@"
