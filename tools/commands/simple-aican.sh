#!/usr/bin/env bash
# Description: Simple AiCan Fly interface (no tmux required)

# Initialize the Nexus environment
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -z "${NEXUS_ROOT:-}" ]]; then
    export NEXUS_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
fi
source "${NEXUS_ROOT}/tools/lib/_init.sh"

usage() {
    cat << 'EOF'
Simple AiCan Fly - 24-Hour AI App Factory (tmux-free mode)

USAGE:
  ./dev simple-aican <command> [options]

COMMANDS:
  tu <goal>              Start Tu orchestration (central conductor)
  phase <phase>          Run specific phase directly
  status                 Show system status
  test                   Test system components

PHASES:
  capture               Requirements and setup
  enrich                Content and asset generation
  research              Validation and analysis
  build                 Implementation and testing
  deploy                Production deployment

TU ORCHESTRATION (RECOMMENDED):
  ./dev simple-aican tu "Build productivity dashboard"

  This routes everything through Tu supervisor with approval gates,
  following the proper orchestration pattern.

DIRECT PHASES (ADVANCED):
  ./dev simple-aican phase capture
  ./dev simple-aican phase build

EXAMPLES:
  ./dev simple-aican tu "Create social media analytics app"
  ./dev simple-aican status
  ./dev simple-aican test

INTEGRATION:
  Auto-Responder:     Automatic prompt handling
  Tu Supervisor:      Central orchestration with approval gates
  Claude Code CLI:    AI-powered development phases

This is the tmux-free version. For full multi-terminal orchestration,
install tmux and use: ./dev aican
EOF
}

run_tu_orchestration() {
    local goal="${1:-}"

    if [[ -z "$goal" ]]; then
        die "Goal required. Usage: ./dev simple-aican tu \"<your goal>\""
    fi

    log::info "🤖 Starting Tu Orchestration"
    log::info "🎯 Goal: $goal"

    # Check if Tu supervisor exists
    local tu_script="$NEXUS_ROOT/apps/aican-dev/agents/tu_supervisor.py"
    if [[ ! -f "$tu_script" ]]; then
        die "Tu supervisor not found at: $tu_script"
    fi

    # Run Tu orchestration
    cd "$NEXUS_ROOT"
    python3 "$tu_script" --goal "$goal" --source "simple_cli"

    local exit_code=$?
    case $exit_code in
        0)
            log::info "✅ Tu orchestration completed successfully"
            ;;
        1)
            log::error "❌ Tu orchestration failed"
            ;;
        2)
            log::info "⏸️  Tu orchestration paused for approval"
            log::info "💡 Check logs for thread ID and approval instructions"
            ;;
        *)
            log::warn "Tu orchestration exited with code: $exit_code"
            ;;
    esac
}

run_direct_phase() {
    local phase="${1:-}"

    if [[ -z "$phase" ]]; then
        die "Phase required. Usage: ./dev simple-aican phase <capture|enrich|research|build|deploy>"
    fi

    # Validate phase
    case "$phase" in
        capture|enrich|research|build|deploy)
            ;;
        *)
            die "Invalid phase: $phase. Valid phases: capture, enrich, research, build, deploy"
            ;;
    esac

    log::info "🔧 Running phase: $phase"
    log::warn "⚠️  Running phase directly (bypasses Tu orchestration)"
    log::info "💡 Recommended: Use Tu orchestration instead: ./dev simple-aican tu \"<goal>\""

    # Check for Auto-Responder
    local approve_cmd=""
    if [[ -f "$NEXUS_ROOT/tools/commands/approve.sh" ]] && [[ -x "$NEXUS_ROOT/tools/commands/approve.sh" ]]; then
        approve_cmd="$NEXUS_ROOT/tools/commands/approve.sh "
        log::info "✅ Using Auto-Responder for interactive commands"
    fi

    # Run the phase
    cd "$NEXUS_ROOT"
    ${approve_cmd}claude run "$phase"
}

