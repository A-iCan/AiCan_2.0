#!/usr/bin/env bash
# CI Scope Simulate - Helper for testing ci_scope_check.sh
# Purpose: Create test scenarios and validate ci_scope_check behavior
# Usage: ./ci_scope_simulate.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
CI_SCOPE_CHECK="$REPO_ROOT/DevAge/scripts/ci_scope_check.sh"

echo "=== CI Scope Check Test Simulator ==="
echo "Repository: $REPO_ROOT"
echo "Script: $CI_SCOPE_CHECK"
echo ""

# Verify script exists
if [ ! -f "$CI_SCOPE_CHECK" ]; then
  echo "ERROR: ci_scope_check.sh not found at $CI_SCOPE_CHECK"
  exit 1
fi

cd "$REPO_ROOT"

# Test counter
test_passed=0
test_failed=0

# Helper function to run a test
run_test() {
  local test_name="$1"
  local expected_exit="$2"
  local base_ref="$3"
  local head_sha="$4"
  
  echo "Test: $test_name"
  echo "  Expected: $([ "$expected_exit" -eq 0 ] && echo "run CI" || echo "skip CI") (exit $expected_exit)"
  
  set +e
  "$CI_SCOPE_CHECK" "$base_ref" "$head_sha" >/dev/null 2>&1
  actual_exit=$?
  set -e
  
  if [ $actual_exit -eq $expected_exit ]; then
    echo "  ✓ PASS (exit $actual_exit)"
    ((test_passed++))
  else
    echo "  ✗ FAIL (exit $actual_exit, expected $expected_exit)"
    ((test_failed++))
  fi
  echo ""
}

# Setup: Create a temporary test branch
echo "Setting up test environment..."
TEST_BRANCH="test-ci-scope-$(date +%s)"
ORIGINAL_BRANCH=$(git rev-parse --abbrev-ref HEAD)

# Ensure we're in a clean state
git stash --quiet 2>/dev/null || true

# Create test branch from current HEAD
git checkout -b "$TEST_BRANCH" >/dev/null 2>&1

echo "Test branch created: $TEST_BRANCH"
echo ""

# Test 1: Docs-only change (should skip CI)
echo "=== Test 1: Docs-only change ==="
echo "Creating docs-only commit..."
echo "Test documentation change" > /tmp/test_readme.md
git add -A >/dev/null 2>&1 || true
git checkout -b "test-docs-only-$$" >/dev/null 2>&1
echo "# Test Readme Update" > README_TEST.md
git add README_TEST.md >/dev/null 2>&1
git commit -m "docs: test readme update" --no-verify >/dev/null 2>&1 || true
DOCS_COMMIT=$(git rev-parse HEAD)
git checkout "$TEST_BRANCH" >/dev/null 2>&1
run_test "Docs-only change" 1 "$TEST_BRANCH" "$DOCS_COMMIT"

# Test 2: Code change (should run CI)
echo "=== Test 2: Code change ==="
git checkout -b "test-code-change-$$" >/dev/null 2>&1
echo "print('test')" > test_code.py
git add test_code.py >/dev/null 2>&1
git commit -m "feat: test code change" --no-verify >/dev/null 2>&1 || true
CODE_COMMIT=$(git rev-parse HEAD)
git checkout "$TEST_BRANCH" >/dev/null 2>&1
run_test "Code change" 0 "$TEST_BRANCH" "$CODE_COMMIT"

# Test 3: Mixed changes (should run CI)
echo "=== Test 3: Mixed docs and code changes ==="
git checkout -b "test-mixed-$$" >/dev/null 2>&1
echo "# Updated docs" >> README_TEST2.md
echo "console.log('test');" > test.js
git add README_TEST2.md test.js >/dev/null 2>&1
git commit -m "feat: mixed changes" --no-verify >/dev/null 2>&1 || true
MIXED_COMMIT=$(git rev-parse HEAD)
git checkout "$TEST_BRANCH" >/dev/null 2>&1
run_test "Mixed docs and code" 0 "$TEST_BRANCH" "$MIXED_COMMIT"

# Test 4: Workflow file change (should run CI)
echo "=== Test 4: Workflow file change ==="
git checkout -b "test-workflow-$$" >/dev/null 2>&1
mkdir -p .github/workflows
echo "name: test" > .github/workflows/test.yml
git add .github/workflows/test.yml >/dev/null 2>&1
git commit -m "ci: add test workflow" --no-verify >/dev/null 2>&1 || true
WORKFLOW_COMMIT=$(git rev-parse HEAD)
git checkout "$TEST_BRANCH" >/dev/null 2>&1
run_test "Workflow change" 0 "$TEST_BRANCH" "$WORKFLOW_COMMIT"

# Cleanup
echo "=== Cleanup ==="
git checkout "$ORIGINAL_BRANCH" >/dev/null 2>&1
git branch -D "$TEST_BRANCH" >/dev/null 2>&1 || true
git branch -D "test-docs-only-$$" >/dev/null 2>&1 || true
git branch -D "test-code-change-$$" >/dev/null 2>&1 || true
git branch -D "test-mixed-$$" >/dev/null 2>&1 || true
git branch -D "test-workflow-$$" >/dev/null 2>&1 || true
rm -f README_TEST.md README_TEST2.md test_code.py test.js 2>/dev/null || true
rm -rf .github/workflows/test.yml 2>/dev/null || true
git stash pop --quiet 2>/dev/null || true

echo "Test branches cleaned up"
echo ""

# Summary
echo "=== Test Summary ==="
echo "Passed: $test_passed"
echo "Failed: $test_failed"
echo ""

if [ $test_failed -eq 0 ]; then
  echo "✓ All tests passed!"
  exit 0
else
  echo "✗ Some tests failed"
  exit 1
fi
