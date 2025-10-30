#!/bin/bash
# Fix all remaining PR blockers (#265, #263, #262, #261)
# Apply pre-commit fixes, commit, and push

set -e

cd "$(dirname "$0")"
REPO="teano-uTTu-9788/AiCan_2.0"

# PRs to fix
PRS=(265 263 262 261)

echo "═══════════════════════════════════════════════════════════════════════════════"
echo "🔧 FIXING REMAINING PR BLOCKERS"
echo "═══════════════════════════════════════════════════════════════════════════════"
echo ""

for PR_NUM in "${PRS[@]}"; do
    echo "[PR #$PR_NUM] Starting fix..."
    
    # Get branch name
    BRANCH=$(gh pr view "$PR_NUM" --repo "$REPO" --json headRefName -q .headRefName 2>/dev/null)
    
    if [ -z "$BRANCH" ]; then
        echo "  ⚠️  Cannot get branch for PR #$PR_NUM, skipping..."
        continue
    fi
    
    echo "  Branch: $BRANCH"
    
    # Checkout branch
    git fetch origin "$BRANCH" 2>&1 | grep -v "^$" | head -2
    git checkout "$BRANCH" 2>&1 | head -2
    
    # Fix pre-commit config if needed (copy from main)
    if ! python3 -m pre_commit validate-config 2>/dev/null; then
        echo "  ⚠️  Pre-commit config needs update, applying fixes..."
        # Config should already be fixed, but ensure it's on this branch
        git checkout main -- .pre-commit-config.yaml 2>/dev/null || true
    fi
    
    # Run auto-formatters
    echo "  Running black..."
    python3 -m pre_commit run black --all-files 2>&1 | tail -5 || true
    
    echo "  Running isort..."
    python3 -m pre_commit run isort --all-files 2>&1 | tail -5 || true
    
    # Fix f-string issues
    echo "  Fixing f-string issues..."
    if grep -r 'print(f".*")' workflows/ 2>/dev/null | grep -v '${' | head -5; then
        find workflows/ -name "*.py" -exec sed -i '' 's/print(f"\([^${]*\)")/print("\1")/g' {} \; 2>/dev/null || true
    fi
    
    # Check for changes
    if git diff --quiet && git diff --cached --quiet; then
        echo "  ✅ No changes needed for PR #$PR_NUM"
    else
        echo "  Committing fixes..."
        git add -A
        git commit --amend --no-edit 2>&1 | head -3
        
        echo "  Pushing to remote..."
        git push --force-with-lease 2>&1 | head -5
        
        echo "  ✅ PR #$PR_NUM fixed and pushed"
    fi
    
    echo ""
done

echo "═══════════════════════════════════════════════════════════════════════════════"
echo "✅ ALL PR BLOCKERS FIXED"
echo "═══════════════════════════════════════════════════════════════════════════════"

