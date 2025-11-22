#!/usr/bin/env bash
# MergeProof DevLab Cycle Runner
#
# Purpose: Run MergeProof DevLab automation cycle (wrapper script)
#
# Usage:
#   ./scripts/run_mergeproof_devlab_cycle.sh [--dry-run]
#
# This script:
#   1. Loads agent autonomy matrix
#   2. Loads MergeProof job queue
#   3. Assigns pending jobs to allowed DevLab agents
#   4. Creates experiment logs for Scientific Pruner
#
# Can be called from:
#   - GitHub Actions (scheduled workflow)
#   - Local cron job
#   - Manual CLI

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$ROOT_DIR"

# Parse arguments
DRY_RUN=false
if [[ "${1:-}" == "--dry-run" ]]; then
    DRY_RUN=true
fi

echo "=== MergeProof DevLab Cycle ==="
echo "Root: $ROOT_DIR"
echo "Mode: $([ "$DRY_RUN" = true ] && echo "DRY RUN" || echo "LIVE")"
echo ""

# Run cycle
if python3 -m aican.orchestrator.mergeproof_devlab \
    --dry-run="$([ "$DRY_RUN" = true ] && echo "true" || echo "false")"; then
    echo ""
    echo "✅ Cycle complete"
    exit 0
else
    echo ""
    echo "❌ Cycle failed"
    exit 1
fi

