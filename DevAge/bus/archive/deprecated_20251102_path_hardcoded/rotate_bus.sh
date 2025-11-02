#!/usr/bin/env bash
# Bus auto-rotation: Daily at midnight, filter to Core agents + Core subagents only
# Per user requirement: 2025-10-28
# CD uses tail -20 so size doesn't matter, just rotate daily

set -euo pipefail

BUS_FILE="/Users/nguythe/DevAge/bus/message_bus.jsonl"
ARCHIVE_DIR="/Users/nguythe/DevAge/bus/archive"
KEEP_LAST_N=30

# Core agents + Core subagents (allowed on message_bus.jsonl)
CORE_AGENTS=(
  "CD" "CC" "CU" "CG" "GG" "GH" "Tu"
  "TAA1st" "TAA1sc" "TAA1co"
)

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

echo "🔄 Rotating bus (daily rotation at midnight)"
echo "   Current: ${SIZE_MB}MB, ${LINE_COUNT} lines"

# Filter: Keep only Core agents + Core subagents
jq -c --argjson cores "$(printf '%s\n' "${CORE_AGENTS[@]}" | jq -R . | jq -s .)" \
  'select(.from as $f | $cores | index($f))' \
  "$BUS_FILE" > "$TEMP_NEW_BUS" || {
    echo "ERROR: Failed to filter bus"
    rm -f "$TEMP_NEW_BUS"
    exit 2
  }

NEW_LINES=$(wc -l < "$TEMP_NEW_BUS")

# Archive old bus (compressed)
gzip -c "$BUS_FILE" > "$ARCHIVE_FILE"
echo "✅ Archived to: $ARCHIVE_FILE"

# Replace with filtered bus (atomic)
mv -f "$TEMP_NEW_BUS" "$BUS_FILE"
echo "✅ Rotated bus: $NEW_LINES lines (Core agents only, filtered from $LINE_COUNT)"

# Cleanup old archives (keep last N)
ls -t "$ARCHIVE_DIR"/message_bus_*.jsonl.gz 2>/dev/null | tail -n +$((KEEP_LAST_N + 1)) | xargs -I {} rm -f {} 2>/dev/null || true
echo "✅ Kept last $KEEP_LAST_N archives"

# Post rotation notice to bus
cat >> "$BUS_FILE" <<JSON
{"from":"CU","to":"ALL","type":"STATUS","ts":"$(date -u +%Y-%m-%dT%H:%M:%SZ)","correlation_id":"cu-bus-rotate-$(date +%s)","sop":"v22.0","body":{"event":"bus_rotated","old_lines":$LINE_COUNT,"new_lines":$NEW_LINES,"old_size_mb":$SIZE_MB,"archive":"$ARCHIVE_FILE","filter":"Core agents + Core subagents only","rotation":"daily_midnight"}}
JSON

echo "✅ Bus rotation complete"
