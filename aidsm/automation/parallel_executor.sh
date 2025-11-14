#!/bin/bash
# parallel_executor.sh - Spawns parallel hypothesis test processes
# AiCan Dev Scientific Method Framework
# Executes 3-5 hypothesis slots in parallel, ranks by NNP, validates winner

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AIDSM_ROOT="$(dirname "$SCRIPT_DIR")"
SLOTS_DIR="$AIDSM_ROOT/slots"
RESULTS_DIR="$AIDSM_ROOT/results"
CONFIG_FILE="$SLOTS_DIR/slot_config.json"
TIMESTAMP="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
RUN_ID="run_$(date +%s)"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging
log() { echo -e "${BLUE}[PARALLEL_EXEC]${NC} $*"; }
success() { echo -e "${GREEN}[SUCCESS]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*"; }

# Validate prerequisites
validate_prerequisites() {
    log "Validating prerequisites..."

    if [[ ! -f "$CONFIG_FILE" ]]; then
        error "Config file not found: $CONFIG_FILE"
        exit 1
    fi

    if ! command -v python3 &> /dev/null; then
        error "python3 not found in PATH"
        exit 1
    fi

    if ! command -v jq &> /dev/null; then
        error "jq not found in PATH (required for JSON processing)"
        exit 1
    fi

    success "Prerequisites validated"
}

# Load slot configuration
load_config() {
    log "Loading slot configuration..."

    ENABLED_SLOTS=$(jq -r '.slots[] | select(.enabled == true) | .id' "$CONFIG_FILE")
    SLOT_COUNT=$(echo "$ENABLED_SLOTS" | wc -l | xargs)

    if [[ $SLOT_COUNT -lt 1 || $SLOT_COUNT -gt 5 ]]; then
        error "Invalid slot count: $SLOT_COUNT (must be 1-5)"
        exit 1
    fi

    success "Loaded $SLOT_COUNT enabled slots"
}

# Execute single hypothesis slot
execute_slot() {
    local slot_id=$1
    local slot_script=$2
    local hypothesis=$3
    local output_file="$RESULTS_DIR/${RUN_ID}_slot_${slot_id}.json"

    log "Starting slot $slot_id: $hypothesis"

    # Run test harness with hypothesis script
    if python3 "$SCRIPT_DIR/test_harness.py" \
        --slot-id "$slot_id" \
        --hypothesis "$hypothesis" \
        --script "$slot_script" \
        --output "$output_file" \
        --samples 30; then
        success "Slot $slot_id completed successfully"
        echo "$output_file"
    else
        error "Slot $slot_id failed"
        echo ""
    fi
}

# Execute all slots in parallel
execute_parallel_slots() {
    log "Executing $SLOT_COUNT slots in parallel..."

    local pids=()
    local output_files=()

    # Start all slots
    while IFS= read -r slot_id; do
        local slot_data=$(jq -r ".slots[] | select(.id == \"$slot_id\")" "$CONFIG_FILE")
        local slot_script=$(echo "$slot_data" | jq -r '.script')
        local hypothesis=$(echo "$slot_data" | jq -r '.hypothesis')

        # Execute in background
        (execute_slot "$slot_id" "$SLOTS_DIR/$slot_script" "$hypothesis") &
        pids+=($!)

        sleep 0.5  # Stagger starts slightly
    done <<< "$ENABLED_SLOTS"

    # Wait for all slots to complete
    log "Waiting for all slots to complete..."
    local failed=0
    for pid in "${pids[@]}"; do
        if ! wait "$pid"; then
            ((failed++))
        fi
    done

    if [[ $failed -gt 0 ]]; then
        warn "$failed slots failed"
    fi

    success "All slots completed ($((SLOT_COUNT - failed))/$SLOT_COUNT successful)"
}

# Collect and rank results
rank_results() {
    log "Collecting and ranking results..."

    local results_file="$RESULTS_DIR/${RUN_ID}_rankings.json"
    local rankings=()

    # Collect all slot results
    for result_file in "$RESULTS_DIR/${RUN_ID}_slot_"*.json; do
        if [[ -f "$result_file" ]]; then
            local slot_id=$(jq -r '.slot_id' "$result_file")
            local nnp=$(jq -r '.nnp_score' "$result_file")
            local hypothesis=$(jq -r '.hypothesis' "$result_file")
            local decision=$(jq -r '.decision' "$result_file")

            rankings+=("{\"slot_id\":\"$slot_id\",\"nnp\":$nnp,\"hypothesis\":\"$hypothesis\",\"decision\":\"$decision\"}")
        fi
    done

    # Sort by NNP descending
    printf '%s\n' "${rankings[@]}" | jq -s 'sort_by(-.nnp)' > "$results_file"

    local winner_slot=$(jq -r '.[0].slot_id' "$results_file")
    local winner_nnp=$(jq -r '.[0].nnp' "$results_file")
    local winner_hypothesis=$(jq -r '.[0].hypothesis' "$results_file")

    success "Rankings saved to: $results_file"
    log "Winner: Slot $winner_slot (NNP: $winner_nnp)"
    log "Hypothesis: $winner_hypothesis"

    echo "$results_file"
}

