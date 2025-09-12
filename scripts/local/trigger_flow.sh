#!/usr/bin/env bash
set -euo pipefail
ROOT="${REPO_ROOT:-$HOME/AiCan_2.0}"
PORT="${PORT:-5678}"
TOKEN_FILE="$ROOT/.s2_secrets/relay_token"
TOKEN="$(cat "$TOKEN_FILE" 2>/dev/null || true)"
if [[ -z "${TOKEN:-}" ]]; then echo "Relay token missing at $TOKEN_FILE"; exit 1; fi
PROMPT="${1:-Build a Python FastAPI app with a DB.}"
curl -s -X POST "http://127.0.0.1:${PORT}/api/v1/flows/start" \
  -H "Content-Type: application/json" \
  -H "X-AICAN-TOKEN: ${TOKEN}" \
  -d "{\"prompt_text\":\"${PROMPT//\"/\\\"}\"}"
echo
