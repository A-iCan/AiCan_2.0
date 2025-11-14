#!/bin/bash
set -euo pipefail

# CG Relay CLI Helper
# Triggers coordination-dispatch via /api/cg-relay or GitHub API

REPO="${REPO:-A-iCan/AiCan_2.0}"
EVENT_TYPE="${EVENT_TYPE:-coordination-dispatch}"
PAYLOAD_FILE="${PAYLOAD_FILE:-}"
API_ENDPOINT="${API_ENDPOINT:-http://localhost:8080/api/cg-relay}"
GITHUB_ONLY="${GITHUB_ONLY:-false}"
LOG_DIR="${LOG_DIR:-logs}"

usage() {
  cat <<EOF
Usage: $0 [OPTIONS]

Options:
  --repo REPO              GitHub repo (default: A-iCan/AiCan_2.0)
  --event EVENT_TYPE       Event type (default: coordination-dispatch)
  --payload FILE           Path to JSON payload file
  --api-endpoint URL       Internal API endpoint (default: http://localhost:8080/api/cg-relay)
  --github-only            Skip internal API, use GitHub API only
  --help                   Show this help

Environment:
  GH_TOKEN                 GitHub token (required)

Examples:
  $0 --payload ./payload.json
  $0 --payload ./payload.json --github-only
  $0 --repo A-iCan/AiCan_2.0 --event coordination-dispatch --payload ./payload.json
EOF
  exit 1
}

# Parse arguments
while [[ $# -gt 0 ]]; do
  case $1 in
    --repo)
      REPO="$2"
      shift 2
      ;;
    --event)
      EVENT_TYPE="$2"
      shift 2
      ;;
    --payload)
      PAYLOAD_FILE="$2"
      shift 2
      ;;
    --api-endpoint)
      API_ENDPOINT="$2"
      shift 2
      ;;
    --github-only)
      GITHUB_ONLY="true"
      shift
      ;;
    --help)
      usage
      ;;
    *)
      echo "Unknown option: $1"
      usage
      ;;
  esac
done

# Validate
if [[ -z "${GH_TOKEN:-}" ]]; then
  echo "ERROR: GH_TOKEN environment variable not set"
  exit 1
fi

if [[ -z "$PAYLOAD_FILE" ]] || [[ ! -f "$PAYLOAD_FILE" ]]; then
  echo "ERROR: Payload file required and must exist: $PAYLOAD_FILE"
  exit 1
fi

# Create log directory
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/cg_relay_$(date +%Y%m%d).log"

# Extract owner/repo
IFS='/' read -r OWNER REPO_NAME <<< "$REPO"

log() {
  echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] $*" | tee -a "$LOG_FILE"
}

log_json() {
  jq -c '.' <<< "$1" | tee -a "$LOG_FILE"
}

# Read payload
PAYLOAD=$(cat "$PAYLOAD_FILE")
REQUEST_ID="cg-relay-$(date +%s)-$(openssl rand -hex 4)"

log "CG Relay Request: $REQUEST_ID"
log "Repo: $REPO"
log "Event: $EVENT_TYPE"
log "Payload file: $PAYLOAD_FILE"

# Validate payload schema
if ! echo "$PAYLOAD" | jq -e '.schema == "v3"' > /dev/null 2>&1; then
  log "ERROR: Payload must have schema: v3"
  exit 1
fi

# Extract client_payload for GitHub dispatch
CLIENT_PAYLOAD=$(echo "$PAYLOAD" | jq '{
  idempotency_key: .idempotency_key,
  priority: .priority,
  pointers: .pointers,
  operation: .payload.operation,
  params: .payload.params
}')

# Try internal API first (unless --github-only)
if [[ "$GITHUB_ONLY" != "true" ]]; then
  log "Attempting internal API: $API_ENDPOINT"
  
  RESPONSE=$(curl -s -w "\n%{http_code}" \
    -X POST "$API_ENDPOINT" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer ${GH_TOKEN}" \
    -d "$PAYLOAD" 2>&1) || true
  
  HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
  BODY=$(echo "$RESPONSE" | sed '$d')
  
  log "Internal API Response: HTTP $HTTP_CODE"
  log_json "$BODY"
  
  if [[ "$HTTP_CODE" == "202" ]] || [[ "$HTTP_CODE" == "200" ]]; then
    log "✅ Internal API succeeded"
    exit 0
  else
    log "⚠️  Internal API failed, falling back to GitHub API"
  fi
fi

# Fallback to GitHub API
log "Using GitHub API: repos/$OWNER/$REPO_NAME/dispatches"

GITHUB_PAYLOAD=$(jq -n \
  --arg event_type "$EVENT_TYPE" \
  --argjson client_payload "$CLIENT_PAYLOAD" \
  '{
    event_type: $event_type,
    client_payload: $client_payload
  }')

RESPONSE=$(curl -s -w "\n%{http_code}" \
  -X POST "https://api.github.com/repos/$OWNER/$REPO_NAME/dispatches" \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer ${GH_TOKEN}" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  -H "Content-Type: application/json" \
  -d "$GITHUB_PAYLOAD" 2>&1) || true

HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | sed '$d')

log "GitHub API Response: HTTP $HTTP_CODE"
log_json "$BODY"

if [[ "$HTTP_CODE" == "204" ]] || [[ "$HTTP_CODE" == "200" ]]; then
  log "✅ GitHub dispatch triggered successfully"
  exit 0
else
  log "❌ Failed to trigger dispatch"
  exit 1
fi

