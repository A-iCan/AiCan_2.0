#!/bin/bash

################################################################################
# Precondition Guards for Agent Operations
#
# Usage: source guard-preconditions.sh
#        guard_repo_identity
#        guard_working_directory
#        guard_branch_exists "main"
#        guard_ci_passing "2051"
#
# All guards ABORT (exit 1) on failure. Use in scripts like:
#   guard_repo_identity || exit 1
################################################################################

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

################################################################################
# Guard 1: Repository Identity
################################################################################
guard_repo_identity() {
  local EXPECTED_REPO="https://github.com/A-iCan/AiCan_2.0.git"
  local ACTUAL_REPO

  ACTUAL_REPO=$(git remote get-url origin 2>/dev/null || echo "")

  if [ "$ACTUAL_REPO" != "$EXPECTED_REPO" ]; then
    echo -e "${RED}❌ ABORT: Repository Identity Guard Failed${NC}"
    echo "   Expected: $EXPECTED_REPO"
    echo "   Actual:   $ACTUAL_REPO"
    return 1
  fi

  echo -e "${GREEN}✅ Guard 1 (Repository Identity): PASS${NC}"
  return 0
}

################################################################################
# Guard 2: Working Directory Match
################################################################################
guard_working_directory() {
  local CURRENT_DIR
  CURRENT_DIR=$(pwd)

  if ! echo "$CURRENT_DIR" | grep -q "AiCan_2.0"; then
    echo -e "${RED}❌ ABORT: Working Directory Guard Failed${NC}"
    echo "   Current:  $CURRENT_DIR"
    echo "   Required: <path>/AiCan_2.0"
    return 1
  fi

  echo -e "${GREEN}✅ Guard 2 (Working Directory): PASS${NC}"
  return 0
}

################################################################################
# Guard 3: Branch Existence
################################################################################
guard_branch_exists() {
  local BRANCH_NAME="${1:?Branch name required}"

  if ! git rev-parse --verify "$BRANCH_NAME" >/dev/null 2>&1; then
    echo -e "${RED}❌ ABORT: Branch Existence Guard Failed${NC}"
    echo "   Branch does not exist: $BRANCH_NAME"
    echo ""
    echo "   Available local branches:"
    git branch | sed 's/^/     /' || true
    return 1
  fi

  echo -e "${GREEN}✅ Guard 3 (Branch Exists): PASS ($BRANCH_NAME)${NC}"
  return 0
}

################################################################################
# Guard 4: CI Pipeline Status
################################################################################
guard_ci_passing() {
  local PR_NUMBER="${1:?PR number required}"

  # Check if all required checks pass
  if ! gh pr checks "$PR_NUMBER" --required >/dev/null 2>&1; then
    echo -e "${RED}❌ ABORT: CI Pipeline Guard Failed${NC}"
    echo "   PR #$PR_NUMBER has failing required checks"
    echo ""
    echo "   Check details:"
    gh pr checks "$PR_NUMBER" | sed 's/^/     /' || true
    return 1
  fi

  echo -e "${GREEN}✅ Guard 4 (CI Pipeline): PASS (PR #$PR_NUMBER)${NC}"
  return 0
}

################################################################################
# Guard 5: Idempotency Key Presence
################################################################################
guard_idempotency_key() {
  local IDEMPOTENCY_KEY="${1:?Idempotency key required}"

  if [ -z "$IDEMPOTENCY_KEY" ]; then
    echo -e "${RED}❌ ABORT: Idempotency Key Guard Failed${NC}"
    echo "   DIRECTIVE missing idempotency_key"
    echo "   Format: [operation]-[timestamp]-[hash]"
    return 1
  fi

  # Basic format check: should contain hyphens and alphanumerics
  if ! echo "$IDEMPOTENCY_KEY" | grep -qE '^[a-z0-9-]+$'; then
    echo -e "${RED}❌ ABORT: Idempotency Key Guard Failed${NC}"
    echo "   Invalid format: $IDEMPOTENCY_KEY"
    echo "   Format: [a-z0-9-]+ (lowercase alphanumeric and hyphens)"
    return 1
  fi

  echo -e "${GREEN}✅ Guard 5 (Idempotency Key): PASS${NC}"
  return 0
}

