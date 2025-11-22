#!/bin/bash
#
# Fix aicanfly/.git Error - One-Time Cleanup Script
#
# This script performs a one-time cleanup to prevent the error:
#   "fatal: 'aicanfly/.git' not recognized as a git repository"
#
# Actions:
# 1. Removes aicanfly from git index if it exists
# 2. Adds aicanfly to .gitignore if not already present
# 3. Cleans up worktree references
# 4. Validates git operations
#

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

echo "🔧 Fixing aicanfly/.git error..."

# Step 1: Check if aicanfly is tracked
if git ls-files | grep -q "^aicanfly"; then
    echo "⚠️  Found aicanfly in git index, removing..."
    git rm --cached -r aicanfly 2>/dev/null || true
    echo "✅ Removed aicanfly from git index"
fi

# Step 2: Add to .gitignore if not present
if ! grep -q "^aicanfly" .gitignore 2>/dev/null; then
    echo "" >> .gitignore
    echo "# Removed submodule (prevents 'aicanfly/.git' error)" >> .gitignore
    echo "aicanfly/" >> .gitignore
    echo "✅ Added aicanfly to .gitignore"
fi

# Step 3: Clean up submodule references
if [[ -f .gitmodules ]] && grep -q "aicanfly" .gitmodules 2>/dev/null; then
    echo "⚠️  Found aicanfly in .gitmodules, removing..."
    git config --file=.gitmodules --remove-section submodule.aicanfly 2>/dev/null || true
    git add .gitmodules
    echo "✅ Removed aicanfly from .gitmodules"
fi

# Step 4: Validate git operations
echo ""
echo "🧪 Testing git operations..."

# Test git diff (should not error)
if git diff HEAD --name-only 2>&1 | grep -q "aicanfly/.git"; then
    echo "❌ Error: git diff still references aicanfly/.git"
    exit 1
fi

# Test git status
if ! git status --porcelain >/dev/null 2>&1; then
    echo "❌ Error: git status failed"
    exit 1
fi

echo "✅ Git operations validated"

# Step 5: Install hooks (optional)
if [[ "${INSTALL_HOOKS:-}" == "1" ]]; then
    echo ""
    echo "📦 Installing git hooks..."
    mkdir -p .git/hooks
    cp scripts/git_hook_pre_operation.sh .git/hooks/pre-commit
    chmod +x .git/hooks/pre-commit
    echo "✅ Installed pre-commit hook"
fi

echo ""
echo "✅ Fix complete!"
echo ""
echo "💡 To prevent future errors:"
echo "   1. Use 'scripts/git_safe_operations.py' for git operations"
echo "   2. Install hooks: INSTALL_HOOKS=1 ./scripts/fix_aicanfly_git_error.sh"
echo "   3. Avoid referencing aicanfly/.git in git commands"

