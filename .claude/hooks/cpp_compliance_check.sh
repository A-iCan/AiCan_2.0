#!/usr/bin/env bash
# CPP Compliance Check - BSD GREP COMPATIBLE
# Per SOP v22.2.3 § 1.1.5 Coordination Pattern Protocol
# Enforces: 5-phase coordination (READ → ACK → EXECUTE → STATUS → COORDINATE)

set -euo pipefail

HOOK_NAME="CPP Compliance Check"
PROMPT_FILE="${1:-/dev/stdin}"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔍 ${HOOK_NAME}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Check for CPP phase markers
HAS_READ=0
HAS_ACK=0
HAS_EXECUTE=0
HAS_STATUS=0
HAS_COORDINATE=0

grep -qiE "read.*bus|bus.*read" "$PROMPT_FILE" 2>/dev/null && HAS_READ=1
grep -qiE "acknowledge|ack" "$PROMPT_FILE" 2>/dev/null && HAS_ACK=1
grep -qiE "execute" "$PROMPT_FILE" 2>/dev/null && HAS_EXECUTE=1
grep -qiE "status|complete" "$PROMPT_FILE" 2>/dev/null && HAS_STATUS=1
grep -qiE "coordinate" "$PROMPT_FILE" 2>/dev/null && HAS_COORDINATE=1

# For coordination messages, check CPP phases
if grep -qiE "coordination|directive|team bus|issue.*216" "$PROMPT_FILE" 2>/dev/null; then
  TOTAL_PHASES=$((HAS_READ + HAS_ACK + HAS_EXECUTE + HAS_STATUS + HAS_COORDINATE))

  if [[ $TOTAL_PHASES -lt 3 ]]; then
    echo ""
    echo "⚠️  CPP INCOMPLETE ($TOTAL_PHASES/5 phases detected)"
    echo ""
    echo "Per SOP v22.2.3 § 1.1.5: Coordination Pattern Protocol"
    echo ""
    echo "  Phase 1 (READ): $([ $HAS_READ -eq 1 ] && echo '✅' || echo '❌')"
    echo "  Phase 2 (ACK): $([ $HAS_ACK -eq 1 ] && echo '✅' || echo '❌')"
    echo "  Phase 3 (EXECUTE): $([ $HAS_EXECUTE -eq 1 ] && echo '✅' || echo '❌')"
    echo "  Phase 4 (STATUS): $([ $HAS_STATUS -eq 1 ] && echo '✅' || echo '❌')"
    echo "  Phase 5 (COORDINATE): $([ $HAS_COORDINATE -eq 1 ] && echo '✅' || echo '❌')"
    echo ""
    echo "⚠️  Warning only - allowing gradual adoption"
    echo ""
  else
    echo "✅ CPP phases detected: $TOTAL_PHASES/5"
  fi
else
  echo "✅ No coordination message (CPP not required)"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ ${HOOK_NAME} PASSED"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
exit 0
