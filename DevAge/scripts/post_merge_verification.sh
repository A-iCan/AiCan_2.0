#!/bin/bash
"""
Post-Merge Verification Script

Runs MergeProof evaluation on main branch after merge to confirm zero regression.
Logs results to Agent Journal for scientific rigor.

Usage:
    ./scripts/post_merge_verification.sh [PR_NUMBER] [MERGE_SHA]

This script should be called automatically by CI after merge, or manually by CU sessions.
"""
set -euo pipefail

PR_NUMBER="${1:-unknown}"
MERGE_SHA="${2:-$(git rev-parse HEAD)}"

echo "🔬 Post-Merge Verification"
echo "   PR: #${PR_NUMBER}"
echo "   SHA: ${MERGE_SHA:0:8}"
echo ""

# Ensure we're on main branch
CURRENT_BRANCH=$(git branch --show-current)
if [ "$CURRENT_BRANCH" != "main" ]; then
    echo "⚠️  Warning: Not on main branch (current: $CURRENT_BRANCH)"
    echo "   Switching to main..."
    git checkout main
    git pull origin main
fi

# Create output directory
OUTPUT_DIR="DevAge/monetization/metrics/post_merge"
mkdir -p "$OUTPUT_DIR"

# Generate timestamp
TIMESTAMP=$(date -u +"%Y%m%d_%H%M%S")
OUTPUT_JSON="${OUTPUT_DIR}/MERGEPROOF_EVAL_postmerge_${PR_NUMBER}_${TIMESTAMP}.json"
OUTPUT_MD="${OUTPUT_DIR}/MERGEPROOF_EVAL_postmerge_${PR_NUMBER}_${TIMESTAMP}.md"

echo "📊 Running MergeProof evaluation..."
python3 scripts/mergeproof_eval.py \
    --dataset data/mergeproof_eval_v1.yaml \
    --output-json "$OUTPUT_JSON" \
    --output-md "$OUTPUT_MD"

echo ""
echo "🔬 Verifying claims..."
if python3 scripts/verify_claim.py --product MERGEPROOF --metrics "$OUTPUT_JSON"; then
    echo ""
    echo "✅ Post-merge verification PASSED"
    echo "   All claims met thresholds"
    echo "   Results: $OUTPUT_JSON"
    exit 0
else
    echo ""
    echo "❌ Post-merge verification FAILED"
    echo "   Claims violated - possible regression detected"
    echo "   Results: $OUTPUT_JSON"
    exit 1
fi

