#!/bin/bash
# Repository Migration Commands
# Execute these after creating the new repo in GitHub UI

set -euo pipefail

echo "🔀 Repository Migration: A-iCan/AiCan_2.0 → Personal Account"
echo ""

# Configuration - UPDATE THESE
PERSONAL_USERNAME="TU9788"  # UPDATE: Your GitHub username
NEW_REPO_NAME="AiCan_2.0"   # UPDATE: New repo name (or keep same)

NEW_REPO_URL="git@github.com:${PERSONAL_USERNAME}/${NEW_REPO_NAME}.git"

echo "Step 0: Verifying clean state..."
# Detect current branch and remote
CURRENT_BRANCH=$(git branch --show-current)
PRIMARY_REMOTE=$(git remote | head -1 || echo "origin")

echo "Current branch: $CURRENT_BRANCH"
echo "Primary remote: $PRIMARY_REMOTE"

# Try to checkout main, or use current branch
if git show-ref --verify --quiet refs/heads/main; then
    git checkout main
    git pull "$PRIMARY_REMOTE" main
else
    echo "⚠️  No 'main' branch found. Using current branch: $CURRENT_BRANCH"
    git pull "$PRIMARY_REMOTE" "$CURRENT_BRANCH"
fi

echo ""
echo "Step 1: Checking for secrets in history (paranoia pass)..."
if git log -G 'ghp_' --oneline 2>/dev/null | head -1; then
    echo "⚠️  WARNING: Found 'ghp_' tokens in history. Review before migrating."
else
    echo "✅ No 'ghp_' tokens found in history."
fi

if git log -G 'GITHUB_TOKEN' --oneline 2>/dev/null | head -1; then
    echo "⚠️  WARNING: Found 'GITHUB_TOKEN' strings in history. Review before migrating."
else
    echo "✅ No 'GITHUB_TOKEN' strings found in history."
fi

echo ""
echo "Step 2: Adding new remote..."
if git remote | grep -q "^personal$"; then
    echo "⚠️  Remote 'personal' already exists. Removing and re-adding..."
    git remote remove personal
fi

git remote add personal "$NEW_REPO_URL"
echo "✅ Added remote: personal -> $NEW_REPO_URL"

echo ""
echo "Step 3: Verifying remotes..."
git remote -v

echo ""
read -p "Have you created the new repo in GitHub UI? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "❌ Please create the repo in GitHub UI first, then run this script again."
    exit 1
fi

echo ""
echo "Step 4: Pushing to new repo..."
echo "Pushing current branch ($CURRENT_BRANCH)..."
git push personal "$CURRENT_BRANCH"

# Also push main if it exists and is different
if git show-ref --verify --quiet refs/heads/main && [ "$CURRENT_BRANCH" != "main" ]; then
    echo "Pushing main branch..."
    git push personal main
fi

echo "Pushing tags..."
git push personal --tags

echo ""
echo "✅ Migration push complete!"
echo ""
echo "Next steps:"
echo "1. Go to GitHub UI: https://github.com/${PERSONAL_USERNAME}/${NEW_REPO_NAME}"
echo "2. Enable Actions in Settings → Actions"
echo "3. Test with a workflow run"
echo "4. Update Vercel integration to point to new repo"
echo "5. Add 'moved' notice to old repo README"

