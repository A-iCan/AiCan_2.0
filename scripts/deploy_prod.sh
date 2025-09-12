#!/usr/bin/env bash
# Deploy to Vercel (prod) & record URL
set -euo pipefail
source "$(dirname "$0")/lib/utils.sh"
command_exists vercel || { log_error "vercel CLI not found. Install with: npm i -g vercel"; exit 1; }
APP_DIR="${APP_DIR:-apps/aican-fly}"
cd "$APP_DIR"
log_info "Deploying to production..."
URL=$(vercel --prod --yes | awk '/https?:\/\/.*\.vercel\.app/ {u=$0} END{print u}')
if [[ -n "$URL" ]]; then
  echo "$URL" > .last_deploy_url.txt
  log_success "DEPLOY_URL=$URL"
else
  log_error "Deployment failed"
  exit 1
fi