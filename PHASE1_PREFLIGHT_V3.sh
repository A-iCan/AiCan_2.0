#!/bin/bash
# PHASE 1: Preflight - Read SSOT with Evidence
# Must provide: timestamps, line counts, specific findings

set -euo pipefail

READ_TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "=========================================================="
echo "PHASE 1: PREFLIGHT - READ SSOT WITH EVIDENCE"
echo "=========================================================="
echo "Read Timestamp: $READ_TIMESTAMP"
echo ""

# 1. Read message_bus.jsonl (last 30 messages with evidence)
echo "[SOURCE 1] message_bus.jsonl (last 30 messages):"
echo "-----------------------------------------------------------"
BUS_TOTAL=$(wc -l < DevAge/bus/message_bus.jsonl | tr -d ' ')
echo "Total lines: $BUS_TOTAL"
echo ""
echo "Last 10 messages (from → type → correlation_id):"
tail -30 DevAge/bus/message_bus.jsonl | jq -r 'select(.from and .type) | "\(.ts // "no-ts") | \(.from) | \(.type) | \(.correlation_id // "no-corr")"' | tail -10
echo ""

# 2. Read GitHub Issue #216 (last 20 comments with evidence)
echo "[SOURCE 2] GitHub Issue #216 (last 20 comments):"
echo "-----------------------------------------------------------"
TOTAL_COMMENTS=$(gh api repos/teano-uTTu-9788/AiCan_2.0/issues/216/comments --paginate | jq '. | length')
echo "Total comments: $TOTAL_COMMENTS"
echo ""
echo "Last 10 comments (timestamp | author | preview):"
gh api repos/teano-uTTu-9788/AiCan_2.0/issues/216/comments --paginate | \
  jq -r '.[-10:] | .[] | "\(.created_at) | \(.user.login) | \(.body[0:60])"'
echo ""

# 3. Identify pending tasks for Cursor-IDE-Agent-1
echo "[ANALYSIS] Pending tasks for Cursor-IDE-Agent-1:"
echo "-----------------------------------------------------------"
PENDING_TASKS=$(gh api repos/teano-uTTu-9788/AiCan_2.0/issues/216/comments --paginate | \
  jq -r '.[-50:] | .[] | select(.body | contains("Cursor-IDE-Agent-1") or contains("Cursor 1") or contains("CU1")) | {created: .created_at, task: (.body | .[0:100])}' | \
  jq -r '"\(.created) | \(.task)"' | tail -5)

if [ -n "$PENDING_TASKS" ]; then
    echo "Recent mentions:"
    echo "$PENDING_TASKS"
else
    echo "No recent task mentions found"
fi
echo ""

# 4. Check P0 blocker status
echo "[ANALYSIS] P0 Blocker Status:"
echo "-----------------------------------------------------------"
BLOCKER_MENTIONS=$(gh api repos/teano-uTTu-9788/AiCan_2.0/issues/216/comments --paginate | \
  jq -r '.[-20:] | .[] | select(.body | contains("P0") or contains("BLOCKED") or contains("RESOLVED")) | {created: .created_at, preview: (.body | .[0:80])}' | \
  jq -r '"\(.created) | \(.preview)"' | tail -5)

if [ -n "$BLOCKER_MENTIONS" ]; then
    echo "Recent P0 activity:"
    echo "$BLOCKER_MENTIONS"
else
    echo "No recent P0 blocker mentions"
fi
echo ""

echo "=========================================================="
echo "✅ PREFLIGHT READ COMPLETE"
echo "=========================================================="
echo "Evidence collected:"
echo "  - Bus lines: $BUS_TOTAL"
echo "  - GitHub comments: $TOTAL_COMMENTS"
echo "  - Read timestamp: $READ_TIMESTAMP"
echo "  - Evidence age: 0 seconds (fresh)"
echo ""
