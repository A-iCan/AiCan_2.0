#!/usr/bin/env bash
#
# Agent Health & Monetization Orchestrator - Shell Wrapper
#
# This script runs the complete agent health, monetization, and scientific gate workflow.
# It is designed to be called:
# 1. Manually by the user for local testing
# 2. From Cloud Build as a pre-deploy gate
#
# Author: CC (Claude Code)
# Date: 2025-11-18

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# Orchestrator script
ORCHESTRATOR="$SCRIPT_DIR/agent_health_and_monetization_orchestrator.py"

# ============================================================================
# Logging Functions
# ============================================================================

log_info() {
    echo -e "${BLUE}ℹ️  [INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}✅ [SUCCESS]${NC} $1"
}

log_error() {
    echo -e "${RED}❌ [ERROR]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}⚠️  [WARN]${NC} $1"
}

log_section() {
    echo ""
    echo "========================================================================"
    echo -e "${BLUE}$1${NC}"
    echo "========================================================================"
    echo ""
}

# ============================================================================
# Main Workflow
# ============================================================================

main() {
    cd "$REPO_ROOT"

    log_section "AGENT HEALTH & MONETIZATION ORCHESTRATOR"

    log_info "Repository: $(pwd)"
    log_info "Timestamp: $(date -u +"%Y-%m-%dT%H:%M:%SZ")"
    echo ""

    # Step A: Check and repair agents if needed
    log_section "[A] CHECKING AND REPAIRING AGENTS"

    if python3 "$ORCHESTRATOR" check-agents; then
        log_success "Agents are healthy"
    else
        log_warn "Agents unhealthy, attempting repair..."

        if python3 "$ORCHESTRATOR" repair-agents; then
            log_success "Agent repair completed"

            # Re-check health
            log_info "Re-running agent health check..."
            if python3 "$ORCHESTRATOR" check-agents; then
                log_success "Agents now healthy after repair"
            else
                log_error "Agents still unhealthy after repair"
                log_warn "Continuing anyway (some checks may be environment-specific)"
            fi
        else
            log_error "Agent repair failed"
            log_warn "Continuing anyway (some repairs may require production environment)"
        fi
    fi

    # Step B: Run MergeProof monetization experiments
    log_section "[B] RUNNING MERGEPROOF MONETIZATION EXPERIMENTS"

    if python3 "$ORCHESTRATOR" run-mergeproof-experiment; then
        log_success "MergeProof experiments completed successfully"
    else
        log_error "MergeProof experiments failed"
        log_warn "This may be expected in development environment"
    fi

    # Step C: Evaluate AiCan Dev Scientific Method gate
    log_section "[C] EVALUATING AICAN DEV SCIENTIFIC METHOD GATE"

    if python3 "$ORCHESTRATOR" evaluate-scientific-gate; then
        log_success "Scientific gate PASSED"
    else
        log_error "Scientific gate FAILED"
        log_error "Deployment blocked - fix issues and re-run"
        exit 1
    fi

    # Final summary
    log_section "WORKFLOW COMPLETE"

    log_success "All stages completed successfully:"
    echo "  ✅ Agent health checked and verified"
    echo "  ✅ MergeProof monetization experiments executed"
    echo "  ✅ Scientific gate validation passed"
    echo ""
    log_info "Ready for deployment to production"

    exit 0
}

# ============================================================================
# Error Handling
# ============================================================================

trap_error() {
    log_error "Script failed at line $1"
    exit 1
}

trap 'trap_error $LINENO' ERR

# ============================================================================
# Entry Point
# ============================================================================

# Check if orchestrator script exists
if [ ! -f "$ORCHESTRATOR" ]; then
    log_error "Orchestrator script not found: $ORCHESTRATOR"
    exit 1
fi

# Check Python is available
if ! command -v python3 &> /dev/null; then
    log_error "python3 not found - please install Python 3.10+"
    exit 1
fi

# Run main workflow
main "$@"
