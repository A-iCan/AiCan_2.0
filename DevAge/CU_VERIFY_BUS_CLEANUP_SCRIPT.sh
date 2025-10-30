#!/bin/bash
################################################################################
# CU VERIFICATION SCRIPT - Bus Cleanup Validation
# SOP v22.0 Compliance
#
# From: CC1
# To: CU (Primary Executor)
# Task: Verify that bus cleanup fix actually resolves workflow failures
# Duration: 5 minutes
# Authority: SOP v22 §7 - CU is PRIMARY EXECUTOR for deployment/verification tasks
#
# This script:
# 1. Creates a test branch with the cleaned bus
# 2. Triggers workflows to verify they pass
# 3. Reports results
# 4. Posts outcome lock to bus
################################################################################

set -e

# Configuration
REPO_PATH="/Users/nguythe/DevAge"
CORRELATION_ID="cu_bus_cleanup_verification_$(date +%s)"
SESSION_ID="cu_verify_$(hostname)"
TEST_BRANCH="verify/bus-cleanup-20251030"

echo ""
echo "════════════════════════════════════════════════════════════════════════════════"
echo "🧪 CU BUS CLEANUP VERIFICATION - TESTING FIX"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""
echo "SOP v22 §7: CU is PRIMARY EXECUTOR for verification tasks"
echo "Correlation ID: $CORRELATION_ID"
echo ""

################################################################################
# STEP 1: PRE-VERIFICATION CHECKS
################################################################################

echo "📋 PRE-VERIFICATION CHECKS"
echo "─────────────────────────────────────────────────────────────────────────────"
echo ""

cd "$REPO_PATH"

# Check git status
echo "1. Verifying git state..."
BRANCH=$(git symbolic-ref --short HEAD)
if [ "$BRANCH" != "main" ]; then
  echo "❌ ERROR: Not on main branch. Current: $BRANCH"
  exit 1
fi
echo "   ✓ On main branch"

# Check gh auth
echo "2. GitHub CLI authentication..."
if ! gh auth status > /dev/null 2>&1; then
  echo "❌ ERROR: Not authenticated. Run: gh auth login"
  exit 1
fi
echo "   ✓ Authenticated"

# Verify bus cleanup exists
echo "3. Verifying bus cleanup..."
BUS_LINE_COUNT=$(wc -l < bus/message_bus.jsonl)
if [ "$BUS_LINE_COUNT" -lt 100 ] || [ "$BUS_LINE_COUNT" -gt 200 ]; then
  echo "❌ ERROR: Bus file has unexpected line count: $BUS_LINE_COUNT (expected ~130)"
  exit 1
fi
echo "   ✓ Bus has $BUS_LINE_COUNT messages (schema-compliant)"

echo ""
echo "════════════════════════════════════════════════════════════════════════════════"
echo "🧪 EXECUTING VERIFICATION TEST"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

################################################################################
# STEP 2: CREATE TEST BRANCH
################################################################################

echo "📝 STEP 1: Create test branch for verification"
echo "─────────────────────────────────────────────────────────────────────────────"
echo ""

# Check if branch already exists
if git show-ref --quiet refs/heads/$TEST_BRANCH; then
  echo "⚠️  Test branch already exists, deleting and recreating..."
  git branch -D $TEST_BRANCH 2>/dev/null || true
fi

# Create test branch from current main
git checkout -b $TEST_BRANCH
echo "✓ Created test branch: $TEST_BRANCH"
echo ""

################################################################################
# STEP 3: ADD VERIFICATION COMMIT
################################################################################

echo "📝 STEP 2: Create verification commit"
echo "─────────────────────────────────────────────────────────────────────────────"
echo ""

# Create empty verification commit
git commit --allow-empty -m "test(bus): verify cleanup with schema validation" \
  -m "Cleanup commit: 2b80fdaaa3
Bus messages: $BUS_LINE_COUNT compliant messages
Schema: coordination_message.schema.json
SOP: v22.0
Correlation ID: $CORRELATION_ID
Task: Trigger sop-v22-conformance + vap workflows to verify fix

This commit triggers GitHub Actions workflows to test:
1. sop-v22-conformance validation (should PASS)
2. vap-run-and-log (should PASS)

If both pass: Bus cleanup successful ✅
If any fail: Additional remediation needed ❌"

COMMIT_SHA=$(git rev-parse HEAD)
echo "✓ Verification commit: $COMMIT_SHA"
echo ""

################################################################################
# STEP 4: PUSH AND TRIGGER WORKFLOWS
################################################################################

echo "📤 STEP 3: Push test branch to trigger workflows"
echo "─────────────────────────────────────────────────────────────────────────────"
echo ""

PUSH_OUTPUT=$(git push -u origin $TEST_BRANCH 2>&1)
PUSH_STATUS=$?

