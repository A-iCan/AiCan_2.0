#!/bin/bash
# regression_gates.sh - Zero-regression validation for hypothesis winner
# AiCan Dev Scientific Method Framework
# Validates: pytest suite, outcome locks, Golden Signals

set -euo pipefail

# Configuration
WINNER_SLOT=$1
AIDSM_ROOT=${2:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}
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
log() { echo -e "${BLUE}[REGRESSION_GATE]${NC} $*"; }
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
    log "Gate 1/4: Running pytest full suite..."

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
    log "Gate 2/4: Verifying outcome locks..."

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

# Gate 3: Golden Signals Check
gate_golden_signals() {
    log "Gate 3/4: Checking Golden Signals..."

    # Golden Signal 1: P95 Latency (must be <= 5 seconds)
    local latency_threshold=5.0

    # Check if we have latency metrics
    local latency_file="$RESULTS_DIR/golden_signals_latency.json"
    if [[ -f "$latency_file" ]]; then
        local p95_latency=$(jq -r '.p95_latency_seconds' "$latency_file")

        if (( $(echo "$p95_latency > $latency_threshold" | bc -l) )); then
            record_gate "golden_signal_latency" "FAIL" "P95 latency $p95_latency > $latency_threshold"
            return 1
        else
            record_gate "golden_signal_latency" "PASS" "P95 latency $p95_latency <= $latency_threshold"
        fi
    else
        record_gate "golden_signal_latency" "SKIP" "No latency metrics collected"
    fi

    # Golden Signal 2: Error Rate (must be < 1%)
    local error_threshold=0.01
    local error_file="$RESULTS_DIR/golden_signals_errors.json"

    if [[ -f "$error_file" ]]; then
        local error_rate=$(jq -r '.error_rate' "$error_file")

        if (( $(echo "$error_rate > $error_threshold" | bc -l) )); then
            record_gate "golden_signal_errors" "FAIL" "Error rate $error_rate > $error_threshold"
            return 1
        else
            record_gate "golden_signal_errors" "PASS" "Error rate $error_rate <= $error_threshold"
        fi
    else
        record_gate "golden_signal_errors" "SKIP" "No error metrics collected"
    fi
}

# Gate 4: System Health Check
gate_system_health() {
    log "Gate 4/4: System health check..."

    local health_checks=0
    local health_failures=0

    # Check 1: Disk space (must have >1GB free)
    local free_space_mb=$(df -m . | tail -1 | awk '{print $4}')
    if [[ $free_space_mb -gt 1024 ]]; then
        ((health_checks++))
    else
        ((health_failures++))
        warn "Low disk space: ${free_space_mb}MB"
    fi

    # Check 2: Memory available
    if command -v free &> /dev/null; then
        local free_mem_mb=$(free -m | awk '/^Mem:/{print $7}')
        if [[ $free_mem_mb -gt 100 ]]; then
            ((health_checks++))
        else
            ((health_failures++))
            warn "Low memory: ${free_mem_mb}MB"
        fi
    else
        # macOS doesn't have free command
        ((health_checks++))
    fi

    # Check 3: Python available
    if python3 --version &> /dev/null; then
        ((health_checks++))
    else
        ((health_failures++))
        warn "Python3 not available"
    fi

    if [[ $health_failures -eq 0 ]]; then
        record_gate "system_health" "PASS" "$health_checks checks passed"
    else
        record_gate "system_health" "FAIL" "$health_failures/$health_checks checks failed"
        return 1
    fi
}

# Auto-revert on failure
auto_revert() {
    log "Regression detected - executing auto-revert..."

    # Check if git is available
    if ! command -v git &> /dev/null; then
        warn "Git not available - manual revert required"
        return 1
    fi

    # Check if we're in a git repo
    if ! git rev-parse --git-dir &> /dev/null; then
        warn "Not in git repository - manual revert required"
        return 1
    fi

    # Get current branch
    local current_branch=$(git rev-parse --abbrev-ref HEAD)

    # Stash any changes
    if git diff --quiet && git diff --cached --quiet; then
        log "No changes to revert"
    else
        log "Stashing changes..."
        git stash push -m "AiDSM auto-revert: slot $WINNER_SLOT failed regression gates"
        success "Changes stashed - use 'git stash pop' to restore"
    fi

    # Create revert tag
    local revert_tag="aidsm-revert-$(date +%Y%m%d-%H%M%S)"
    git tag "$revert_tag"
    log "Created revert tag: $revert_tag"
}

# Save gate results
save_results() {
    local results_file="$RESULTS_DIR/regression_gates_${WINNER_SLOT}_$(date +%s).json"

    printf '{\n' > "$results_file"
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
    log "Starting regression gate validation for winner: $WINNER_SLOT"
    log "Timestamp: $TIMESTAMP"

    # Execute all gates
    gate_pytest_suite || true
    gate_outcome_locks || true
    gate_golden_signals || true
    gate_system_health || true

    # Save results
    save_results

    # Summary
    echo ""
    echo "======================================"
    echo "  Regression Gates Summary"
    echo "======================================"
    echo "Winner Slot: $WINNER_SLOT"
    echo "Gates Passed: $GATES_PASSED"
    echo "Gates Failed: $GATES_FAILED"
    echo "======================================"

    # Decision
    if [[ $GATES_FAILED -eq 0 ]]; then
        success "All gates passed - deployment approved"
        echo ""
        exit 0
    else
        fail "Regression detected - deployment blocked"
        auto_revert
        echo ""
        exit 1
    fi
}

# Execute
main "$@"