show_system_status() {
    echo "📊 Simple AiCan Status"
    echo

    # Check Tu supervisor
    local tu_script="$NEXUS_ROOT/apps/aican-dev/agents/tu_supervisor.py"
    if [[ -f "$tu_script" ]]; then
        echo "✅ Tu Supervisor: Available"
    else
        echo "❌ Tu Supervisor: Not found"
    fi

    # Check Claude Code CLI
    if command -v claude >/dev/null 2>&1; then
        echo "✅ Claude Code CLI: $(claude --version)"
    else
        echo "❌ Claude Code CLI: Not found"
    fi

    # Check Auto-Responder
    if [[ -f "$NEXUS_ROOT/tools/commands/approve.sh" ]] && [[ -x "$NEXUS_ROOT/tools/commands/approve.sh" ]]; then
        echo "✅ Auto-Responder: Available"
    else
        echo "❌ Auto-Responder: Not available"
    fi

    # Check Python
    if command -v python3 >/dev/null 2>&1; then
        echo "✅ Python 3: $(python3 --version)"
    else
        echo "❌ Python 3: Not found"
    fi

    echo

    # Show recent Tu state files
    if ls tu-*_tu_supervisor_state.json >/dev/null 2>&1; then
        echo "📋 Recent Tu orchestrations:"
        ls -la tu-*_tu_supervisor_state.json | head -5 | while read line; do
            echo "   $line"
        done
    else
        echo "📋 No recent Tu orchestrations found"
    fi

    echo
    echo "🔧 Commands:"
    echo "   Tu orchestration: ./dev simple-aican tu \"<goal>\""
    echo "   Direct phase:     ./dev simple-aican phase <phase>"
    echo "   System test:      ./dev simple-aican test"
}

test_system() {
    log::info "🧪 Testing Simple AiCan system..."

    local errors=0

    # Test 1: Tu supervisor
    log::info "Testing Tu supervisor..."
    local tu_script="$NEXUS_ROOT/apps/aican-dev/agents/tu_supervisor.py"
    if [[ -f "$tu_script" ]]; then
        if python3 -m py_compile "$tu_script" 2>/dev/null; then
            echo "   ✅ Tu supervisor syntax OK"
        else
            echo "   ❌ Tu supervisor has syntax errors"
            ((errors++))
        fi
    else
        echo "   ❌ Tu supervisor not found"
        ((errors++))
    fi

    # Test 2: Claude Code CLI
    log::info "Testing Claude Code CLI..."
    if command -v claude >/dev/null 2>&1; then
        echo "   ✅ Claude Code CLI available"
    else
        echo "   ❌ Claude Code CLI not found"
        ((errors++))
    fi

    # Test 3: Auto-Responder
    log::info "Testing Auto-Responder..."
    if [[ -f "$NEXUS_ROOT/tools/commands/approve.sh" ]]; then
        echo "   ✅ Auto-Responder script found"
    else
        echo "   ⚠️  Auto-Responder not available (interactive commands will require manual input)"
    fi

    # Test 4: Tu commands
    log::info "Testing Tu commands..."
    if [[ -f "$NEXUS_ROOT/.claude/commands/tu/orchestrate.md" ]]; then
        echo "   ✅ Tu Claude commands available"
    else
        echo "   ❌ Tu Claude commands not found"
        ((errors++))
    fi

    echo
    if [[ $errors -eq 0 ]]; then
        log::info "🎉 All tests passed! System ready for use."
        log::info "💡 Start with: ./dev simple-aican tu \"<your goal>\""
    else
        log::error "❌ $errors test(s) failed. System may not work correctly."
    fi
}

main() {
    local cmd="${1:-}"

    case "$cmd" in
        tu)
            run_tu_orchestration "${2:-}"
            ;;
        phase)
            run_direct_phase "${2:-}"
            ;;
        status)
            show_system_status
            ;;
        test)
            test_system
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

main "$@"
