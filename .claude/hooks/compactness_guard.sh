#!/usr/bin/env bash
# Compactness Guard - Enforces Concise Communication
# Per SOP v22.2.3 § 1.1.3 Communication Standards
# Blocks: Overly verbose responses, unnecessary explanations

set -euo pipefail

HOOK_NAME="Compactness Guard"
PROMPT_FILE="${1:-/dev/stdin}"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔍 ${HOOK_NAME}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

WARNINGS=0
WARNING_LIST=""

# Check for verbose hedging phrases
if grep -qiE "it is worth noting|it should be noted|it is important to mention" "$PROMPT_FILE" 2>/dev/null; then
  WARNINGS=$((WARNINGS + 1))
  WARNING_LIST="${WARNING_LIST}\n  - Hedging phrases detected (remove filler)"
fi

# Check for excessive apologies
if grep -qiE "sorry for (the )?confusion|apologies for" "$PROMPT_FILE" 2>/dev/null; then
  WARNINGS=$((WARNINGS + 1))
  WARNING_LIST="${WARNING_LIST}\n  - Excessive apologies (be direct)"
fi

# Check for redundant confirmations
if grep -qiE "just to clarify|to be clear|to reiterate" "$PROMPT_FILE" 2>/dev/null; then
  WARNINGS=$((WARNINGS + 1))
  WARNING_LIST="${WARNING_LIST}\n  - Redundant confirmations (state once)"
fi

# Check for meta-commentary about the response
if grep -qiE "let me (try to )?explain|I will now|I am going to" "$PROMPT_FILE" 2>/dev/null; then
  WARNINGS=$((WARNINGS + 1))
  WARNING_LIST="${WARNING_LIST}\n  - Meta-commentary detected (just do it)"
fi

# Check for excessive context setting
CONTEXT_COUNT=$(grep -ciE "in order to|for the purpose of|with the goal of" "$PROMPT_FILE" 2>/dev/null || echo 0)
if [[ $CONTEXT_COUNT -gt 2 ]]; then
  WARNINGS=$((WARNINGS + 1))
  WARNING_LIST="${WARNING_LIST}\n  - Excessive context phrases ($CONTEXT_COUNT occurrences, limit 2)"
fi

if [[ $WARNINGS -gt 0 ]]; then
  echo ""
  echo "⚠️  COMPACTNESS WARNING ($WARNINGS issues detected)"
  echo ""
  echo "Per SOP v22.2.3 § 1.1.3:"
  echo "  ✅ Concise: Brief, direct, essential information only"
  echo ""
  echo "Issues:${WARNING_LIST}"
  echo ""
  echo "Examples:"
  echo "  ❌ 'Let me try to explain... It's worth noting that...'"
  echo "  ✅ 'The implementation uses X because Y.'"
  echo ""
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo "⚠️  WARNING - Suggest reducing verbosity"
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  # Warning only - exit 0 to allow gradual adoption
  exit 0
fi

echo "✅ COMPACTNESS COMPLIANT"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ ${HOOK_NAME} PASSED"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
exit 0
