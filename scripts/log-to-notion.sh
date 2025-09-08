#!/bin/bash
# Log Claude Code CLI outputs to Notion via n8n webhook

MSG="$1"
WEBHOOK_URL="${NOTION_WEBHOOK_URL:-https://n8n.yourdomain.com/webhook/notion-log}"

if [ -z "$MSG" ]; then
  echo "Usage: $0 \"Your message here\""
  echo "Example: $0 \"Deployed Fly to Vercel at \$(date)\""
  exit 1
fi

# Create structured log entry
LOG_ENTRY=$(cat <<EOF
{
  "message": "$MSG",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "source": "claude-code-cli",
  "project": "AiCan Fly",
  "session_id": "${CLAUDE_SESSION_ID:-$(uuidgen)}",
  "environment": "$(hostname)",
  "tags": ["deployment", "automation", "claude"]
}
EOF
)

echo "📝 Logging to Notion: $MSG"

# Send to n8n webhook (with fallback to local log)
if curl -X POST "$WEBHOOK_URL" \
  -H "Content-Type: application/json" \
  -d "$LOG_ENTRY" \
  --silent --show-error; then
  echo "✅ Logged to Notion successfully"
else
  echo "⚠️ Notion webhook failed, logging locally"
  echo "$LOG_ENTRY" >> ~/.claude/notion-logs.jsonl
fi
