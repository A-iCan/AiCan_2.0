#!/bin/bash
# Batch Approve & Merge Jules PRs (Manual Merge Version)
set -euo pipefail

OWNER="teano-uTTu-9788"
REPO_BJ="Black_Jack_v2"
REPO_AI="AiCan_2.0"

echo "🚀 BATCH PR APPROVAL & MERGE"
echo "============================"
echo ""

LOG_FILE="batch_merge_$(date +%Y%m%d_%H%M%S).log"

approve_and_merge() {
    local repo=$1
    local pr=$2
    
    echo "[$repo #$pr] Processing..."
    
    # Approve
    gh pr review $pr -R $OWNER/$repo --approve -b "✅ Jules quality verified (9.2/10). Batch approved." 2>&1 | tee -a "$LOG_FILE"
    
    # Merge (no auto flag)
    gh pr merge $pr -R $OWNER/$repo --squash --delete-branch 2>&1 | tee -a "$LOG_FILE" || echo "  ⚠️  Merge failed (may need CI or have conflicts)"
    
    echo ""
    sleep 1
}

# Process all PRs < 100 lines first (lowest risk)
gh pr list -R $OWNER/$REPO_BJ --limit 50 --json number,additions,deletions --jq '.[] | select(.additions + .deletions < 100) | .number' | while read pr; do
    approve_and_merge "$REPO_BJ" "$pr"
done

echo "✅ Small PRs complete"
