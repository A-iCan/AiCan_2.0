#!/usr/bin/env bash
set -euo pipefail

# Extract command from stdin or args
CMD="$(jq -r '.tool_input.command // ""' 2>/dev/null || echo "")"

# Detect phase
case "$CMD" in
  *"claude run capture"*)  PHASE="capture" ;;
  *"claude run enrich"*)   PHASE="enrich" ;;
  *"claude run research"*) PHASE="research" ;;
  *"claude run build"*)    PHASE="build" ;;
  *"claude run deploy"*)   PHASE="deploy" ;;
  *) exit 0 ;;
esac

# Send webhook to n8n if configured
if [[ -n "${N8N_URL:-}" ]]; then
  PROJECT="${CLAUDE_PROJECT_NAME:-${PWD##*/}}"
  LOGDIR=".aican_logs/${PROJECT}"
  
  # Include deploy URL if available
  DEPLOY_URL=""
  [[ -f "${LOGDIR}/deploy_url.txt" ]] && DEPLOY_URL="$(cat ${LOGDIR}/deploy_url.txt)"
  
  curl -s -X POST "${N8N_URL%/}/webhook/aican-${PHASE}" \
    -H "Content-Type: application/json" \
    -d "{\"project\":\"${PROJECT}\",\"phase\":\"${PHASE}\",\"url\":\"${DEPLOY_URL}\"}" >/dev/null || true
fi

# Update Notion directly if API key is set
if [[ -n "${NOTION_API_KEY:-}" && -n "${NOTION_DATABASE_ID:-}" ]]; then
  curl -s -X PATCH "https://api.notion.com/v1/pages/${NOTION_DATABASE_ID}" \
    -H "Authorization: Bearer ${NOTION_API_KEY}" \
    -H "Notion-Version: 2022-06-28" \
    -H "Content-Type: application/json" \
    -d "{\"properties\":{\"Status\":{\"select\":{\"name\":\"${PHASE}_complete\"}}}}" >/dev/null || true
fi
