#!/usr/bin/env bash
# Description: Runs a command supervised by the Auto-Responder agent.

# Initialize the Nexus environment
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -z "${NEXUS_ROOT:-}" ]]; then
    export NEXUS_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
fi
source "${NEXUS_ROOT}/tools/lib/_init.sh"

readonly SUPERVISOR_SCRIPT="${NEXUS_ROOT}/tools/lib/pty_auto_responder.py"
readonly CONFIG_FILE="${NEXUS_ROOT}/tools/config/auto_responder.yaml"

main() {
    if [ $# -eq 0 ]; then
        cat << 'EOF'
Usage: ./dev approve <command_to_run>

The Auto-Responder agent will automatically handle common interactive prompts
based on rules defined in the configuration file.

Examples:
  ./dev approve npm install
  ./dev approve brew upgrade
  ./dev approve git push origin main
  ./dev approve ./my_installer_script.sh

Configuration: tools/config/auto_responder.yaml

⚠️  CAUTION: This tool automatically responds to prompts. Review the
    configuration file to understand what responses will be sent.
EOF
        die "Command required. See usage above."
    fi

    log::info "Initializing Auto-Responder Agent..."

    # Check Python availability
    if ! command_exists python3; then
        die "Python 3 not found. Run './dev bootstrap'."
    fi

    # Check script exists
    if [ ! -f "$SUPERVISOR_SCRIPT" ]; then
        die "Auto-Responder script not found at $SUPERVISOR_SCRIPT"
    fi

    # Check config file exists
    if [ ! -f "$CONFIG_FILE" ]; then
        log::warn "Config file not found at $CONFIG_FILE"
        log::warn "Auto-Responder will run without rules (manual mode)"
    else
        log::info "Using configuration: $CONFIG_FILE"
    fi

    # Pass all arguments to the supervisor via environment variable
    export SUPERVISOR_TARGET_CMD="$*"

    log::info "Entering supervised session for: '$*'"
    log::info "Press Ctrl+C to terminate the session"

    # Execute the Python supervisor, replacing the current shell process
    exec python3 "$SUPERVISOR_SCRIPT"
}

main "$@"
