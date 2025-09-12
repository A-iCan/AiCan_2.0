#!/usr/bin/env bash
set -Eeuo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"
BP="${1:-}"; APP_DIR=""
if [[ -z "$BP" || ! -f "$BP" ]]; then
  echo "   [smoke] blueprint not found: $BP"; exit 0
fi
LANG=$(jq -r '.parameters.language' "$BP" 2>/dev/null || echo "node")
APP=$(jq -r '.appName' "$BP")
APP_DIR="apps/$APP"
echo ">ê [smoke] Running tests for $APP (lang=$LANG)..."
case "$LANG" in
  python)
    command -v python3 >/dev/null || { echo "  python3 missing; skip"; exit 0; }
    (cd "$APP_DIR" && python3 -m pip -q install -r requirements-dev.txt || true && python3 -m pytest -q)
    ;;
  go)
    command -v go >/dev/null || { echo "  go missing; skip"; exit 0; }
    (cd "$APP_DIR" && go test ./... -count=1)
    ;;
  node|*)
    command -v node >/dev/null || { echo "  node missing; skip"; exit 0; }
    (cd "$APP_DIR" && npm ci >/dev/null 2>&1 || npm i >/dev/null 2>&1; npm test --silent)
    ;;
esac
echo " [smoke] Passed."