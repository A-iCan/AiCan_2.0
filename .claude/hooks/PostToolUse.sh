#!/usr/bin/env bash
set -euo pipefail
CMD="$(jq -r '.tool_input.command // ""' 2>/dev/null || echo "")"
case "$CMD" in
  *"claude run capture"*)  PHASE="capture" ;;
  *"claude run enrich"*)   PHASE="enrich" ;;
  *"claude run research"*) PHASE="research" ;;
  *"claude run build"*)    PHASE="build" ;;
  *"claude run deploy"*)   PHASE="deploy" ;;
  *) exit 0 ;;
esac
[[ -z "${N8N_URL:-}" ]] && exit 0
curl -s -X POST "${N8N_URL%/}/webhook/aican-${PHASE}" -H "Content-Type: application/json" \
  -d "{\"project\":\"${CLAUDE_PROJECT_NAME:-${PWD##*/}}\",\"phase\":\"${PHASE}\"}" >/dev/null || true
