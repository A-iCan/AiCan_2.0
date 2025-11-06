#!/bin/bash
# Verify A-iCan Org Setup is Complete
#
# Run this AFTER you've completed manual browser steps
# Tests all org connectivity without relying on redirects

set -euo pipefail

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

ORG="A-iCan"
REPO="AiCan_2.0"
FULL_REPO="$ORG/$REPO"

echo "════════════════════════════════════════════════════════"
echo "A-iCan Org Setup Verification"
echo "════════════════════════════════════════════════════════"
echo

PASS=0
FAIL=0
TOTAL=8

# Test 1: Org repo exists
echo "Test 1/8: Org repo accessible"
if gh repo view "$FULL_REPO" &> /dev/null; then
    echo -e "${GREEN}✅ PASS${NC}: $FULL_REPO accessible"
    ((PASS++))
else
    echo -e "${RED}❌ FAIL${NC}: Cannot access $FULL_REPO"
    ((FAIL++))
fi
echo

# Test 2: Owner is org (not personal)
echo "Test 2/8: Repo owner verification"
OWNER=$(gh api "repos/$FULL_REPO" 2>/dev/null | jq -r '.owner.login' || echo "ERROR")
if [ "$OWNER" = "$ORG" ]; then
    echo -e "${GREEN}✅ PASS${NC}: Owner is $ORG (org, not personal)"
    ((PASS++))
else
    echo -e "${RED}❌ FAIL${NC}: Owner is $OWNER (expected $ORG)"
    ((FAIL++))
fi
echo

# Test 3: Direct API access (no redirects)
echo "Test 3/8: Direct API access"
FULL_NAME=$(gh api "repos/$FULL_REPO" 2>/dev/null | jq -r '.full_name' || echo "ERROR")
if [ "$FULL_NAME" = "$FULL_REPO" ]; then
    echo -e "${GREEN}✅ PASS${NC}: Direct access works (not via redirect)"
    ((PASS++))
else
    echo -e "${RED}❌ FAIL${NC}: Got $FULL_NAME (may be redirect)"
    ((FAIL++))
fi
echo

# Test 4: Org installations exist
echo "Test 4/8: Org GitHub App installations"
INSTALLATIONS=$(gh api "/orgs/$ORG/installations" 2>/dev/null | jq -r '.total_count // 0' || echo "0")
if [ "$INSTALLATIONS" -gt "0" ]; then
    echo -e "${GREEN}✅ PASS${NC}: $INSTALLATIONS apps installed at org"
    ((PASS++))
else
    echo -e "${RED}❌ FAIL${NC}: No apps installed at org (install required)"
    ((FAIL++))
fi
echo

# Test 5: Secrets accessible
echo "Test 5/8: Org secrets visibility"
SECRETS=$(gh secret list -R "$FULL_REPO" 2>/dev/null | wc -l | tr -d ' ')
if [ "$SECRETS" -gt "0" ]; then
    echo -e "${GREEN}✅ PASS${NC}: $SECRETS secrets accessible"
    ((PASS++))
else
    echo -e "${YELLOW}⚠️  WARN${NC}: No secrets found (may need org-level creation)"
    ((FAIL++))
fi
echo

# Test 6: repository_dispatch works
echo "Test 6/8: repository_dispatch (org scope)"
DISPATCH_TEST=$(gh api "repos/$FULL_REPO/dispatches" -X POST --input - 2>&1 <<'JSON' || echo "FAILED"
{
  "event_type": "verification-test",
  "client_payload": {"test": true}
}
JSON
)

if [[ "$DISPATCH_TEST" == "" ]] || [[ "$DISPATCH_TEST" != *"FAILED"* ]]; then
    echo -e "${GREEN}✅ PASS${NC}: repository_dispatch successful"
    ((PASS++))
else
    echo -e "${RED}❌ FAIL${NC}: Dispatch failed"
    ((FAIL++))
fi
echo

# Test 7: Agents running
echo "Test 7/8: Autonomous agents"
AGENTS=$(ps aux | grep -E "pr_creator_jwt|dsm_audit_coordinator|gumroad_sale_listener" | grep -v grep | wc -l | tr -d ' ')
if [ "$AGENTS" -gt "0" ]; then
    echo -e "${GREEN}✅ PASS${NC}: $AGENTS/3 agents running"
    ((PASS++))
else
    echo -e "${YELLOW}⚠️  WARN${NC}: No agents running"
    ((FAIL++))
fi
echo

# Test 8: Framework files exist
echo "Test 8/8: AiDSM framework"
FRAMEWORK=0
[ -f "aican/security/guardrails.py" ] && ((FRAMEWORK++))
[ -f "aican/agents/jules_hypothesis_generator.py" ] && ((FRAMEWORK++))
[ -f "scripts/run_aidsm_experiment.py" ] && ((FRAMEWORK++))
[ -f ".github/workflows/nightly-evals.yml" ] && ((FRAMEWORK++))

if [ "$FRAMEWORK" -eq "4" ]; then
    echo -e "${GREEN}✅ PASS${NC}: AiDSM framework complete (4/4 components)"
    ((PASS++))
else
    echo -e "${YELLOW}⚠️  WARN${NC}: AiDSM framework incomplete ($FRAMEWORK/4)"
    ((FAIL++))
fi
echo

# Final Score
echo "════════════════════════════════════════════════════════"
echo "VERIFICATION RESULTS"
echo "════════════════════════════════════════════════════════"
echo
echo "Tests Passed: $PASS/$TOTAL"
echo "Tests Failed: $FAIL/$TOTAL"
echo

PERCENT=$((PASS * 100 / TOTAL))

if [ "$PASS" -eq "$TOTAL" ]; then
    echo -e "${GREEN}✅ ALL TESTS PASSED ($PERCENT%)${NC}"
    echo
    echo "🚀 System ready for autonomous operation!"
    echo
    echo "Execute experiments:"
    echo "   python scripts/run_aidsm_experiment.py --batch monetization --execute"
    echo
    exit 0
elif [ "$PASS" -ge "6" ]; then
    echo -e "${YELLOW}⚠️  MOSTLY READY ($PERCENT%)${NC}"
    echo
    echo "Fix remaining issues then re-run this script"
    exit 1
else
    echo -e "${RED}❌ SETUP INCOMPLETE ($PERCENT%)${NC}"
    echo
    echo "Complete manual steps from ORG_SETUP_CHECKLIST.md"
    exit 1
fi

