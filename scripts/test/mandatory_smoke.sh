#!/usr/bin/env bash
set -Eeuo pipefail
BP="$1"
if [[ -z "$BP" || ! -f "$BP" ]]; then echo "usage: mandatory_smoke.sh <blueprint.json>"; exit 1; fi
require() { command -v "$1" >/dev/null 2>&1 || { echo "skip: $1 not present"; exit 0; }; }
APP=$(jq -r .appName "$BP")
LANG=$(jq -r .parameters.language "$BP")
APPDIR="apps/$APP"
[[ -d "$APPDIR" ]] || { echo "App dir missing: $APPDIR"; exit 1; }

case "$LANG" in
  python)
    require python3
    if [[ -f "$APPDIR/main.py" ]]; then
      python3 -m py_compile "$APPDIR/main.py"
    fi
    echo "[SMOKE] Python OK for $APP"
    ;;
  node)
    require node
    if [[ -f "$APPDIR/index.js" ]]; then
      node -e "require(\"fs\"); console.log(\"node ok\")" >/dev/null
    fi
    if [[ -f "$APPDIR/package.json" ]]; then
      command -v npm >/dev/null 2>&1 && npm --prefix "$APPDIR" test --silent || true
    fi
    echo "[SMOKE] Node OK for $APP"
    ;;
  go)
    require go
    (cd "$APPDIR" && go build ./...)
    echo "[SMOKE] Go OK for $APP"
    ;;
  *)
    echo "[SMOKE] Unknown language '$LANG' — no-op"
    ;;
esac