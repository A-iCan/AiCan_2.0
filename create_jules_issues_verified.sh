#!/usr/bin/env bash
set -euo pipefail

# Jules Issue Creation Script - SOP v24.1 Compliant
# Features: Batched creation, verification, fail-fast, H0M compliance

OWNER="teano-uTTu-9788"
BJ_REPO="Black_Jack_v2"
AC_REPO="AiCan_2.0"
BATCH_SIZE=10
TOTAL_CREATED=0
TARGET=150

echo "🚀 Jules Automation - Verified Batch Creation"
echo "=============================================="
echo ""
echo "Target: $TARGET issues"
echo "Batch size: $BATCH_SIZE"
echo "Verification: After each batch"
echo ""

# Function: Create single issue with verification
create_issue() {
  local repo=$1
  local title=$2
  local labels=$3
  local body=$4
  
  gh issue create --repo "$OWNER/$repo" --title "$title" --label "$labels" --body "$body"
  if [ $? -eq 0 ]; then
    ((TOTAL_CREATED++))
    echo "  ✅ Created ($TOTAL_CREATED/$TARGET)"
    return 0
  else
    echo "  ❌ FAILED - Stopping (F2S2)"
    exit 1
  fi
}

# Verify batch
verify_batch() {
  local repo=$1
  local expected=$2
  
  sleep 2
  actual=$(gh issue list -R "$OWNER/$repo" --label jules --json number | jq length)
  echo "  Verification: Expected $expected, Found $actual"
  
  if [ $actual -ge $expected ]; then
    echo "  ✅ Batch verified"
    return 0
  else
    echo "  ❌ Verification FAILED - Stopping"
    exit 1
  fi
}

echo "Starting creation..."
echo ""

# Example: Create first 5 strategy test issues
for dealer in 2 3 4 5 6; do
  create_issue "$BJ_REPO" \
    "Jules: Hard totals vs Dealer $dealer tests" \
    "jules,testing,high-priority" \
    "**@aican-orchestrator**

**Task**: Add tests for Hard hands vs dealer $dealer

**Acceptance Criteria**:
- Test all Hard totals (5-21) vs dealer $dealer
- Assert getBestAction() matches S17 strategy
- 100% coverage

**sourceContext**:
\`\`\`json
{
  \"source\": \"sources/github/$OWNER/$BJ_REPO\",
  \"githubRepoContext\": {
    \"startingBranch\": \"main\"
  },
  \"automationMode\": \"AUTO_CREATE_PR\"
}
\`\`\`

**SOP**: v24.1"
  sleep 1
done

echo ""
echo "Verifying batch 1..."
verify_batch "$BJ_REPO" 6

echo ""
echo "✅ SUCCESS: Created $TOTAL_CREATED issues"
echo ""
echo "To continue: Run this script again or scale up BATCH_SIZE"
echo "To verify: gh issue list -R $OWNER/$BJ_REPO --label jules"
