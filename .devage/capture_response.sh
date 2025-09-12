#!/usr/bin/env bash
# Response Capture Utility - Integrates with Claude Code responses

RESPONSE_FILE="$1"
TERMINAL_ID="${2:-$(tty | sed 's|/|_|g')}"

if [[ -f "$RESPONSE_FILE" ]]; then
    python3 /Users/nguythe/AiCan_2.0/.devage/global_copy_system.py capture "$(cat "$RESPONSE_FILE")"
    echo "Response captured for global access"
else
    echo "Error: Response file not found: $RESPONSE_FILE"
fi
