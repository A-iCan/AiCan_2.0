#!/usr/bin/env bash
# Bridge outbox to main bus - monitors outbox and appends to bus
# UPDATED: 2025-11-02 - Environment-aware path detection

set -euo pipefail

# Source shared bus path detection
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/bus_path.sh"

# Outbox relative to bus file
OUTBOX="$(dirname "$BUS_FILE")/outbox/bus_outbox.jsonl"
STATE="/tmp/bus_bridge.offset"

# Ensure files exist
touch "$OUTBOX" "$BUS_FILE" "$STATE"

offset=$(cat "$STATE" 2>/dev/null || echo 0)

echo "🌉 Bus bridge started"
echo "   Outbox: $OUTBOX"
echo "   Bus: $BUS_FILE"
echo "   Starting at offset: $offset"

while true; do
  size=$(wc -c < "$OUTBOX")
  if [ "$size" -gt "$offset" ]; then
    echo "📨 New messages detected (offset: $offset → $size)"
    dd if="$OUTBOX" bs=1 skip="$offset" 2>/dev/null | while IFS= read -r line; do
      # Annotate and append atomically
      echo "$line" | jq '."bridged_from_outbox"=true' >> "$BUS_FILE"
      echo "✅ Bridged: $(echo "$line" | jq -r '.from // "unknown"')"
    done
    echo "$size" > "$STATE"
  fi
  sleep 2
done
