#!/usr/bin/env bash
# Copy Handler - Automated response copying for "copy" command
set -euo pipefail

RESPONSE_LOG="$HOME/.devage/state/last_response.txt"
COPY_LOG="$HOME/.devage/logs/copy_history.jsonl"

copy_last_response() {
    if [[ -f "$RESPONSE_LOG" ]]; then
        cat "$RESPONSE_LOG" | pbcopy
        echo "✅ Last response copied to clipboard"
        
        # Log copy action
        echo "{\"timestamp\":\"$(date -Iseconds)\",\"action\":\"copy\",\"bytes\":$(wc -c < "$RESPONSE_LOG")}" >> "$COPY_LOG"
    else
        echo "❌ No previous response found to copy"
    fi
}

# Auto-execute if called with "copy" argument
if [[ "${1:-}" == "copy" ]]; then
    copy_last_response
fi