#!/usr/bin/env bash
# Description: Runs ShellCheck and shfmt on all framework scripts.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/../lib/_init.sh"

main() {
    log::info "Starting script linting and formatting checks..."

    if ! command_exists shellcheck || ! command_exists shfmt; then
        die "Required tools missing. Run './dev bootstrap'."
    fi

    # 1. ShellCheck (Linting)
    log::info "Running ShellCheck..."
    find "${NEXUS_ROOT}/tools" -type f -name "*.sh" -print0 | xargs -0 shellcheck || die "ShellCheck failed."
    shellcheck "${NEXUS_ROOT}/dev" || die "ShellCheck failed on dispatcher."

    # 2. shfmt (Formatting Check)
    log::info "Checking formatting with shfmt..."
    # Use -d (diff) to check without modifying files.
    if ! shfmt -d "${NEXUS_ROOT}/tools" "${NEXUS_ROOT}/dev"; then
        log::error "Formatting issues found."
        echo "Please run 'shfmt -w tools dev' locally to fix."
        exit 1
    fi

    log::success "All scripts passed quality checks."
}

main "$@"
