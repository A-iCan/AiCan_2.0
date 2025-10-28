#!/usr/bin/env bash
#
# demo_dry_run.sh - Demonstrates the stale PR cleanup dry-run mode
#
# This script shows how to safely test the cleanup workflow before running in production.
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLEANUP_SCRIPT="$SCRIPT_DIR/../.github/scripts/close_stale_prs.sh"

echo "========================================="
echo "Stale PR Cleanup - Dry-Run Demo"
echo "========================================="
echo ""

# Check prerequisites
if [[ -z "${GITHUB_TOKEN:-}" ]]; then
    echo "⚠️  GITHUB_TOKEN not set. This is a demonstration only."
    echo "    In production, you would need a valid GitHub token."
    echo ""
    export GITHUB_TOKEN="demo_token_not_valid"
fi

if [[ -z "${GITHUB_REPOSITORY:-}" ]]; then
    echo "⚠️  GITHUB_REPOSITORY not set. Using demo value."
    echo ""
    export GITHUB_REPOSITORY="owner/repo"
fi

echo "Configuration:"
echo "  Repository: $GITHUB_REPOSITORY"
echo "  Token: ${GITHUB_TOKEN:0:10}..."
echo ""

echo "========================================="
echo "Example 1: Dry-run with PR range"
echo "========================================="
echo ""
echo "Command: $CLEANUP_SCRIPT --dry-run --pr-range 1:5"
echo ""
echo "This would:"
echo "  1. Check if label 'stale-pr' exists"
echo "  2. Enumerate PRs #1 through #5"
echo "  3. For each PR: show what backup branch would be created"
echo "  4. Show which PRs would be labeled and closed"
echo "  5. Make NO actual changes"
echo ""

echo "========================================="
echo "Example 2: Dry-run with label filter"
echo "========================================="
echo ""
echo "Command: $CLEANUP_SCRIPT --dry-run --label test-pr"
echo ""
echo "This would:"
echo "  1. Find all open PRs with label 'test-pr'"
echo "  2. Show backup branch names for each"
echo "  3. Show which PRs would be closed"
echo "  4. Make NO actual changes"
echo ""

echo "========================================="
echo "Example 3: Dry-run with age filter"
echo "========================================="
echo ""
echo "Command: $CLEANUP_SCRIPT --dry-run --label test-pr --age-days 30"
echo ""
echo "This would:"
echo "  1. Find all open PRs with label 'test-pr'"
echo "  2. Filter to only PRs older than 30 days"
echo "  3. Show backup branch names for each"
echo "  4. Show which PRs would be closed"
echo "  5. Make NO actual changes"
echo ""

echo "========================================="
echo "Production Run (after dry-run)"
echo "========================================="
echo ""
echo "After reviewing dry-run output, remove --dry-run flag:"
echo ""
echo "Command: $CLEANUP_SCRIPT --pr-range 1:5"
echo ""
echo "This WILL:"
echo "  1. Create label 'stale-pr' if missing"
echo "  2. Enumerate PRs #1 through #5"
echo "  3. For each PR:"
echo "     a. Fetch head branch SHA"
echo "     b. Create backup branch: backup/pr-<N>-<title>"
echo "     c. Add 'stale-pr' label"
echo "     d. Close the PR"
echo "  4. Print summary of actions taken"
echo ""

echo "========================================="
echo "Safety Tips"
echo "========================================="
echo ""
echo "✓ Always run --dry-run first"
echo "✓ Start with small PR ranges (e.g., 1:10)"
echo "✓ Verify backups exist after running"
echo "✓ Keep backup branches for future reference"
echo ""

echo "For full documentation, see:"
echo "  docs/STALE_PR_CLEANUP.md"
echo ""
