#!/usr/bin/env bash
OUTBOX="/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl"
BUS="/Users/nguythe/DevAge/bus/message_bus.jsonl"
STATE="/tmp/bus_bridge.offset"
touch "$OUTBOX" "$BUS" "$STATE"
offset=$(cat "$STATE" 2>/dev/null || echo 0)
while true; do
  size=$(wc -c < "$OUTBOX")
  if [ "$size" -gt "$offset" ]; then
    dd if="$OUTBOX" bs=1 skip="$offset" 2>/dev/null | while IFS= read -r line; do
      # annotate and append atomically
      echo "$line" | jq '."bridged_from_outbox"=true' >> "$BUS"
    done
    echo "$size" > "$STATE"
  fi
  sleep 2
done
