#!/usr/bin/env bash
# Link local folder to Vercel project (monorepo-friendly)
set -euo pipefail
source "$(dirname "$0")/lib/utils.sh"
command_exists vercel || { log_error "vercel CLI not found. Install with: npm i -g vercel"; exit 1; }
APP_DIR="${APP_DIR:-apps/aican-fly}"
cd "$APP_DIR"
log_info "Linking project to Vercel..."
vercel link --prod --yes || { log_error "Vercel link failed"; exit 1; }
# configure rootDirectory if monorepo
if [ ! -f .vercel/project.json ]; then
  log_warn "No project.json found after linking; check Vercel CLI output"
fi