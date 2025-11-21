#!/usr/bin/env bash
# pre_branch_check.sh
#
# Pre-branch creation guard to prevent branch fragmentation.
# Run this before creating a new branch to ensure you have latest critical files.
#
# Usage:
#   ./scripts/pre_branch_check.sh [new-branch-name]
#
# Exit codes:
#   0: Safe to create branch
#   1: Critical files missing - merge required first
#   2: Configuration error

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

echo "🛡️ Pre-Branch Creation Guard"
echo "=============================="
echo

# Check if we're on main or have latest main merged
CURRENT_BRANCH=$(git branch --show-current)
echo "Current branch: $CURRENT_BRANCH"

if [ "$CURRENT_BRANCH" != "main" ]; then
    echo "⚠️  Not on main. Checking if main is merged..."
    
    # Check if main is merged into current branch
    if git merge-base --is-ancestor origin/main HEAD 2>/dev/null; then
        echo "✅ Current branch is up to date with main"
    else
        echo "❌ Current branch is behind main. Merge main first:"
        echo "   git merge origin/main"
        exit 1
    fi
fi

# Validate critical files exist
echo
echo "🔍 Validating critical files..."
if python3 scripts/validate_critical_files.py; then
    echo
    echo "✅ All critical files present. Safe to create branch."
    exit 0
else
    echo
    echo "❌ Critical files missing. Cannot create branch safely."
    echo
    echo "💡 FIX:"
    echo "   1. Find the branch with missing files:"
    echo "      python3 scripts/validate_critical_files.py --fix"
    echo "   2. Merge that branch to main first"
    echo "   3. Then create your new branch"
    exit 1
fi

