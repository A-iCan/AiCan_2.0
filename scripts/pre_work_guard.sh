#!/bin/bash
##
## Pre-Work Guard Script
##
## This script should be run BEFORE starting any development work to prevent
## duplicate work and ensure proper branch setup.
##
## Usage:
##   ./scripts/pre_work_guard.sh <target-branch-name>
##
## Example:
##   ./scripts/pre_work_guard.sh claude/fix-p0-bxs-integration-01Xvb17BPhbuG3VJEUXdvuXB
##

set -e

TARGET_BRANCH="${1:-}"

if [ -z "$TARGET_BRANCH" ]; then
    echo "❌ ERROR: No target branch specified"
    echo "Usage: $0 <target-branch-name>"
    exit 1
fi

echo "🔍 Pre-Work Guard: Checking Branch State"
echo "Target Branch: $TARGET_BRANCH"
echo "="

# 1. Check if target branch exists locally
echo ""
echo "[1/7] Checking if target branch exists locally..."
if git show-ref --verify --quiet "refs/heads/$TARGET_BRANCH"; then
    echo "✓ Branch exists locally"
    BRANCH_EXISTS_LOCAL=true
    LOCAL_COMMIT=$(git rev-parse "$TARGET_BRANCH")
    echo "  Local commit: $LOCAL_COMMIT"
else
    echo "⚠ Branch does not exist locally"
    BRANCH_EXISTS_LOCAL=false
fi

# 2. Check if target branch exists on remote
echo ""
echo "[2/7] Checking if target branch exists on remote..."
git fetch origin --quiet 2>/dev/null || true
if git show-ref --verify --quiet "refs/remotes/origin/$TARGET_BRANCH"; then
    echo "✓ Branch exists on remote"
    BRANCH_EXISTS_REMOTE=true
    REMOTE_COMMIT=$(git rev-parse "origin/$TARGET_BRANCH")
    echo "  Remote commit: $REMOTE_COMMIT"
else
    echo "⚠ Branch does not exist on remote"
    BRANCH_EXISTS_REMOTE=false
fi

# 3. Check if commits from this branch were already merged
echo ""
echo "[3/7] Checking if branch commits are already merged..."
if [ "$BRANCH_EXISTS_REMOTE" = true ]; then
    # Check if remote branch is ancestor of HEAD (default branch)
    DEFAULT_BRANCH=$(git symbolic-ref refs/remotes/origin/HEAD 2>/dev/null | sed 's@^refs/remotes/origin/@@' || echo "main")

    if git merge-base --is-ancestor "origin/$TARGET_BRANCH" "origin/HEAD" 2>/dev/null || \
       git merge-base --is-ancestor "origin/$TARGET_BRANCH" "origin/$DEFAULT_BRANCH" 2>/dev/null; then
        echo "⚠ WARNING: Target branch commits are ALREADY MERGED into default branch"
        echo "  This indicates the work may already be done."
        echo "  Check if you're duplicating existing work!"
        ALREADY_MERGED=true
    else
        echo "✓ Branch commits are not yet merged"
        ALREADY_MERGED=false
    fi
else
    echo "⊘ Cannot check merge status (branch not on remote)"
    ALREADY_MERGED=false
fi

# 4. Check for associated merged PRs
echo ""
echo "[4/7] Checking for associated merged PRs..."
if command -v gh &> /dev/null; then
    BRANCH_NAME="${TARGET_BRANCH#claude/}"  # Remove claude/ prefix for search
    MERGED_PRS=$(gh pr list --state merged --search "$BRANCH_NAME" --json number,title,mergedAt --limit 5 2>/dev/null || echo "[]")

    PR_COUNT=$(echo "$MERGED_PRS" | jq '. | length' 2>/dev/null || echo "0")

    if [ "$PR_COUNT" -gt 0 ]; then
        echo "⚠ WARNING: Found $PR_COUNT merged PR(s) that may be related:"
        echo "$MERGED_PRS" | jq -r '.[] | "  #\(.number): \(.title) (merged: \(.mergedAt))"' 2>/dev/null || true
        echo "  Verify your work doesn't duplicate these PRs!"
    else
        echo "✓ No merged PRs found for this branch"
    fi
else
    echo "⊘ gh CLI not available, skipping PR check"
fi

# 5. Check current branch state
echo ""
echo "[5/7] Checking current git state..."
CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD)
echo "Current branch: $CURRENT_BRANCH"

if [ "$CURRENT_BRANCH" = "$TARGET_BRANCH" ]; then
    echo "⚠ Already on target branch"
    IS_ON_TARGET=true
else
    echo "✓ On different branch (will need to switch or create)"
    IS_ON_TARGET=false
fi

# 6. Check working tree status
echo ""
echo "[6/7] Checking working tree status..."
if git diff-index --quiet HEAD -- 2>/dev/null; then
    echo "✓ Working tree is clean"
    CLEAN_TREE=true
else
    echo "⚠ WARNING: Working tree has uncommitted changes"
    echo "  Uncommitted changes detected. Commit or stash before switching branches."
    CLEAN_TREE=false
fi

# 7. Provide recommendations
echo ""
echo "="
echo "📋 RECOMMENDATIONS:"
echo ""

if [ "$ALREADY_MERGED" = true ]; then
    echo "🚨 CRITICAL: This branch was already merged!"
    echo ""
    echo "Options:"
    echo "  A) Create a NEW branch with different name if doing new work"
    echo "     Example: ${TARGET_BRANCH}-v2-$(date +%Y%m%d)"
    echo ""
    echo "  B) Force-push to existing branch ONLY if:"
    echo "     - You have NEW work not in the merged PR"
    echo "     - You understand you're rewriting history"
    echo "     - You coordinate with team first"
    echo ""
    echo "  C) Verify if work is already done and abandon duplicate work"
    echo ""
elif [ "$BRANCH_EXISTS_LOCAL" = true ] && [ "$BRANCH_EXISTS_REMOTE" = true ]; then
    if [ "$LOCAL_COMMIT" = "$REMOTE_COMMIT" ]; then
        echo "✓ Local and remote branches are in sync"
        echo ""
        echo "Recommended action:"
        echo "  git checkout $TARGET_BRANCH"
    else
        echo "⚠ Local and remote branches DIVERGED"
        echo "  Local:  $LOCAL_COMMIT"
        echo "  Remote: $REMOTE_COMMIT"
        echo ""
        echo "Recommended action:"
        echo "  git checkout $TARGET_BRANCH"
        echo "  git pull --rebase origin $TARGET_BRANCH"
    fi
elif [ "$BRANCH_EXISTS_REMOTE" = true ]; then
    echo "✓ Branch exists on remote but not locally"
    echo ""
    echo "Recommended action:"
    echo "  git checkout -b $TARGET_BRANCH origin/$TARGET_BRANCH"
elif [ "$BRANCH_EXISTS_LOCAL" = true ]; then
    echo "✓ Branch exists locally but not on remote"
    echo ""
    echo "Recommended action:"
    echo "  git checkout $TARGET_BRANCH"
    echo "  git push -u origin $TARGET_BRANCH"
else
    echo "✓ Branch does not exist (will be created)"
    echo ""
    echo "Recommended action:"
    echo "  git checkout -b $TARGET_BRANCH"
fi

echo ""
echo "="

# Exit with warning code if already merged
if [ "$ALREADY_MERGED" = true ]; then
    echo ""
    echo "⚠ Exiting with warning (code 2) due to already-merged branch"
    exit 2
fi

echo "✅ Pre-work guard check complete"
exit 0