# Auto-revert on failure
auto_revert() {
    local winner_slot=$1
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
        git stash push -m "AiDSM auto-revert: slot $winner_slot failed regression gates"
        success "Changes stashed - use 'git stash pop' to restore"
    fi

    # Create revert tag
    local revert_tag="aidsm-revert-$(date +%Y%m%d-%H%M%S)"
    git tag "$revert_tag"
    log "Created revert tag: $revert_tag"
}

# Execute regression gates on winner
validate_winner() {
    local rankings_file=$1
    local winner_slot=$(jq -r '.[0].slot_id' "$rankings_file")
    local winner_nnp=$(jq -r '.[0].nnp' "$rankings_file")

    log "Validating winner (Slot $winner_slot, NNP: $winner_nnp)..."

    # Check if winner meets threshold
    local threshold=$(jq -r '.regression_gates.nnp_threshold // 0.40' "$CONFIG_FILE")
    if (( $(echo "$winner_nnp < $threshold" | bc -l) )); then
        warn "Winner NNP ($winner_nnp) below threshold ($threshold)"
        warn "Decision: OMIT - No deployment recommended"

        jq --arg decision "OMIT" \
           --arg reason "NNP below threshold ($winner_nnp < $threshold)" \
           '. + {validation_status: "rejected", decision: $decision, reason: $reason}' \
           "$rankings_file" > "${rankings_file}.tmp" && mv "${rankings_file}.tmp" "$rankings_file"

        return 1
    fi

    # Execute Gate 1: Development Validation
    log "Executing Gate 1: Development Validation..."
    if ! "$SCRIPT_DIR/gate_1_dev_validation/gate_1_dev_validation.sh" "$winner_slot" "$AIDSM_ROOT"; then
        error "Gate 1 (Dev Validation) failed"
        jq --arg status "rejected" \
           --arg reason "Gate 1 (Dev Validation) failed" \
           '. + {validation_status: $status, reason: $reason}' \
           "$rankings_file" > "${rankings_file}.tmp" && mv "${rankings_file}.tmp" "$rankings_file"
        auto_revert "$winner_slot"
        return 1
    fi
    success "Gate 1 (Dev Validation) passed"

    # Execute Gate 2: Production Readiness
    log "Executing Gate 2: Production Readiness..."
    if ! "$SCRIPT_DIR/gate_2_production_readiness/gate_2_production_readiness.sh" "$winner_slot" "$AIDSM_ROOT"; then
        error "Gate 2 (Production Readiness) failed"
        jq --arg status "rejected" \
           --arg reason "Gate 2 (Production Readiness) failed" \
           '. + {validation_status: $status, reason: $reason}' \
           "$rankings_file" > "${rankings_file}.tmp" && mv "${rankings_file}.tmp" "$rankings_file"
        auto_revert "$winner_slot"
        return 1
    fi
    success "Gate 2 (Production Readiness) passed"

    # All gates passed
    success "All gates passed"
    jq --arg status "approved" \
       '. + {validation_status: $status, regression_gates: "passed"}' \
       "$rankings_file" > "${rankings_file}.tmp" && mv "${rankings_file}.tmp" "$rankings_file"

    return 0
}

# Generate final report
generate_report() {
    local rankings_file=$1
    local report_file="$RESULTS_DIR/${RUN_ID}_final_report.json"

    log "Generating final report..."

    # Build comprehensive report
    jq --arg timestamp "$TIMESTAMP" \
       --arg run_id "$RUN_ID" \
       --argjson slot_count "$SLOT_COUNT" \
       '{
         run_id: $run_id,
         timestamp: $timestamp,
         framework: "AiDSM_v1.0",
         total_slots: $slot_count,
         rankings: .,
         winner: .[0],
         deployment_decision: .validation_status,
         methodology: {
           hypothesis_count: $slot_count,
           samples_per_hypothesis: 30,
           statistical_threshold: "p < 0.05",
           nnp_threshold: 0.40
         }
       }' "$rankings_file" > "$report_file"

    success "Final report saved to: $report_file"

    # Print summary
    echo ""
    echo "======================================"
    echo "  AiDSM Parallel Execution Complete"
    echo "======================================"
    cat "$report_file" | jq -C '.'
    echo "======================================"
    echo ""

    echo "$report_file"
}

# Cleanup old results
cleanup_old_results() {
    log "Cleaning up old results (keeping last 10 runs)..."

    cd "$RESULTS_DIR"
    ls -t run_*_final_report.json 2>/dev/null | tail -n +11 | while read -r old_report; do
        local old_run_id=$(echo "$old_report" | sed 's/_final_report.json//')
        rm -f "${old_run_id}"*.json
        log "Removed old run: $old_run_id"
    done
}

# Main execution
main() {
    log "Starting AiDSM Parallel Hypothesis Executor"
    log "Timestamp: $TIMESTAMP"
    log "Run ID: $RUN_ID"

    validate_prerequisites
    load_config
    execute_parallel_slots

    local rankings_file
    rankings_file=$(rank_results)

    if validate_winner "$rankings_file"; then
        success "Deployment approved - Winner passed all gates"
        generate_report "$rankings_file"
        cleanup_old_results
        exit 0
    else
        warn "Deployment rejected - Winner failed validation"
        generate_report "$rankings_file"
        cleanup_old_results
        exit 1
    fi
}

# Execute
main "$@"
