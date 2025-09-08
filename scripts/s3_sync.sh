#!/bin/bash
# S³ Synergy Stack synchronization script
# Streets · Story · Stewardship coordination

SESSION=${1:-"dev-terminal"}
PHASE=${2:-"unspecified"}
TASK=${3:-"none"}
STATUS=${4:-"active"}
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

payload=$(cat <<EOF
{
  "project": "AiCan Dev",
  "session": "$SESSION",
  "phase": "$PHASE",
  "task": "$TASK",
  "status": "$STATUS",
  "timestamp": "$TS",
  "host": "$(hostname)",
  "pwd": "$(pwd)",
  "s3_layer": {
    "streets": "terminal-pathfinding",
    "story": "notion-narrative",
    "stewardship": "cloud-orchestration"
  }
}
EOF
)

# Send to Notion webhook if configured
if [ -n "${NOTION_WEBHOOK_URL:-}" ]; then
  curl -s -X POST $NOTION_WEBHOOK_URL \
    -H "Content-Type: application/json" \
    -d "$payload"
fi

# Send to local Redis for S³ coordination
if [ -n "${S3_REDIS_URL:-}" ]; then
  echo "PUBLISH s3.coordination $payload" | redis-cli -u "$S3_REDIS_URL" --raw
fi

# Log locally with structured format
echo "$(date '+%Y-%m-%d %H:%M:%S') [S³-SYNC] $SESSION/$PHASE/$TASK -> $STATUS"
