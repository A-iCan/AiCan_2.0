#!/usr/bin/env bash
# Anti-Abbreviation Guardrail - BSD GREP COMPATIBLE
# Per SOP v22.2.3 § 1.1.3 Communication Standards
# Enforces: Concise, Clear, Unambiguous, No Abbreviations

set -euo pipefail

HOOK_NAME="Anti-Abbreviation Guard"
PROMPT_FILE="${1:-/dev/stdin}"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔍 ${HOOK_NAME}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

VIOLATIONS=0
VIOLATION_LIST=""

# BSD grep compatible patterns (no \b word boundaries, use spaces/line anchors)
if grep -qiE "(^|[[:space:]])pls([[:space:]]|$)" "$PROMPT_FILE" 2>/dev/null; then
  VIOLATIONS=$((VIOLATIONS + 1))
  VIOLATION_LIST="${VIOLATION_LIST}\n  - 'pls' (use 'please')"
fi

if grep -qiE "(^|[[:space:]])thx([[:space:]]|$)" "$PROMPT_FILE" 2>/dev/null; then
  VIOLATIONS=$((VIOLATIONS + 1))
  VIOLATION_LIST="${VIOLATION_LIST}\n  - 'thx' (use 'thanks')"
fi

if grep -qiE "(^|[[:space:]])asap([[:space:]]|$)" "$PROMPT_FILE" 2>/dev/null; then
  VIOLATIONS=$((VIOLATIONS + 1))
  VIOLATION_LIST="${VIOLATION_LIST}\n  - 'asap' (use 'as soon as possible')"
fi

if grep -qiE "(^|[[:space:]])impl([[:space:]]|$)" "$PROMPT_FILE" 2>/dev/null; then
  VIOLATIONS=$((VIOLATIONS + 1))
  VIOLATION_LIST="${VIOLATION_LIST}\n  - 'impl' (use 'implement')"
fi

if grep -qE " w/ | w/o " "$PROMPT_FILE" 2>/dev/null; then
  VIOLATIONS=$((VIOLATIONS + 1))
  VIOLATION_LIST="${VIOLATION_LIST}\n  - 'w/' or 'w/o' (use 'with' or 'without')"
fi

if grep -qiE "(^|[[:space:]])tbd([[:space:]]|$)" "$PROMPT_FILE" 2>/dev/null; then
  VIOLATIONS=$((VIOLATIONS + 1))
  VIOLATION_LIST="${VIOLATION_LIST}\n  - 'tbd' (use 'to be determined')"
fi

# Vague terms
if grep -qiE "(^|[[:space:]])stuff([[:space:]]|$)" "$PROMPT_FILE" 2>/dev/null; then
  VIOLATIONS=$((VIOLATIONS + 1))
  VIOLATION_LIST="${VIOLATION_LIST}\n  - 'stuff' (be specific)"
fi

if [[ $VIOLATIONS -gt 0 ]]; then
  echo ""
  echo "❌ COMMUNICATION STANDARDS VIOLATION ($VIOLATIONS found)"
  echo ""
  echo "Per SOP v22.2.3 § 1.1.3:"
  echo "  ✅ Concise, Clear, Unambiguous, No Abbreviations"
  echo ""
  echo "Violations:${VIOLATION_LIST}"
  echo ""
  echo "Examples:"
  echo "  ❌ 'Pls impl auth ASAP'"
  echo "  ✅ 'Implement authentication as soon as possible'"
  echo ""
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo "🛑 BLOCKING EXECUTION"
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  exit 1
fi

echo "✅ COMMUNICATION STANDARDS COMPLIANT"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ ${HOOK_NAME} PASSED"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
exit 0
