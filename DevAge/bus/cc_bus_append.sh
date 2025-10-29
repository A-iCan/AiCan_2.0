#!/usr/bin/env bash
# CC (Claude Code) bus append script
# Usage: /Users/nguythe/DevAge/bus/cc_bus_append.sh '{"from":"CC","to":["CU"],...}'
# Per SOP §5 Bus Coordination

set -euo pipefail

BUS_FILE="/Users/nguythe/DevAge/bus/message_bus.jsonl"
INPUT="${1:-}"

if [[ -z "$INPUT" ]]; then
  echo "Usage: $0 '{\"from\":\"CC\",\"to\":[...],\"type\":\"...\",...]'" >&2
  exit 1
fi

# Validate JSON (basic check)
if ! echo "$INPUT" | jq empty 2>/dev/null; then
  echo "ERROR: Invalid JSON input" >&2
  exit 2
fi

# Atomic append using O_APPEND (per SOP §5 Atomic Write Protocol)
# Ensure BUS_FILE parent directory exists
mkdir -p "$(dirname "$BUS_FILE")"

# Atomic append
echo "$INPUT" >> "$BUS_FILE"

# Verify append succeeded
if tail -1 "$BUS_FILE" | jq empty 2>/dev/null; then
  echo "✅ Message appended to bus" >&2
  exit 0
else
  echo "ERROR: Bus append may have failed" >&2
  exit 3
fi

