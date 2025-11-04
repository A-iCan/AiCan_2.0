#!/bin/bash
# PHASE 1: Read SSOT with evidence

echo "=============================================="
echo "PHASE 1: PREFLIGHT - READ SSOT WITH EVIDENCE"
echo "=============================================="
echo ""
TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)
echo "Read Timestamp: $TIMESTAMP"
echo ""

# Read message_bus.jsonl (last 20 messages)
echo "[1/3] Reading message_bus.jsonl (last 20)..."
tail -20 bus/message_bus.jsonl | jq -r 'select(.from and .type) | "\(.ts // "no-ts") | \(.from) | \(.type) | \(.correlation_id // "no-corr")"' | tail -10 || echo "No valid messages"
echo ""

# Read GitHub Issue #216 (last 10 comments)
echo "[2/3] Reading GitHub Issue #216 (last 10 comments)..."
gh api repos/teano-uTTu-9788/AiCan_2.0/issues/216/comments --paginate 2>/dev/null | \
  jq -r '.[-10:] | .[] | "\(.created_at) | \(.user.login) | \(.body[0:80])"' | tail -10
echo ""

# Identify pending tasks for CU1
echo "[3/3] Identifying pending CU1 tasks..."
gh api repos/teano-uTTu-9788/AiCan_2.0/issues/216/comments --paginate 2>/dev/null | \
  jq -r '.[-50:] | .[] | select(.body | contains("CU1") or contains("Cursor")) | {created: .created_at, user: .user.login, task: (.body | .[0:150])}' | \
  jq -r '"\(.created) | \(.user) | \(.task)"' | tail -5
echo ""

echo "=============================================="
echo "✅ PREFLIGHT READ COMPLETE"
echo "=============================================="
