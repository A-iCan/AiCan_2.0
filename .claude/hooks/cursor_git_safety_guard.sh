#!/bin/bash
################################################################################
# CURSOR 2.1 GIT SAFETY GUARD
# Prevents: "fatal: 'aicanfly/.git' not recognized as a git repository"
# Author: CC (Claude Code)
# SOP: v25.2 § IFF Protocol
################################################################################

set -euo pipefail

REPO_ROOT="/Users/nguythe/AiCan_2.0"
GUARD_NAME="cursor-git-safety-guard"
LOG_FILE="${REPO_ROOT}/.claude/logs/cursor_git_guard.log"

# Create log directory if needed
mkdir -p "$(dirname "$LOG_FILE")"

log_message() {
    local level="$1"
    local msg="$2"
    local timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    echo "[$timestamp] [$level] $msg" >> "$LOG_FILE"
}

log_message "INFO" "Starting cursor-git-safety-guard execution"

# ============================================================================
# GUARD 1: Detect and remove problematic .git directories
# ============================================================================
detect_and_remove_git_dirs() {
    log_message "INFO" "Scanning for problematic .git directories..."

    local found_problems=0

    # Find all .git directories under aicanfly paths
    while IFS= read -r git_dir; do
        if [ -n "$git_dir" ]; then
            log_message "WARNING" "Found problematic .git: $git_dir"
            rm -rf "$git_dir" && \
                log_message "INFO" "Removed: $git_dir" || \
                log_message "ERROR" "Failed to remove: $git_dir"
            found_problems=$((found_problems + 1))
        fi
    done < <(find "$REPO_ROOT" \
        -path "*aicanfly*" \
        -name ".git" \
        -type d \
        2>/dev/null || true)

    if [ $found_problems -gt 0 ]; then
        log_message "WARNING" "Removed $found_problems problematic .git directories"
    else
        log_message "INFO" "No problematic .git directories found ✅"
    fi
}

# ============================================================================
# GUARD 2: Verify .gitignore configuration
# ============================================================================
verify_gitignore() {
    log_message "INFO" "Verifying .gitignore aicanfly entries..."

    local gitignore_file="$REPO_ROOT/.gitignore"
    local required_entries=(
        "**/aicanfly/.git"
        "**/aicanfly/.gitmodules"
        "apps/aicanfly/"
        "aicanfly/"
    )

    local missing_count=0
    for entry in "${required_entries[@]}"; do
        if grep -q "^$entry$" "$gitignore_file"; then
            log_message "INFO" ".gitignore has entry: $entry ✅"
        else
            log_message "WARNING" ".gitignore missing entry: $entry"
            missing_count=$((missing_count + 1))
        fi
    done

    if [ $missing_count -gt 0 ]; then
        log_message "ERROR" "$missing_count required .gitignore entries missing"
        return 1
    fi
}

# ============================================================================
# GUARD 3: Pre-commit hook to prevent git issues
# ============================================================================
create_precommit_guard() {
    log_message "INFO" "Verifying pre-commit guard..."

    local precommit_hook="$REPO_ROOT/.git/hooks/pre-commit"

    if [ ! -f "$precommit_hook" ]; then
        log_message "WARNING" "Pre-commit hook not found at $precommit_hook"
        return 1
    fi

    # Check if guard is in the hook
    if grep -q "cursor.git.safety" "$precommit_hook"; then
        log_message "INFO" "Pre-commit guard is installed ✅"
    else
        log_message "WARNING" "Pre-commit guard may not be installed"
    fi
}

# ============================================================================
# GUARD 4: Test git diff (the actual Cursor operation)
# ============================================================================
test_git_diff() {
    log_message "INFO" "Testing git diff operation (simulating Cursor 2.1)..."

    # This is what Cursor 2.1 runs: git diff --stat HEAD...origin/main
    # We'll test a simple git diff first
    local test_output
    if test_output=$(cd "$REPO_ROOT" && git diff --stat 2>&1); then
        log_message "INFO" "git diff operation successful ✅"
    else
        log_message "ERROR" "git diff failed: $test_output"
        return 1
    fi
}

# ============================================================================
# MAIN EXECUTION
# ============================================================================
main() {
    log_message "INFO" "=========================================="
    log_message "INFO" "CURSOR 2.1 GIT SAFETY GUARD (FULL RUN)"
    log_message "INFO" "=========================================="

    local errors=0

    # Run all guards
    if ! detect_and_remove_git_dirs; then
        errors=$((errors + 1))
    fi

    if ! verify_gitignore; then
        errors=$((errors + 1))
    fi

    if ! create_precommit_guard; then
        log_message "WARNING" "Pre-commit hook check failed (non-blocking)"
    fi

    if ! test_git_diff; then
        errors=$((errors + 1))
    fi

    log_message "INFO" "=========================================="
    if [ $errors -eq 0 ]; then
        log_message "INFO" "✅ ALL GUARDS PASSED"
        echo "✅ Cursor 2.1 git safety verified"
        return 0
    else
        log_message "ERROR" "❌ $errors guard(s) failed"
        echo "❌ Cursor 2.1 git safety check failed (see log)"
        return 1
    fi
}

main "$@"
