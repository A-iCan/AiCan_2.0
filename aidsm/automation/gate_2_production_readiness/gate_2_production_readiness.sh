#!/bin/bash
# gate_2_production_readiness.sh - Gate 2: Production Readiness
# AiCan Dev Scientific Method Framework
# Validates: Golden Signals, System Health

set -euo pipefail

# Configuration
WINNER_SLOT=$1
AIDSM_ROOT=${2:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}
RESULTS_DIR="$AIDSM_ROOT/results"
TIMESTAMP="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Logging
log() { echo -e "${BLUE}[GATE_2]${NC} $*"; }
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

# Gate 1: Golden Signals Check
gate_golden_signals() {
    log "Gate 1/2: Checking Golden Signals..."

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

# Gate 2: System Health Check
gate_system_health() {
    log "Gate 2/2: System health check..."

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

# Save gate results
save_results() {
    local results_file="$RESULTS_DIR/gate_2_production_readiness_${WINNER_SLOT}_$(date +%s).json"

    printf '{\n' > "$results_file"
    printf '  "gate_id": "gate_2_production_readiness",\n' >> "$results_file"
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
    log "Starting Gate 2: Production Readiness for winner: $WINNER_SLOT"

    gate_golden_signals || true
    gate_system_health || true

    save_results

    if [[ $GATES_FAILED -eq 0 ]]; then
        success "Gate 2 passed"
        exit 0
    else
        fail "Gate 2 failed"
        exit 1
    fi
}

# Execute
main "$@"
