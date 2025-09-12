#!/usr/bin/env bash
set -Eeuo pipefail
BP="${1:-}"
[[ -f "$BP" ]] || { echo "Blueprint not found: $BP"; exit 2; }

need() { command -v "$1" >/dev/null 2>&1 || { echo "Missing $1"; exit 3; }; }
need jq

APP=$(jq -r '.appName' "$BP")
LANG=$(jq -r '.parameters.language' "$BP")
APP_DIR="apps/$APP"

echo "= Smoke runner: app=$APP lang=$LANG dir=$APP_DIR"
[[ -d "$APP_DIR" ]] || { echo "No app dir: $APP_DIR"; exit 4; }

export AICAN_APP_DIR="$APP_DIR"
export AICAN_APP_LANG="$LANG"
exec "scripts/test/mandatory_smoke.sh"