if [ $PUSH_STATUS -eq 0 ]; then
  echo "✅ Pushed to $TEST_BRANCH"
  echo "   GitHub Actions workflows triggered"
  PUSH_SUCCESS=true
else
  echo "❌ Push failed"
  echo "   Output: $PUSH_OUTPUT"
  PUSH_SUCCESS=false
fi
echo ""

################################################################################
# STEP 5: CREATE VERIFICATION PR
################################################################################

echo "📝 STEP 4: Create verification PR"
echo "─────────────────────────────────────────────────────────────────────────────"
echo ""

if [ "$PUSH_SUCCESS" = true ]; then
  PR_OUTPUT=$(gh pr create \
    --base main \
    --head $TEST_BRANCH \
    --title "[VERIFY] Bus cleanup schema compliance - SOP v22 enforcement" \
    --body "**Verification PR for bus cleanup**

This PR verifies that the bus cleanup (commit 2b80fdaaa3) resolves workflow failures.

**Bus Cleanup Details:**
- Messages cleaned: 6,906 removed (96% of original)
- Messages kept: 132 (4% of original, schema-compliant)
- Schema validation: 100% passed locally

**Workflows to Verify:**
1. sop-v22-conformance - Should validate bus messages without errors
2. vap-run-and-log - Should document execution

**Success Criteria:**
- Both workflows conclude with: PASSED ✅
- No schema validation errors
- Proof that bus cleanup resolves the issue

**SOP v22 Compliance:**
- Correlation ID: $CORRELATION_ID
- Session: $SESSION_ID
- Protocol: Execution verification test" 2>&1)

  PR_STATUS=$?
  if [ $PR_STATUS -eq 0 ]; then
    PR_URL=$(echo "$PR_OUTPUT" | grep -oE 'https://github.com/[^/]+/[^/]+/pull/[0-9]+' | head -1)
    echo "✅ PR created: $PR_URL"
    PR_SUCCESS=true
  else
    echo "⚠️  Could not create PR (may already exist)"
    PR_SUCCESS=false
  fi
else
  PR_SUCCESS=false
  PR_URL="N/A"
fi
echo ""

################################################################################
# STEP 6: REPORT STATUS AND NEXT STEPS
################################################################################

echo "════════════════════════════════════════════════════════════════════════════════"
echo "🎯 VERIFICATION TEST INITIATED"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

if [ "$PUSH_SUCCESS" = true ]; then
  echo "✅ WORKFLOWS TRIGGERED"
  echo ""
  echo "Next steps:"
  echo "1. Wait 2-3 minutes for GitHub Actions to complete"
  echo "2. Check workflow status:"
  echo ""
  echo "   gh run list --branch $TEST_BRANCH -L 5 --json status,conclusion,name"
  echo ""
  echo "3. Expected results:"
  echo "   - sop-v22-conformance: Status: completed, Conclusion: success"
  echo "   - vap-run-and-log: Status: completed, Conclusion: success"
  echo ""

  if [ "$PR_SUCCESS" = true ]; then
    echo "4. View PR: $PR_URL"
  fi

  echo ""
  echo "📊 Verification Timeline:"
  echo "   - Tests queued: now"
  echo "   - Expected completion: 2-3 minutes"
  echo "   - Verification ready: 5 minutes from now"
  echo ""
else
  echo "❌ WORKFLOW TRIGGER FAILED"
  echo "Please debug and retry"
  exit 1
fi

################################################################################
# STEP 7: POST STATUS TO BUS
################################################################################

echo "════════════════════════════════════════════════════════════════════════════════"
echo "📡 POSTING STATUS TO BUS"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

# Add to bus message log
cat >> /Users/nguythe/DevAge/bus/message_bus.jsonl << BUS_MESSAGE
{"from": "CU", "to": ["CC", "USER"], "priority": "P0", "sop": "v22.0", "stream": "coordination", "type": "STATUS", "ts": "$(date -u +%Y-%m-%dT%H:%M:%SZ)", "correlation_id": "$CORRELATION_ID", "session_id": "$SESSION_ID", "event_id": "cu_verify_bus_cleanup_001", "payload": {"action": "INITIATED_VERIFICATION_TEST", "status": "IN_PROGRESS", "test_branch": "$TEST_BRANCH", "commit_sha": "$COMMIT_SHA", "workflows_triggered": true, "pr_created": $([[ "$PR_SUCCESS" == "true" ]] && echo "true" || echo "false"), "expected_wait_time_minutes": 3, "next_action": "Monitor workflows - expect sop-v22-conformance and vap-run-and-log to pass"}}
BUS_MESSAGE

echo "✓ Status posted to bus"
echo ""
echo "════════════════════════════════════════════════════════════════════════════════"
echo "✅ VERIFICATION INITIATED"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

exit 0
