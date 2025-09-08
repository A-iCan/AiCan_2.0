#!/usr/bin/env bats

# Load the script under test
setup() {
    # Source the initialization and utilities to test them
    export NEXUS_ROOT="$(cd "$(dirname "$BATS_TEST_FILENAME")/../.." && pwd)"
    # We source utils directly for testing its functions
    source "${NEXUS_ROOT}/tools/lib/utils.sh"
}

@test "utils: command_exists should find 'ls'" {
    run command_exists ls
    [ "$status" -eq 0 ]
}

@test "utils: command_exists should not find 'nonexistentcommand123'" {
    run command_exists nonexistentcommand123
    [ "$status" -eq 1 ]
}

# Note: Colors are disabled in utils.sh when not in an interactive terminal (like Bats)
@test "utils: logging functions should produce output without colors" {
    run log::info "Test message"
    [ "${lines[0]}" = "[INFO] Test message" ]
}
