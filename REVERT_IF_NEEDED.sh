#!/bin/bash
# Emergency Revert Script
# Use if batch approval causes issues

set -euo pipefail

echo "🚨 EMERGENCY REVERT - Jules Batch Approval"
echo "==========================================="
echo ""
echo "This script will help you revert merged PRs if needed."
echo ""
echo "Step 1: Identify problem commits"
echo "  git log --oneline --grep='Jules' -20"
echo ""
echo "Step 2: Revert individual commits"
echo "  git revert <commit-sha>"
echo ""
echo "Step 3: Or revert range"
echo "  git revert <first-sha>..<last-sha>"
echo ""
echo "Step 4: Push reverts"
echo "  git push origin main"
echo ""
echo "Examples:"
echo "  # Revert last 5 commits"
echo "  git revert HEAD~5..HEAD"
echo ""
echo "  # Revert specific commit"
echo "  git revert abc123"
echo ""
echo "All Jules PRs are squash-merged, so each merge = 1 commit."
echo "This makes selective reversion easy and safe."
echo ""
