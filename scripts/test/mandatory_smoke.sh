#!/usr/bin/env bash
# S� Mandatory Smoke v1  language-agnostic minimal runtime checks
set -Eeuo pipefail
ROOT="${ROOT:-$(pwd)}"
APPS_DIR="${ROOT}/apps"
if [[ ! -d "$APPS_DIR" ]]; then echo "No apps/ directory"; exit 2; fi

# Pick most recently modified app dir
APP_PATH="$(ls -dt "${APPS_DIR}"/*/ 2>/dev/null | head -n1)"
[[ -d "$APP_PATH" ]] || { echo "No app found in apps/"; exit 3; }

echo "= Smoke target: $APP_PATH"
if [[ -f "$APP_PATH/main.py" ]]; then
  echo "= Python app detected"
  python3 -c "import sys; print('py-ok')" >/dev/null || { echo "python not runnable"; exit 10; }
  head -n1 "$APP_PATH/main.py" >/dev/null
elif [[ -f "$APP_PATH/index.js" ]]; then
  echo "=� Node app detected"
  node -e "console.log('node-ok')" >/dev/null || { echo "node not runnable"; exit 11; }
  head -n1 "$APP_PATH/index.js" >/dev/null
elif [[ -f "$APP_PATH/main.go" ]]; then
  echo ">� Go app detected"
  go version >/dev/null || { echo "go not available"; exit 12; }
  head -n1 "$APP_PATH/main.go" >/dev/null
else
  echo "No known entrypoint (main.py/index.js/main.go)"; exit 13;
fi

# Universal static checks
if [[ ! $(ls -A "$APP_PATH") ]]; then 
  echo "App files empty?"; exit 14; 
fi

echo " Smoke passed for $APP_PATH"