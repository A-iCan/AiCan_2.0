#!/usr/bin/env bash
# ASOD Orchestration Guard - BSD GREP COMPATIBLE
# Per SOP v22.2.3 § 1.1.4 Enforcement
# Enforces: CC orchestrates, field agents execute
# Blocks: Direct git operations, file writes by CC

set -euo pipefail

HOOK_NAME="ASOD Orchestration Guard"
PROMPT_FILE="${1:-/dev/stdin}"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔍 ${HOOK_NAME}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

VIOLATIONS=0
VIOLATION_LIST=""

# Check for CC attempting direct execution (should delegate instead)
# CC should orchestrate only, not execute git/file operations directly

# Check for direct git operations by CC (orchestrator)
if grep -qiE "cc.*(git (add|commit|push)|write.*file|edit.*file)" "$PROMPT_FILE" 2>/dev/null; then
  # Allow if it's a delegation command (CC → CC2 format)
  if ! grep -qE "CC.*→.*(CC2|CU|CD|CG|GG)" "$PROMPT_FILE" 2>/dev/null; then
    VIOLATIONS=$((VIOLATIONS + 1))
    VIOLATION_LIST="${VIOLATION_LIST}\n  - CC attempting direct execution (should delegate to field agent)"
  fi
fi

# Check for orchestrator doing field agent work
if grep -qiE "(^|[[:space:]])I will (git|write|edit|create)" "$PROMPT_FILE" 2>/dev/null; then
  if ! grep -qE "delegate|CC.*→" "$PROMPT_FILE" 2>/dev/null; then
    VIOLATIONS=$((VIOLATIONS + 1))
    VIOLATION_LIST="${VIOLATION_LIST}\n  - Orchestrator claiming to execute (should delegate)"
  fi
fi

if [[ $VIOLATIONS -gt 0 ]]; then
  echo ""
  echo "❌ ASOD PROTOCOL VIOLATION ($VIOLATIONS found)"
  echo ""
  echo "Per SOP v22.2.3 § 1.1.1 ASOD Protocol:"
  echo "  CC orchestrates. Field agents (CC2, CU, CD, CG, GG) execute."
  echo ""
  echo "Violations:${VIOLATION_LIST}"
  echo ""
  echo "Examples:"
  echo "  ❌ CC: 'I will git commit the changes'"
  echo "  ✅ CC → CC2: 'Please commit the guardrail files'"
  echo ""
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo "⚠️  WARNING - ASOD violation detected"
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  # Warning only for gradual adoption
  exit 0
fi

echo "✅ ASOD PROTOCOL COMPLIANT"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ ${HOOK_NAME} PASSED"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
exit 0
