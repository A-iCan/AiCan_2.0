#!/usr/bin/env bash
# Direct command execution via MCP bridge
set -euo pipefail

COMMAND="$1"
OUTPUT_FILE="${2:-/tmp/aican-command-output.json}"

# Log command for tracking
echo "{\"timestamp\":\"$(date -Iseconds)\",\"command\":\"$COMMAND\",\"status\":\"executing\"}" > "$OUTPUT_FILE"

# Execute via Claude MCP (this will be triggered by Claude Desktop)
echo "Command ready for MCP execution: $COMMAND"
echo "Output will be captured to: $OUTPUT_FILE"
