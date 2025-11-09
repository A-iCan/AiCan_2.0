#!/usr/bin/env bash
# SOP v22 Repository Guard - Automated Governance Enforcement
# Version: 22.0
# Purpose: Enforce SOP v22 compliance at repository level
# Usage: ./sopv22_repo_guard.sh [--check|--enforce]

set -euo pipefail

OWNER="teano-uTTu-9788"
REPO="AiCan_2.0"
MODE="${1:---check}"

echo "════════════════════════════════════════════════════════"
echo "  SOP v22 Repository Guard"
echo "════════════════════════════════════════════════════════"
echo "Mode: $MODE"
echo "Repo: $OWNER/$REPO"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

check_failed=0

# Function to report check results
check_result() {
  local name="$1"
  local status="$2"
  local detail="$3"
  
  if [ "$status" = "PASS" ]; then
    echo -e "${GREEN}✅ $name${NC}"
    [ -n "$detail" ] && echo "   $detail"
  elif [ "$status" = "FAIL" ]; then
    echo -e "${RED}❌ $name${NC}"
    echo "   $detail"
    ((check_failed++))
  else
    echo -e "${YELLOW}⚠️  $name${NC}"
    echo "   $detail"
  fi
}

# 1. Branch Protection Check
echo "=== Branch Protection ==="
PROTECTION=$(gh api "repos/$OWNER/$REPO/branches/main/protection" 2>&1 || echo "NOT_PROTECTED")

if echo "$PROTECTION" | grep -q "required_status_checks"; then
  CHECKS=$(echo "$PROTECTION" | jq -r '.required_status_checks.checks[]?.context' 2>/dev/null | tr '\n' ',' || echo "none")
  check_result "Branch Protection" "PASS" "Required checks: ${CHECKS:-none}"
else
  check_result "Branch Protection" "FAIL" "Not configured. Run: gh api repos/$OWNER/$REPO/branches/main/protection -X PUT"
  
  if [ "$MODE" = "--enforce" ]; then
    echo "   Enforcing branch protection..."
    gh api "repos/$OWNER/$REPO/branches/main/protection" -X PUT -f required_status_checks[strict]=true \
      -f required_status_checks[contexts][]=ci \
      -f required_status_checks[contexts][]=code-quality \
      -f required_status_checks[contexts][]=scorecard \
      -f enforce_admins=true \
      -f required_pull_request_reviews[required_approving_review_count]=1 \
      -f required_conversation_resolution[enabled]=true \
      && check_result "Branch Protection Enforcement" "PASS" "Applied" || check_result "Branch Protection Enforcement" "FAIL" "Failed"
  fi
fi

# 2. Merge Methods Check
echo ""
echo "=== Merge Methods ==="
REPO_INFO=$(gh api "repos/$OWNER/$REPO")
SQUASH=$(echo "$REPO_INFO" | jq -r '.allow_squash_merge')
MERGE=$(echo "$REPO_INFO" | jq -r '.allow_merge_commit')
REBASE=$(echo "$REPO_INFO" | jq -r '.allow_rebase_merge')

if [ "$SQUASH" = "true" ] && [ "$MERGE" = "false" ] && [ "$REBASE" = "false" ]; then
  check_result "Merge Methods" "PASS" "Squash-only enabled"
else
  check_result "Merge Methods" "FAIL" "Expected: squash-only. Current: squash=$SQUASH merge=$MERGE rebase=$REBASE"
  
  if [ "$MODE" = "--enforce" ]; then
    echo "   Enforcing squash-only..."
    gh api "repos/$OWNER/$REPO" -X PATCH \
      -f allow_squash_merge=true \
      -f allow_merge_commit=false \
      -f allow_rebase_merge=false \
      && check_result "Merge Method Enforcement" "PASS" "Applied" || check_result "Merge Method Enforcement" "FAIL" "Failed"
  fi
fi

# 3. Auto-Merge & Auto-Delete Check
echo ""
echo "=== Auto-Merge & Auto-Delete ==="
AUTO_MERGE=$(echo "$REPO_INFO" | jq -r '.allow_auto_merge')
AUTO_DELETE=$(echo "$REPO_INFO" | jq -r '.delete_branch_on_merge')

if [ "$AUTO_MERGE" = "true" ] && [ "$AUTO_DELETE" = "true" ]; then
  check_result "Auto-Merge & Auto-Delete" "PASS" "Both enabled"
else
  check_result "Auto-Merge & Auto-Delete" "FAIL" "Expected: both true. Current: auto-merge=$AUTO_MERGE auto-delete=$AUTO_DELETE"
  
  if [ "$MODE" = "--enforce" ]; then
    echo "   Enforcing auto-merge & auto-delete..."
    gh api "repos/$OWNER/$REPO" -X PATCH \
      -f allow_auto_merge=true \
      -f delete_branch_on_merge=true \
      && check_result "Auto-Merge Enforcement" "PASS" "Applied" || check_result "Auto-Merge Enforcement" "FAIL" "Failed"
  fi
fi

# 4. Actions Permissions Check
echo ""
echo "=== GitHub Actions Permissions ==="
ACTIONS_PERMS=$(gh api "repos/$OWNER/$REPO/actions/permissions" 2>&1 || echo "ERROR")