################################################################################
# Guard 6: Message Schema Validation (requires Python + schema.ts)
################################################################################
guard_bus_schema() {
  local MESSAGE_JSON="${1:?JSON message required}"
  local VALIDATOR_SCRIPT="DevAge/eval/validators/orchestrator-validator.py"

  if [ ! -f "$VALIDATOR_SCRIPT" ]; then
    echo -e "${YELLOW}⚠️  Guard 6 (Bus Schema): SKIPPED (validator not found)${NC}"
    return 0
  fi

  # Create temp file with message
  local TEMP_MSG
  TEMP_MSG=$(mktemp)
  trap "rm -f $TEMP_MSG" EXIT

  echo "$MESSAGE_JSON" > "$TEMP_MSG"

  # Validate using Python validator
  if ! python3 << 'PYEOF' "$TEMP_MSG"
import json
import sys
sys.path.insert(0, 'src')

msg_file = sys.argv[1]
with open(msg_file) as f:
    msg = json.load(f)

# Basic schema checks
required = {'schema', 'role', 'kind', 'priority', 'correlation_id', 'from', 'to', 'timestamp', 'summary'}
if not required.issubset(set(msg.keys())):
    missing = required - set(msg.keys())
    print(f"Missing fields: {missing}", file=sys.stderr)
    sys.exit(1)

if msg.get('schema') != 'v3':
    print(f"Wrong schema version: {msg.get('schema')}", file=sys.stderr)
    sys.exit(1)

print("valid")
PYEOF
  then
    echo -e "${RED}❌ ABORT: Bus Schema Guard Failed${NC}"
    echo "   Message does not conform to Bus v3 schema"
    return 1
  fi

  echo -e "${GREEN}✅ Guard 6 (Bus Schema): PASS${NC}"
  return 0
}

################################################################################
# Guard 7: Evidence Requirement (P0/P1 STATUS)
################################################################################
guard_evidence_requirement() {
  local PRIORITY="${1:?Priority required}"
  local POINTERS_COUNT="${2:-0}"
  local HAS_DETAILS="${3:-false}"

  if [ "$PRIORITY" = "P0" ] || [ "$PRIORITY" = "P1" ]; then
    if [ "$POINTERS_COUNT" -eq 0 ] && [ "$HAS_DETAILS" = "false" ]; then
      echo -e "${RED}❌ ABORT: Evidence Requirement Guard Failed${NC}"
      echo "   P0/P1 STATUS must have pointers or details"
      echo "   Priority: $PRIORITY"
      echo "   Pointers: $POINTERS_COUNT"
      echo "   Details:  $HAS_DETAILS"
      return 1
    fi
  fi

  echo -e "${GREEN}✅ Guard 7 (Evidence Requirement): PASS${NC}"
  return 0
}

################################################################################
# Guard 8: Precondition Chain Validation
################################################################################
guard_preconditions() {
  local -a PRECONDITIONS=("$@")
  local FAILED=0

  if [ ${#PRECONDITIONS[@]} -eq 0 ]; then
    echo -e "${GREEN}✅ Guard 8 (Precondition Chain): PASS (no preconditions)${NC}"
    return 0
  fi

  for i in "${!PRECONDITIONS[@]}"; do
    local PRECOND="${PRECONDITIONS[$i]}"
    echo "   Checking precondition $((i+1)): $PRECOND"

    if ! eval "$PRECOND" >/dev/null 2>&1; then
      echo -e "      ${RED}❌ FAILED${NC}"
      FAILED=$((FAILED + 1))
    else
      echo -e "      ${GREEN}✅ PASSED${NC}"
    fi
  done

  if [ $FAILED -gt 0 ]; then
    echo -e "${RED}❌ ABORT: Precondition Chain Guard Failed${NC}"
    echo "   $FAILED of ${#PRECONDITIONS[@]} preconditions failed"
    return 1
  fi

  echo -e "${GREEN}✅ Guard 8 (Precondition Chain): PASS${NC}"
  return 0
}

################################################################################
# Combined Guard Check
################################################################################
guard_all() {
  echo "Running all precondition guards..."
  echo ""

  local FAILED=0

  guard_repo_identity || FAILED=$((FAILED + 1))
  guard_working_directory || FAILED=$((FAILED + 1))

  if [ $FAILED -eq 0 ]; then
    echo ""
    echo -e "${GREEN}✅ All precondition guards passed${NC}"
    return 0
  else
    echo ""
    echo -e "${RED}❌ $FAILED guard(s) failed${NC}"
    return 1
  fi
}

################################################################################
# Main
################################################################################
if [ "${BASH_SOURCE[0]}" = "${0}" ]; then
  # Script was executed directly
  guard_all
fi
