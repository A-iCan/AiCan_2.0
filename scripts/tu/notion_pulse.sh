#!/usr/bin/env bash
set -Eeuo pipefail
# Notion integration for Tu status tracking
# Requires NOTION_TOKEN and NOTION_DB_ID environment variables
notion_pulse(){
  [[ -n "${NOTION_TOKEN:-}" && -n "${NOTION_DB_ID:-}" ]] || { echo "Notion env vars not set"; return 0; }
  
  local ts; ts="$(date -Iseconds)"
  local status; status="$(bin/tu assess 2>&1)"
  
  # Create Notion page with status
  curl -sSf -X POST "https://api.notion.com/v1/pages" \
    -H "Authorization: Bearer $NOTION_TOKEN" \
    -H "Content-Type: application/json" \
    -H "Notion-Version: 2022-06-28" \
    -d "{
      \"parent\":{\"database_id\":\"$NOTION_DB_ID\"},
      \"properties\":{
        \"Title\":{\"title\":[{\"text\":{\"content\":\"Tu Status $ts\"}}]},
        \"Status\":{\"rich_text\":[{\"text\":{\"content\":\"$status\"}}]}
      }
    }" >/dev/null && echo "📝 Notion pulse posted"
}