if echo "$ACTIONS_PERMS" | grep -q "enabled"; then
  DEFAULT_PERMS=$(echo "$ACTIONS_PERMS" | jq -r '.default_workflow_permissions // "unknown"')
  CAN_APPROVE=$(echo "$ACTIONS_PERMS" | jq -r '.can_approve_pull_request_reviews // false')
  
  if [ "$DEFAULT_PERMS" = "write" ] && [ "$CAN_APPROVE" = "true" ]; then
    check_result "Actions Permissions" "PASS" "Write + can approve PRs"
  else
    check_result "Actions Permissions" "FAIL" "Expected: write + can approve. Current: $DEFAULT_PERMS, approve=$CAN_APPROVE"
  fi
else
  check_result "Actions Permissions" "FAIL" "Unable to check: $ACTIONS_PERMS"
fi

# 5. Required Secrets Check
echo ""
echo "=== Required Secrets ==="
SECRETS=$(gh secret list --repo "$OWNER/$REPO" 2>&1 || echo "ERROR")

REQUIRED_SECRETS=("RELAY_HMAC_SECRET" "VERCEL_TOKEN" "SERVICE_JWT_PUBLIC_KEY")
MISSING_SECRETS=()

for secret in "${REQUIRED_SECRETS[@]}"; do
  if echo "$SECRETS" | grep -q "^$secret"; then
    check_result "Secret: $secret" "PASS" "Configured"
  else
    check_result "Secret: $secret" "FAIL" "Missing"
    MISSING_SECRETS+=("$secret")
  fi
done

if [ ${#MISSING_SECRETS[@]} -gt 0 ]; then
  echo ""
  echo "To add missing secrets:"
  for secret in "${MISSING_SECRETS[@]}"; do
    echo "  gh secret set $secret --repo $OWNER/$REPO"
  done
fi

# 6. Workflow Location Check
echo ""
echo "=== Workflow Location (Root .github/workflows/) ==="
ROOT_WORKFLOWS=$(gh api "repos/$OWNER/$REPO/contents/.github/workflows" 2>&1 | jq -r '.[].name' 2>/dev/null | wc -l || echo "0")
DEVAGE_WORKFLOWS=$(gh api "repos/$OWNER/$REPO/contents/DevAge/.github/workflows" 2>&1 | jq -r '.[].name' 2>/dev/null | wc -l || echo "0")

if [ "$ROOT_WORKFLOWS" -gt 0 ]; then
  check_result "Root Workflows" "PASS" "$ROOT_WORKFLOWS workflows in .github/workflows/"
else
  check_result "Root Workflows" "FAIL" "No workflows found at root .github/workflows/"
fi

if [ "$DEVAGE_WORKFLOWS" -gt 0 ]; then
  check_result "DevAge Workflows" "WARN" "$DEVAGE_WORKFLOWS workflows in DevAge/.github/workflows/ (GitHub Actions won't discover these)"
fi

# 7. SOP v22 Conformance Workflow Check
echo ""
echo "=== SOP v22 Conformance Workflow ==="
if gh api "repos/$OWNER/$REPO/contents/.github/workflows/sop-v22-conformance.yml" >/dev/null 2>&1; then
  check_result "SOP v22 Conformance Workflow" "PASS" "Present at .github/workflows/sop-v22-conformance.yml"
else
  check_result "SOP v22 Conformance Workflow" "WARN" "Not found. SOP v22 enforcement not yet active."
fi

# 8. Bus Schema Check
echo ""
echo "=== Bus Schema (SOP v14) ==="
if [ -f "DevAge/bus/tools/bus_post.py" ]; then
  check_result "Bus Post Tool" "PASS" "DevAge/bus/tools/bus_post.py exists"
else
  check_result "Bus Post Tool" "FAIL" "DevAge/bus/tools/bus_post.py not found"
fi

if [ -f "DevAge/SOP_v14_BUS_SCHEMA.md" ]; then
  check_result "Bus Schema Doc" "PASS" "DevAge/SOP_v14_BUS_SCHEMA.md exists"
else
  check_result "Bus Schema Doc" "WARN" "DevAge/SOP_v14_BUS_SCHEMA.md not found"
fi

# 9. Outcome Locks Check
echo ""
echo "=== Outcome Locks ===" 
if [ -d "DevAge/outcome_locks" ]; then
  LOCK_COUNT=$(find DevAge/outcome_locks -name "*.json" -type f | wc -l)
  check_result "Outcome Locks Directory" "PASS" "$LOCK_COUNT outcome locks present"
else
  check_result "Outcome Locks Directory" "FAIL" "DevAge/outcome_locks directory not found"
fi

# 10. CODEOWNERS Check
echo ""
echo "=== CODEOWNERS ==="
if [ -f ".github/CODEOWNERS" ] || [ -f "CODEOWNERS" ]; then
  check_result "CODEOWNERS File" "PASS" "Present"
else
  check_result "CODEOWNERS File" "WARN" "Not found. Consider adding for code ownership."
fi

# Summary
echo ""
echo "════════════════════════════════════════════════════════"
echo "  Summary"
echo "════════════════════════════════════════════════════════"

if [ $check_failed -eq 0 ]; then
  echo -e "${GREEN}✅ All critical checks passed${NC}"
  exit 0
else
  echo -e "${RED}❌ $check_failed check(s) failed${NC}"
  echo ""
  echo "To enforce fixes automatically:"
  echo "  $0 --enforce"
  exit 1
fi

