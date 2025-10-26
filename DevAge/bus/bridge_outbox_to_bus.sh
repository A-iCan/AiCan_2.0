#!/usr/bin/env bash
# Bridge daemon: continuously copy outbox messages to message bus
# Correlation: zero-relay-comms-20251026
# SOP: v14.0

# Use environment variables with fallback to default paths
OUTBOX="${OUTBOX_PATH:-${HOME}/DevAge/bus/outbox/bus_outbox.jsonl}"
BUS="${BUS_PATH:-${HOME}/DevAge/bus/message_bus.jsonl}"
STATE="${STATE_PATH:-/tmp/bus_bridge.offset}"

# Ensure files exist
touch "$OUTBOX" "$BUS" "$STATE"

# Read last offset
offset=$(cat "$STATE" 2>/dev/null || echo 0)

echo "Bridge daemon started"
echo "Outbox: $OUTBOX"
echo "Bus: $BUS"
echo "Offset: $offset"

while true; do
  size=$(wc -c < "$OUTBOX")
  if [ "$size" -gt "$offset" ]; then
    # Read new messages from outbox
    dd if="$OUTBOX" bs=1 skip="$offset" 2>/dev/null | while IFS= read -r line; do
      # Skip empty lines
      if [ -n "$line" ]; then
        # Annotate with bridge metadata and append to bus
        echo "$line" | jq '."bridged_from_outbox"=true | ."bridge_ts"=now | ."bridge_version"="v1.0"' >> "$BUS"
      fi
    done
    # Update offset
    echo "$size" > "$STATE"
  fi
  sleep 2
done
