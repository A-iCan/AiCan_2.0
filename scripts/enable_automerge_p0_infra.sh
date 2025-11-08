#!/bin/bash
# Enable auto-merge for P0 infrastructure PRs (#587, #588, #589, #590)
# Sequence: #589 (relay) → #587 (router) → #590 (BSX routes) → #588 (playbook)
#
# Usage: bash scripts/enable_automerge_p0_infra.sh
#
# Prerequisites:
# - GitHub CLI authenticated: gh auth login
# - Or set GH_TOKEN environment variable

set -euo pipefail

REPO="A-iCan/AiCan_2.0"
PRS=(589 587 590 588)
PR_DESCRIPTIONS=(
    "CG Relay Shim (enables CG automation)"
    "Task Router (cost-optimized routing)"
    "BSX Routes (extends task router)"
    "Playbook (documentation)"
)

echo "🚀 Enabling auto-merge for P0 infrastructure PRs"
echo "Repository: $REPO"
echo ""

# Check authentication
if ! gh auth status &>/dev/null; then
    echo "❌ GitHub CLI not authenticated"
    echo "Run: gh auth login"
    echo "Or set: export GH_TOKEN=your_token"
    exit 1
fi

# Enable auto-merge for each PR
for i in "${!PRS[@]}"; do
    pr="${PRS[$i]}"
    desc="${PR_DESCRIPTIONS[$i]}"
    
    echo "=== PR #$pr: $desc ==="
    
    # Check PR exists and is open
    STATE=$(gh pr view $pr --repo $REPO --json state -q .state 2>/dev/null || echo "NOT_FOUND")
    
    if [ "$STATE" != "OPEN" ]; then
        echo "⚠️  PR #$pr is not OPEN (state: $STATE), skipping..."
        echo ""
        continue
    fi
    
    # Get PR title
    TITLE=$(gh pr view $pr --repo $REPO --json title -q .title 2>/dev/null || echo "Unknown")
    echo "Title: $TITLE"
    
    # Enable auto-merge with squash
    echo "Enabling auto-merge (squash)..."
    if gh pr merge $pr --repo $REPO --auto --squash --delete-branch 2>&1; then
        echo "✅ Auto-merge enabled"
        
        # Add labels
        echo "Adding labels..."
        gh pr edit $pr --repo $REPO --add-label "auto-merge-enabled" "infrastructure-p0" 2>&1 || true
        
        # Post status comment
        echo "Posting status comment..."
        gh pr comment $pr --repo $REPO --body "## ✅ Auto-Merge Enabled

**Status:** Will auto-merge after all checks pass
**Merge Method:** Squash and merge
**Branch Cleanup:** Auto-delete after merge

**Authority:** User directive (H0M protocol)
**SOP Compliance:** v25.0 - P0 infrastructure fix
**Priority:** P0 (Critical infrastructure)

This PR will automatically merge once all required checks pass.

**Correlation ID:** cu1-automerge-p0-infra-$(date +%s)" 2>&1 || true
        
        echo "✅ PR #$pr configured for auto-merge"
    else
        echo "⚠️  Failed to enable auto-merge (may require checks to pass first)"
        echo "   Run manually: gh pr merge $pr --repo $REPO --auto --squash"
    fi
    
    echo ""
done

echo "✅ Auto-merge configuration complete!"
echo ""
echo "📊 Summary:"
for pr in "${PRS[@]}"; do
    AUTO_MERGE=$(gh pr view $pr --repo $REPO --json autoMergeRequest -q '.autoMergeRequest.enabledAt // "not enabled"' 2>/dev/null || echo "unknown")
    echo "  PR #$pr: $AUTO_MERGE"
done

