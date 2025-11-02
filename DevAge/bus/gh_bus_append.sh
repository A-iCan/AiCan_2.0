#!/usr/bin/env bash
# GH (GitHub Copilot) bus append script
# Usage: ./gh_bus_append.sh '{"from":"GH","to":[...],"type":"...",...}'
# Per SOP §5 Bus Coordination

set -euo pipefail

# Source shared bus path detection
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/bus_path.sh"

INPUT="${1:-}"

if [[ -z "$INPUT" ]]; then
  echo "Usage: $0 '{\"from\":\"GH\",\"to\":[...],\"type\":\"...\",...}'" >&2
  exit 1
fi

# Validate JSON
if ! echo "$INPUT" | jq empty 2>/dev/null; then
  echo "ERROR: Invalid JSON input" >&2
  exit 2
fi

# Atomic append using O_APPEND
mkdir -p "$(dirname "$BUS_FILE")"
echo "$INPUT" >> "$BUS_FILE"

# Verify append succeeded
if tail -1 "$BUS_FILE" | jq empty 2>/dev/null; then
  echo "✅ Message appended to bus" >&2
  exit 0
else
  echo "ERROR: Bus append may have failed" >&2
  exit 3
fi
