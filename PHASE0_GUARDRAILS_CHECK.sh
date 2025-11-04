#!/bin/bash
# PHASE 0: Verify guardrails before coordination

echo "=============================================="
echo "PHASE 0: GUARDRAILS & ANTI-HALLUCINATION CHECK"
echo "=============================================="
echo ""

# Quality Gate 1: GitHub Authentication
echo "[1/3] Verifying GitHub authentication..."
if gh auth status 2>&1 | grep -q "Logged in"; then
    echo "✅ GitHub authenticated"
    gh auth status 2>&1 | head -3
else
    echo "❌ GitHub NOT authenticated"
    exit 1
fi
echo ""

# Quality Gate 2: Issue #216 Accessibility
echo "[2/3] Verifying Issue #216 accessibility..."
COMMENT_COUNT=$(gh api repos/teano-uTTu-9788/AiCan_2.0/issues/216/comments --paginate 2>/dev/null | jq '. | length' || echo "0")
if [ "$COMMENT_COUNT" -gt 0 ]; then
    echo "✅ Issue #216 accessible: $COMMENT_COUNT comments"
else
    echo "❌ Issue #216 NOT accessible"
    exit 1
fi
echo ""

# Quality Gate 3: message_bus.jsonl exists and has content
echo "[3/3] Verifying message_bus.jsonl..."
if [ -f "bus/message_bus.jsonl" ]; then
    LINE_COUNT=$(wc -l < bus/message_bus.jsonl)
    echo "✅ message_bus.jsonl exists: $LINE_COUNT lines"
else
    echo "❌ message_bus.jsonl NOT found"
    exit 1
fi
echo ""

echo "=============================================="
echo "✅ ALL GUARDRAILS PASSED"
echo "=============================================="
echo "Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo ""
