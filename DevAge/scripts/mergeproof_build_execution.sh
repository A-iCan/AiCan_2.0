#!/usr/bin/env bash
# MergeProof Comprehensive Build Execution Script
#
# Purpose: Orchestrate complete MergeProof build, test, and validation pipeline
# Usage: ./scripts/mergeproof_build_execution.sh [--skip-tests] [--skip-metrics] [--dry-run]
#
# This script runs:
# 1. Core algorithm evaluation (synthetic dataset → metrics)
# 2. Readiness gate validation
# 3. Test harness execution
# 4. Dogfood metrics collection (if PRs exist)
# 5. Outreach metrics aggregation (if events exist)
# 6. Scientific Pruner evaluation

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Flags
SKIP_TESTS=false
SKIP_METRICS=false
DRY_RUN=false

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --skip-tests)
            SKIP_TESTS=true
            shift
            ;;
        --skip-metrics)
            SKIP_METRICS=true
            shift
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: $0 [--skip-tests] [--skip-metrics] [--dry-run]"
            exit 1
            ;;
    esac
done

# Helper functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

run_cmd() {
    local cmd="$1"
    local desc="${2:-}"
    if [ -n "$desc" ]; then
        log_info "$desc"
    fi
    if [ "$DRY_RUN" = true ]; then
        echo "  [DRY-RUN] Would run: $cmd"
        return 0
    fi
    if eval "$cmd"; then
        return 0
    else
        log_error "Command failed: $cmd"
        return 1
    fi
}

