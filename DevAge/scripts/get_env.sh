#!/usr/bin/env bash
set -euo pipefail
#
# get_env.sh - Helper to retrieve/export required environment variables.
# - If gcloud + Secret Manager are available and secrets exist, fetch and emit export lines.
# - Otherwise, emit commented placeholders you can fill in.
# Usage:
#   chmod +x scripts/get_env.sh
#   PROJECT_ID="your-gcp-project-id" scripts/get_env.sh          # print export lines
#   PROJECT_ID="your-gcp-project-id" scripts/get_env.sh --dotenv .env.local  # write to dotenv file
#

PROJECT_ID="${PROJECT_ID:-}"
DOTENV_FILE=""

if [[ "${1:-}" == "--dotenv" ]]; then
  DOTENV_FILE="${2:-.env.local}"
fi

have_gcloud() { command -v gcloud >/dev/null 2>&1; }
fetch_secret() {
  local name="$1"
  local project="$2"
  gcloud secrets versions access latest --secret "$name" --project "$project" 2>/dev/null
}

emit() {
  if [[ -n "$DOTENV_FILE" ]]; then
    printf '%s\n' "$1" >> "$DOTENV_FILE"
  else
    printf '%s\n' "$1"
  fi
}

if [[ -n "$DOTENV_FILE" ]]; then
  : > "$DOTENV_FILE"
fi

echo "# Collecting environment variables..." >&2
SECRETS=(N8N_HMAC_SECRET AI_AUTH_TOKEN N8N_SOCIAL_WEBHOOK GMAIL_API_CREDENTIALS)

GCLOUD_OK=false
if have_gcloud && [[ -n "$PROJECT_ID" ]]; then
  GCLOUD_OK=true
fi

for VAR in "${SECRETS[@]}"; do
  val=""
  if [[ "$GCLOUD_OK" == true ]]; then
    if out="$(fetch_secret "$VAR" "$PROJECT_ID")"; then
      val="$out"
    fi
  fi
  if [[ -n "${!VAR:-}" ]]; then
    # If already in the environment, prefer that
    val="${!VAR}"
  fi

  if [[ -n "$val" ]]; then
    # Escape any existing double quotes
    val_escaped="${val//\"/\\\"}"
    emit "export ${VAR}=\"${val_escaped}\""
  else
    emit "# export ${VAR}=\"<set-me>\""
  fi
done

emit "# Helper: set API base for local verification (optional)"
emit "export AICAN_API_BASE=\"http://localhost:8000\""
emit "export AICAN_DAEMON_LOG=\"${HOME}/DevAge/logs/master_agent_daemon.log\""

if [[ -n "$DOTENV_FILE" ]]; then
  echo "Wrote $(wc -l < "$DOTENV_FILE") lines to $DOTENV_FILE" >&2
else
  echo "# Copy these export lines into your shell or eval them in your environment" >&2
fi


