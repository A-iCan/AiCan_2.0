#!/usr/bin/env bash
# Description: Runs unit and functional tests using Bats.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/../lib/_init.sh"

main() {
    log::info "Starting DevTools Nexus tests..."

    if ! command_exists bats; then
        die "Bats not found. Run './dev bootstrap'."
    fi

    # Run all .bats files in the tests directory
    bats "${NEXUS_ROOT}/tools/tests" || die "Tests failed."

    log::success "All tests passed."
}

main "$@"
