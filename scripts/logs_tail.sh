#!/usr/bin/env bash
# Tail the last hour of logs for a deployment
set -euo pipefail
source "$(dirname "$0")/lib/utils.sh"
command_exists vercel || { log_error "vercel CLI not found. Install with: npm i -g vercel"; exit 1; }
APP_DIR="${APP_DIR:-apps/aican-fly}"
URL=${1:-}
cd "$APP_DIR"
if [[ -z "$URL" ]]; then
  [[ ! -f .last_deploy_url.txt ]] && { log_error "Provide URL or run a deploy first"; exit 1; }
  URL=$(cat .last_deploy_url.txt)
fi
log_info "Fetching logs for $URL..."
vercel logs "$URL" --since 1h --output=short