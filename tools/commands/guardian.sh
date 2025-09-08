#!/usr/bin/env bash
# Description: Starts an interactive session with the Session Guardian (auto-restart).

# Initialize the Nexus environment (Strict mode, Mise activation for Python)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Ensure NEXUS_ROOT is set (required by _init.sh)
if [[ -z "${NEXUS_ROOT:-}" ]]; then
    export NEXUS_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
fi
source "${NEXUS_ROOT}/tools/lib/_init.sh"

readonly SUPERVISOR_SCRIPT="${NEXUS_ROOT}/tools/lib/pty_supervisor.py"

main() {
    log::info "Initializing Session Guardian (PTY Supervisor)..."

    # _init.sh activates Mise, ensuring the correct Python version is used.
    if ! command_exists python3; then
        die "Python 3 not found. Run './dev bootstrap'."
    fi

    if [ ! -f "$SUPERVISOR_SCRIPT" ]; then
        die "Supervisor script not found at $SUPERVISOR_SCRIPT"
    fi

    # Define the command to supervise.
    # If arguments are provided, use them. Otherwise, it defaults inside the Python script.
    # Example: ./dev guardian "my_other_cli_tool --verbose"
    if [ $# -gt 0 ]; then
        export SUPERVISOR_TARGET_CMD="$*"
    # else SUPERVISOR_TARGET_CMD defaults to "claude code" inside the Python script
    fi

    log::info "Entering supervised session. The Guardian will monitor for usage limits."

    # Execute the Python supervisor. It manages the PTY and interactivity.
    # We use 'exec' so the supervisor takes over the current process.
    exec python3 "$SUPERVISOR_SCRIPT"
}

main "$@"
