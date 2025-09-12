#!/usr/bin/env bash
set -euo pipefail

# Basic Claude Code headless wrapper for S² integration
# Usage: claude_headless_basic.sh "prompt text" [allowed_tools] [output_format]

prompt="${1:?Prompt text required}"
allowed_tools="${2:-Read,Bash}"
output_format="${3:-text}"

# Verify Claude Code availability
if ! command -v claude >/dev/null 2>&1; then
    echo "ERROR: Claude Code CLI not found. Install from https://claude.ai/code" >&2
    exit 1
fi

# Basic safety checks
if [[ ${#prompt} -gt 10000 ]]; then
    echo "ERROR: Prompt too long (>10k chars). Split into smaller tasks." >&2
    exit 2
fi

# Execute with controlled permissions
echo "🤖 Executing Claude Code headless..." >&2
echo "   Prompt: ${prompt:0:100}${#prompt -gt 100 && echo "..."}" >&2
echo "   Tools: $allowed_tools" >&2

# Run Claude Code in headless mode
claude -p "$prompt" \
    --allowedTools "$allowed_tools" \
    --permission-mode acceptEdits \
    --output-format "$output_format" 2>/dev/null || {
    echo "ERROR: Claude Code execution failed. Check authentication and prompt." >&2
    exit 3
}