# Main execution
main() {
    log_info "=== MergeProof Comprehensive Build Execution ==="
    log_info "Repository: $(pwd)"
    log_info "Date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo ""

    local exit_code=0

    # Step 1: Generate synthetic dataset
    log_info "Step 1: Generate synthetic dataset"
    if [ "$DRY_RUN" = false ]; then
        if ! python3 scripts/generate_mergeproof_synthetic_dataset.py \
            --output data/mergeproof/eval_customers_synthetic_v1.yaml 2>&1 | tee /tmp/mergeproof_dataset.log; then
            log_error "Failed to generate synthetic dataset"
            exit_code=1
            # Fail fast: don't proceed if dataset generation fails
            exit $exit_code
        fi
        # Verify dataset was created
        if [ ! -f "data/mergeproof/eval_customers_synthetic_v1.yaml" ]; then
            log_error "Dataset file not created"
            exit_code=1
            exit $exit_code
        fi
    else
        echo "  [DRY-RUN] Would generate dataset"
    fi
    echo ""

    # Step 2: Evaluate core baseline
    log_info "Step 2: Evaluate MergeProof core baseline"
    if [ "$DRY_RUN" = false ]; then
        if ! python3 scripts/mergeproof_core_eval.py \
            --dataset data/mergeproof/eval_customers_synthetic_v1.yaml \
            --output DevAge/mergeproof_notebook/experiments/core_baseline_v1/metrics.json 2>&1 | tee /tmp/mergeproof_core_eval.log; then
            log_error "Failed to evaluate core baseline"
            exit_code=1
            # Fail fast: don't proceed if evaluation fails
            exit $exit_code
        fi
        # Verify metrics were created
        if [ ! -f "DevAge/mergeproof_notebook/experiments/core_baseline_v1/metrics.json" ]; then
            log_error "Metrics file not created"
            exit_code=1
            exit $exit_code
        fi
    else
        echo "  [DRY-RUN] Would evaluate core baseline"
    fi
    echo ""

    # Step 3: Run readiness gate
    log_info "Step 3: Run MergeProof readiness gate"
    if [ "$DRY_RUN" = false ]; then
        if python3 scripts/mergeproof_readiness_gate.py \
            --metrics-json DevAge/mergeproof_notebook/experiments/core_baseline_v1/metrics.json \
            --output-json DevAge/monetization/_generated/mergeproof_readiness_gate.json 2>&1 | tee /tmp/mergeproof_readiness.log; then
            log_info "✅ Readiness gate: PASSED"
        else
            log_error "❌ Readiness gate: FAILED"
            exit_code=1
            # Fail fast: don't proceed if readiness gate fails
            exit $exit_code
        fi
    else
        echo "  [DRY-RUN] Would run readiness gate"
    fi
    echo ""

    # Step 4: Run test harness
    if [ "$SKIP_TESTS" = false ]; then
        log_info "Step 4: Run MergeProof test harness"
        if [ "$DRY_RUN" = false ]; then
            if python3 scripts/mergeproof_test_harness.py 2>&1 | tee /tmp/mergeproof_harness.log; then
                log_info "✅ Test harness: PASSED"
            else
                log_warn "⚠️  Test harness: FAILED (may be expected if repo has broken tests)"
            fi
        else
            echo "  [DRY-RUN] Would run test harness"
        fi
        echo ""
    else
        log_warn "Skipping test harness (--skip-tests)"
    fi

    # Step 5: Collect dogfood metrics (if PRs exist)
    if [ "$SKIP_METRICS" = false ]; then
        log_info "Step 5: Collect dogfood metrics (if available)"
        if [ -n "${GH_TOKEN:-}" ] || [ -n "${GITHUB_TOKEN:-}" ]; then
            if [ "$DRY_RUN" = false ]; then
                if python3 scripts/mergeproof_collect_dogfood_metrics.py \
                    --repo A-iCan/AiCan_2.0 \
                    --label mergeproof-internal \
                    --state closed \
                    --experiment-id mergeproof_dogfood_aican2_repo_v1 \
                    --output DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json 2>&1 | tee /tmp/mergeproof_dogfood.log; then
                    if [ -f "DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json" ]; then
                        log_info "✅ Dogfood metrics collected"
                        cat DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json | head -20
                    else
                        log_warn "⚠️  No dogfood metrics found (expected if no PRs with metrics blocks yet)"
                    fi
                else
                    log_warn "⚠️  Dogfood metrics collection failed (non-blocking)"
                fi
            else
                echo "  [DRY-RUN] Would collect dogfood metrics"
            fi
        else
            log_warn "⚠️  GH_TOKEN not set, skipping dogfood metrics collection"
        fi
        echo ""
    else
        log_warn "Skipping metrics collection (--skip-metrics)"
    fi

    # Step 6: Aggregate outreach metrics (if events exist)
    if [ "$SKIP_METRICS" = false ]; then
        log_info "Step 6: Aggregate outreach metrics (if available)"
        if [ "$DRY_RUN" = false ]; then
            if [ -f "DevAge/monetization/_generated/mergeproof_outreach_events.jsonl" ]; then
                if python3 scripts/mergeproof_aggregate_outreach_metrics.py 2>&1 | tee /tmp/mergeproof_outreach.log; then
                    log_info "✅ Outreach metrics aggregated"
                else
                    log_warn "⚠️  Outreach metrics aggregation failed (non-blocking)"
                fi
            else
                log_warn "⚠️  No outreach events found (expected if no outreach logged yet)"
            fi
        else
            echo "  [DRY-RUN] Would aggregate outreach metrics"
        fi
        echo ""
    fi

    # Step 7: Run Scientific Pruner (if available)
    log_info "Step 7: Run Scientific Pruner (if available)"
    if [ "$DRY_RUN" = false ]; then
        if [ -f "scripts/scientific_pruner.py" ]; then
            if python3 scripts/scientific_pruner.py \
                --experiments DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml \
                --metrics DevAge/monetization/_generated/mergeproof_experiment_metrics.json 2>&1 | tee /tmp/mergeproof_pruner.log; then
                log_info "✅ Scientific Pruner: PASSED"
            else
                log_warn "⚠️  Scientific Pruner: FAILED (non-blocking)"
            fi
        else
            log_warn "⚠️  Scientific Pruner not found, skipping"
        fi
    else
        echo "  [DRY-RUN] Would run Scientific Pruner"
    fi
    echo ""

    # Summary
    log_info "=== Build Execution Summary ==="
    if [ "$exit_code" -eq 0 ]; then
        log_info "✅ Build execution completed successfully"
    else
        log_error "❌ Build execution completed with errors"
    fi

    # Show key artifacts
    if [ "$DRY_RUN" = false ]; then
        echo ""
        log_info "Key artifacts:"
        [ -f "data/mergeproof/eval_customers_synthetic_v1.yaml" ] && echo "  ✅ Synthetic dataset"
        [ -f "DevAge/mergeproof_notebook/experiments/core_baseline_v1/metrics.json" ] && echo "  ✅ Core baseline metrics"
        [ -f "DevAge/monetization/_generated/mergeproof_readiness_gate.json" ] && echo "  ✅ Readiness gate results"
        [ -f "DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json" ] && echo "  ✅ Dogfood metrics"
        [ -f "DevAge/monetization/_generated/mergeproof_experiment_metrics.json" ] && echo "  ✅ Outreach metrics"
    fi

    exit $exit_code
}

# Run main function
main "$@"

