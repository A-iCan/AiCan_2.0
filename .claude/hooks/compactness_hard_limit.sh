#!/usr/bin/env bash
# Compactness Hard Limit - Enforces Line Count Ceiling for Claude Code Sessions
# Per SOP v22.2.3 § 1.1.3 & User Request: Reduce Kitty auto-compact
# BLOCKS messages exceeding thresholds (hard enforcement, not warnings)

set -euo pipefail

HOOK_NAME="Compactness Hard Limit"
PROMPT_FILE="${1:-/dev/stdin}"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔐 ${HOOK_NAME}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Configuration
MAX_LINES_FOR_KEYPOINT=15      # Messages with [KEYPOINT] can be up to 15 lines
MAX_LINES_ABSOLUTE=25          # Any message can never exceed 25 lines
MAX_CODE_SNIPPETS=2            # Max 2 code blocks (```...```)

# Get line count
LINE_COUNT=$(wc -l < "$PROMPT_FILE")
echo "Line count: $LINE_COUNT lines"

VIOLATIONS=0
VIOLATION_LIST=""

# Check for [KEYPOINT] format
HAS_KEYPOINT=$(grep -c "\[KEYPOINT\]" "$PROMPT_FILE" 2>/dev/null || echo 0)
echo "Has [KEYPOINT] tag: $HAS_KEYPOINT"

# Rule 1: Absolute line limit
if [[ $LINE_COUNT -gt $MAX_LINES_ABSOLUTE ]]; then
  VIOLATIONS=$((VIOLATIONS + 1))
  VIOLATION_LIST="${VIOLATION_LIST}\n  ❌ HARD BLOCK: Message too long ($LINE_COUNT lines, max $MAX_LINES_ABSOLUTE)"
fi

# Rule 2: [KEYPOINT] messages should be under 15 lines
if [[ $HAS_KEYPOINT -gt 0 ]] && [[ $LINE_COUNT -gt $MAX_LINES_FOR_KEYPOINT ]]; then
  VIOLATIONS=$((VIOLATIONS + 1))
  VIOLATION_LIST="${VIOLATION_LIST}\n  ⚠️  [KEYPOINT] messages should be ≤$MAX_LINES_FOR_KEYPOINT lines (this: $LINE_COUNT)"
fi

# Rule 3: Code snippet limit
CODE_SNIPPETS=$(grep -c "^\`\`\`" "$PROMPT_FILE" 2>/dev/null || echo 0)
CODE_SNIPPETS=$((CODE_SNIPPETS / 2))  # Count pairs (opening + closing)
if [[ $CODE_SNIPPETS -gt $MAX_CODE_SNIPPETS ]]; then
  VIOLATIONS=$((VIOLATIONS + 1))
  VIOLATION_LIST="${VIOLATION_LIST}\n  ⚠️  Too many code snippets ($CODE_SNIPPETS, max $MAX_CODE_SNIPPETS)"
fi

# Rule 4: Detect implementation details (code/detailed technical discussion)
IMPL_PATTERNS=$(grep -ciE "function|method|class|def |let |const |var |import |require\(|interface|async|await" "$PROMPT_FILE" 2>/dev/null || echo 0)
if [[ $IMPL_PATTERNS -gt 5 ]]; then
  echo "Implementation details detected ($IMPL_PATTERNS patterns)"
  # Don't block, just warn
  VIOLATIONS=$((VIOLATIONS + 1))
  VIOLATION_LIST="${VIOLATION_LIST}\n  ⚠️  Heavy implementation details detected (consider moving to Team Bus)"
fi

# Rule 5: Detect excessive explanation
EXPLANATION_PHRASES=$(grep -ciE "let me explain|i will now|first, let|here's the|in order to understand|the reason is|the explanation is" "$PROMPT_FILE" 2>/dev/null || echo 0)
if [[ $EXPLANATION_PHRASES -gt 3 ]]; then
  VIOLATIONS=$((VIOLATIONS + 1))
  VIOLATION_LIST="${VIOLATION_LIST}\n  ⚠️  Excessive explanation phrases ($EXPLANATION_PHRASES, keep concise)"
fi

if [[ $VIOLATIONS -gt 0 ]]; then
  echo ""
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo "🚫 COMPACTNESS VIOLATION ($VIOLATIONS issues)"
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo ""
  echo "Per SOP v22.2.3 § 1.1.3 - Claude Code Session Standards:"
  echo ""
  echo "Issues:${VIOLATION_LIST}"
  echo ""
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo ""
  echo "✅ COMPLIANT MESSAGE:"
  echo "  - Max 25 lines absolute"
  echo "  - Use [KEYPOINT] + ≤15 lines for key findings"
  echo "  - Move code to Team Bus, link from here"
  echo "  - One main idea per message"
  echo "  - Avoid hedging, just state facts"
  echo ""
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

  # Check if this is a HARD BLOCK (absolute limits exceeded)
  if grep -q "HARD BLOCK" <<< "$VIOLATION_LIST"; then
    echo "🚫 HARD BLOCK - Message rejected (exceeds absolute limits)"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    exit 1  # BLOCK
  else
    echo "⚠️  WARNING - Violations detected, but allowing override"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    exit 0  # WARN but allow
  fi
fi

echo ""
echo "✅ COMPACTNESS COMPLIANT ($LINE_COUNT lines)"
if [[ $HAS_KEYPOINT -gt 0 ]]; then
  echo "✅ [KEYPOINT] format detected"
fi
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
exit 0
