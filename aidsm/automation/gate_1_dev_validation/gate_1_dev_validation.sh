#!/bin/bash
# gate_1_dev_validation.sh - Gate 1: Development Validation
# AiCan Dev Scientific Method Framework
# Validates: pytest suite, outcome locks

set -euo pipefail

# Configuration
WINNER_SLOT=$1
AIDSM_ROOT=${2:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}
RESULTS_DIR="$AIDSM_ROOT/results"
OUTCOME_LOCKS_FILE="$RESULTS_DIR/outcome_locks.jsonl"
TIMESTAMP="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Logging
log() { echo -e "${BLUE}[GATE_1]${NC} $*"; }
success() { echo -e "${GREEN}[PASS]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*"; }
fail() { echo -e "${RED}[FAIL]${NC} $*"; }

# Gate results tracking
GATES_PASSED=0
GATES_FAILED=0
GATE_RESULTS=()

# Record gate result
record_gate() {
    local gate_name=$1
    local status=$2
    local details=${3:-""}

    GATE_RESULTS+=("{\"gate\":\"$gate_name\",\"status\":\"$status\",\"details\":\"$details\",\"timestamp\":\"$TIMESTAMP\"}")

    if [[ "$status" == "PASS" ]]; then
        ((GATES_PASSED++))
        success "$gate_name"
    else
        ((GATES_FAILED++))
        fail "$gate_name: $details"
    fi
}

# Gate 1: Pytest Full Suite
gate_pytest_suite() {
    log "Gate 1/2: Running pytest full suite..."

    # Check if pytest exists
    if ! command -v pytest &> /dev/null; then
        record_gate "pytest_suite" "SKIP" "pytest not installed"
        return 0  # Skip, not fail
    fi

    # Find test directory
    local test_dirs=("$AIDSM_ROOT/../tests" "$AIDSM_ROOT/../../tests" "$(pwd)/tests")
    local test_dir=""
    for dir in "${test_dirs[@]}"; do
        if [[ -d "$dir" ]]; then
            test_dir="$dir"
            break
        fi
    done

    if [[ -z "$test_dir" ]]; then
        record_gate "pytest_suite" "SKIP" "No tests directory found"
        return 0
    fi

    # Run pytest with coverage
    local pytest_output
    if pytest_output=$(pytest "$test_dir" -v --tb=short 2>&1); then
        local test_count=$(echo "$pytest_output" | grep -c "PASSED" || echo "0")
        record_gate "pytest_suite" "PASS" "$test_count tests passed"
    else
        local failed_count=$(echo "$pytest_output" | grep -c "FAILED" || echo "unknown")
        record_gate "pytest_suite" "FAIL" "$failed_count tests failed"
        return 1
    fi
}

# Gate 2: Outcome Locks Verification
gate_outcome_locks() {
    log "Gate 2/2: Verifying outcome locks..."

    if [[ ! -f "$OUTCOME_LOCKS_FILE" ]]; then
        # Create empty locks file if doesn't exist
        touch "$OUTCOME_LOCKS_FILE"
        record_gate "outcome_locks" "SKIP" "No locks file exists (first run)"
        return 0
    fi

    local lock_count=$(wc -l < "$OUTCOME_LOCKS_FILE" | xargs)

    if [[ $lock_count -eq 0 ]]; then
        record_gate "outcome_locks" "SKIP" "No locks defined yet"
        return 0
    fi

    log "Checking $lock_count outcome locks..."

    local violations=0
    while IFS= read -r lock_entry; do
        local lock_name=$(echo "$lock_entry" | jq -r '.name')
        local expected=$(echo "$lock_entry" | jq -r '.expected')
        local check_cmd=$(echo "$lock_entry" | jq -r '.check_command')

        # Execute check command
        local actual
        if actual=$(eval "$check_cmd" 2>/dev/null); then
            if [[ "$actual" != "$expected" ]]; then
                warn "Lock violated: $lock_name (expected: $expected, got: $actual)"
                ((violations++))
            fi
        else
            warn "Lock check failed: $lock_name (command failed)"
            ((violations++))
        fi
    done < "$OUTCOME_LOCKS_FILE"

    if [[ $violations -eq 0 ]]; then
        record_gate "outcome_locks" "PASS" "All $lock_count locks validated"
    else
        record_gate "outcome_locks" "FAIL" "$violations/$lock_count locks violated"
        return 1
    fi
}

# Save gate results
save_results() {
    local results_file="$RESULTS_DIR/gate_1_dev_validation_${WINNER_SLOT}_$(date +%s).json"

    printf '{\n' > "$results_file"
    printf '  "gate_id": "gate_1_dev_validation",\n' >> "$results_file"
    printf '  "winner_slot": "%s",\n' "$WINNER_SLOT" >> "$results_file"
    printf '  "timestamp": "%s",\n' "$TIMESTAMP" >> "$results_file"
    printf '  "gates_passed": %d,\n' "$GATES_PASSED" >> "$results_file"
    printf '  "gates_failed": %d,\n' "$GATES_FAILED" >> "$results_file"
    printf '  "results": [%s]\n' "$(IFS=,; echo "${GATE_RESULTS[*]}")" >> "$results_file"
    printf '}\n' >> "$results_file"

    log "Results saved to: $results_file"
}

# Main execution
main() {
    log "Starting Gate 1: Development Validation for winner: $WINNER_SLOT"

    gate_pytest_suite || true
    gate_outcome_locks || true

    save_results

    if [[ $GATES_FAILED -eq 0 ]]; then
        success "Gate 1 passed"
        exit 0
    else
        fail "Gate 1 failed"
        exit 1
    fi
}

# Execute
main "$@"
