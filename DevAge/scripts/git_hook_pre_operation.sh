#!/bin/bash
#
# Git Hook: Pre-Operation Guard
#
# Prevents errors like: "fatal: 'aicanfly/.git' not recognized as a git repository"
#
# This hook validates paths before git operations to prevent submodule-related errors.
# It can be installed as a pre-commit, pre-push, or pre-receive hook.
#
# Installation:
#   cp scripts/git_hook_pre_operation.sh .git/hooks/pre-commit
#   chmod +x .git/hooks/pre-commit
#
# Or for all hooks:
#   ln -s ../../scripts/git_hook_pre_operation.sh .git/hooks/pre-commit
#   ln -s ../../scripts/git_hook_pre_operation.sh .git/hooks/pre-push
#

set -euo pipefail

# Known problematic paths (removed submodules, worktree artifacts)
PROBLEMATIC_PATHS=(
    "aicanfly/.git"
    "aicanfly"
    "devlab-sandbox/.git"
    "DevAge/archive/AiDP_repo_20251010"
)

# Patterns to exclude
EXCLUDED_PATTERNS=(
    "/.git"
    ".git/"
    "/aicanfly/"
    "/devlab-sandbox/"
    "/worktrees/"
    "/archive/"
)

validate_path() {
    local path="$1"
    
    # Check exact matches
    for problematic in "${PROBLEMATIC_PATHS[@]}"; do
        if [[ "$path" == "$problematic" ]]; then
            echo "❌ Error: Path is in problematic list: $path" >&2
            return 1
        fi
    done
    
    # Check for .git in path
    if [[ "$path" == *"/.git" ]] || [[ "$path" == ".git" ]]; then
        echo "❌ Error: Path contains .git directory: '$path' is not a valid git target" >&2
        return 1
    fi
    
    # Check excluded patterns
    for pattern in "${EXCLUDED_PATTERNS[@]}"; do
        if [[ "$path" == *"$pattern"* ]]; then
            echo "⚠️  Warning: Path matches excluded pattern '$pattern': $path" >&2
            # Don't fail, just warn
        fi
    done
    
    return 0
}

# Main validation logic
validate_git_operation() {
    local errors=0
    
    # Get paths from git operation
    # For pre-commit: staged files
    if [[ "${GIT_HOOK_NAME:-}" == "pre-commit" ]]; then
        while IFS= read -r path; do
            if [[ -n "$path" ]]; then
                if ! validate_path "$path"; then
                    ((errors++))
                fi
            fi
        done < <(git diff --cached --name-only --diff-filter=ACMR 2>/dev/null || true)
    fi
    
    # For pre-push: changed files
    if [[ "${GIT_HOOK_NAME:-}" == "pre-push" ]]; then
        while IFS= read -r path; do
            if [[ -n "$path" ]]; then
                if ! validate_path "$path"; then
                    ((errors++))
                fi
            fi
        done < <(git diff --name-only origin/main...HEAD 2>/dev/null || true)
    fi
    
    if [[ $errors -gt 0 ]]; then
        echo "" >&2
        echo "💡 Tip: Use 'git rm --cached <path>' to remove problematic paths from staging" >&2
        echo "   Or use 'scripts/git_safe_operations.py' for safe git operations" >&2
        return 1
    fi
    
    return 0
}

# Run validation
if ! validate_git_operation; then
    exit 1
fi

exit 0

