#!/usr/bin/env bash
# Bus auto-rotation: BID (twice daily) at 0600 and 1800
# Filter to Core agents + Core subagents only
# Per user requirement: 2025-11-02 (BID rotation requirement)
# UPDATED: 2025-11-02 - Environment-aware path detection + BID schedule

set -euo pipefail

# Source shared bus path detection
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/bus_path.sh"

# Archive directory relative to bus file
ARCHIVE_DIR="$(dirname "$BUS_FILE")/archive"
KEEP_LAST_N=30

# Core agents + Core subagents (allowed on message_bus.jsonl)
# Per SOP v22.2: Core Agents are CD, CC, CU, CG, GG, GH, Tu
# Core Subagents: TAA1st, TAA1sc, TAA1co
CORE_AGENTS=(
  "CD" "CC" "CU" "CG" "GG" "GH" "Tu"
  "TAA1st" "TAA1sc" "TAA1co"
)

echo "======================================"
echo "  Bus Rotation - BID (0600/1800)"
echo "======================================"
echo "Rotation Time: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "Bus File: $BUS_FILE"
echo ""

# Create archive directory
mkdir -p "$ARCHIVE_DIR"

if [ ! -f "$BUS_FILE" ]; then
  echo "⚠️ Bus file not found: $BUS_FILE"
  exit 1
fi

# Get current size for logging
SIZE_MB=$(du -m "$BUS_FILE" | cut -f1)
LINE_COUNT=$(wc -l < "$BUS_FILE")

TIMESTAMP=$(date -u +%Y%m%d_%H%M%S)
ARCHIVE_FILE="$ARCHIVE_DIR/message_bus_${TIMESTAMP}.jsonl.gz"
TEMP_NEW_BUS=$(mktemp)

echo "🔄 Rotating bus (BID: twice daily at 0600/1800 UTC)"
echo "   Current size: ${SIZE_MB}MB"
echo "   Current lines: ${LINE_COUNT}"
echo "   Core agents filter: ${#CORE_AGENTS[@]} agents"
echo ""

# Filter: Keep only Core agents + Core subagents
echo "Filtering to Core agents only..."
jq -c --argjson cores "$(printf '%s\n' "${CORE_AGENTS[@]}" | jq -R . | jq -s .)" \
  'select(.from as $f | $cores | index($f))' \
  "$BUS_FILE" > "$TEMP_NEW_BUS" || {
    echo "❌ ERROR: Failed to filter bus"
    rm -f "$TEMP_NEW_BUS"
    exit 2
  }

NEW_LINES=$(wc -l < "$TEMP_NEW_BUS")
FILTERED_OUT=$((LINE_COUNT - NEW_LINES))

echo "Filtered results:"
echo "   Kept: $NEW_LINES lines"
echo "   Removed: $FILTERED_OUT lines"
echo ""

# Archive old bus (compressed)
echo "Archiving old bus..."
gzip -c "$BUS_FILE" > "$ARCHIVE_FILE"
echo "✅ Archived to: $ARCHIVE_FILE"

# Replace with filtered bus (atomic)
mv -f "$TEMP_NEW_BUS" "$BUS_FILE"
echo "✅ Rotated bus: $NEW_LINES lines (Core agents only)"

# Cleanup old archives (keep last N)
ARCHIVED_COUNT=$(ls -1 "$ARCHIVE_DIR"/message_bus_*.jsonl.gz 2>/dev/null | wc -l)
if [ "$ARCHIVED_COUNT" -gt "$KEEP_LAST_N" ]; then
  echo "Cleaning old archives (keeping last $KEEP_LAST_N)..."
  ls -t "$ARCHIVE_DIR"/message_bus_*.jsonl.gz 2>/dev/null | tail -n +$((KEEP_LAST_N + 1)) | xargs -I {} rm -f {} 2>/dev/null || true
fi

# Calculate new size
NEW_SIZE_MB=$(du -m "$BUS_FILE" | cut -f1)
SIZE_REDUCTION=$((SIZE_MB - NEW_SIZE_MB))

echo ""
echo "======================================"
echo "  Rotation Complete"
echo "======================================"
echo "Before: ${SIZE_MB}MB, ${LINE_COUNT} lines"
echo "After:  ${NEW_SIZE_MB}MB, ${NEW_LINES} lines"
echo "Saved:  ${SIZE_REDUCTION}MB, ${FILTERED_OUT} lines"
echo ""

# Post rotation notice to bus
cat >> "$BUS_FILE" <<JSON
{"from":"CU","to":"ALL","type":"STATUS","priority":"P3","sop":"v22.2","stream":"infrastructure","ts":"$(date -u +%Y-%m-%dT%H:%M:%SZ)","correlation_id":"cu-bus-rotate-bid-$(date +%s)","payload":{"event":"bus_rotated_bid","schedule":"BID (0600/1800 UTC)","old_lines":$LINE_COUNT,"new_lines":$NEW_LINES,"old_size_mb":$SIZE_MB,"new_size_mb":$NEW_SIZE_MB,"filtered_out":$FILTERED_OUT,"archive":"$ARCHIVE_FILE","filter":"Core agents + Core subagents only","core_agents":$(printf '%s\n' "${CORE_AGENTS[@]}" | jq -R . | jq -s .)}}
JSON

echo "✅ Posted rotation notice to bus"
echo "✅ Bus rotation complete (BID schedule)"
