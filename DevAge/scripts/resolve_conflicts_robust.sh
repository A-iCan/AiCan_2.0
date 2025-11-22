#!/usr/bin/env bash
set -euo pipefail

# CU-3: Robust PR Conflict Resolution
# Uses GitHub API and git operations to resolve conflicts

REPO="A-iCan/AiCan_2.0"
WORK_DIR="/tmp/cu3-pr-resolution"
PR_NUM="${1:-2166}"

echo "=== Resolving conflicts for PR #$PR_NUM ==="

# Clean work directory
rm -rf "$WORK_DIR"
mkdir -p "$WORK_DIR"
cd "$WORK_DIR"

# Clone fresh copy
echo "Cloning repository..."
git clone "https://github.com/$REPO.git" repo
cd repo

# Checkout PR branch
echo "Checking out PR #$PR_NUM..."
gh pr checkout $PR_NUM --repo $REPO

# Get PR branch name
PR_BRANCH=$(git branch --show-current)
echo "PR branch: $PR_BRANCH"

# Fetch and merge main
echo "Fetching latest main..."
git fetch origin main

echo "Merging main into $PR_BRANCH..."
if git merge origin/main --no-edit; then
  echo "✅ No conflicts! Merging cleanly..."
  git push origin "$PR_BRANCH"
  echo "✅ PR #$PR_NUM updated successfully"
else
  echo "⚠️ Conflicts detected. Auto-resolving with strategy:"
  echo "   - For most files: accept main (theirs)"
  echo "   - For PR-specific files: keep PR version (ours)"
  
  # List conflicted files
  CONFLICTS=$(git diff --name-only --diff-filter=U)
  echo "Conflicted files:"
  echo "$CONFLICTS"
  
  # Auto-resolve: accept main for most files, keep PR for specific ones
  for file in $CONFLICTS; do
    # Keep PR version for PR-specific changes
    if [[ "$file" == *"fix/cc3"* ]] || [[ "$file" == *"GOOGLE_AI_API_KEY"* ]]; then
      echo "Keeping PR version for: $file"
      git checkout --ours "$file"
    else
      echo "Accepting main version for: $file"
      git checkout --theirs "$file"
    fi
    git add "$file"
  done
  
  # Complete merge
  git commit -m "Merge main into PR branch (conflicts resolved by CU-3)"
  git push origin "$PR_BRANCH"
  echo "✅ Conflicts resolved and pushed for PR #$PR_NUM"
fi

echo ""
echo "=== PR #$PR_NUM Resolution Complete ==="

