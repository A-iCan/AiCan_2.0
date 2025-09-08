---
description: Generate and activate a new signing key (kid)
allowed-tools: Bash
---
set -e
export KID_NEW="k$(date +%Y%m%d%H%M%S)"
export KEY_NEW="$(openssl rand -hex 32)"
export FLYOPS_KEYS="${FLYOPS_KEYS:+$FLYOPS_KEYS,}$KID_NEW=$KEY_NEW"
export FLYOPS_ACTIVE_KID="$KID_NEW"
pm2 restart flyops-fly --update-env || true
pm2 restart flyops-dev --update-env || true
echo "Active kid: $FLYOPS_ACTIVE_KID"
