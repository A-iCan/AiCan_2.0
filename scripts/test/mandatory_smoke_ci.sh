#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR="${1:-$(ls -1d apps/app-* 2>/dev/null | tail -1 || true)}"
PORT="${PORT:-8787}"
if [[ -z "$APP_DIR" ]]; then
  echo "No app found under apps/"; exit 2
fi
if [[ ! -x "$APP_DIR/run.sh" ]]; then
  echo "Missing or non-executable $APP_DIR/run.sh"; exit 3
fi
bash "$APP_DIR/run.sh" >/tmp/app.log 2>&1 &
PID=$!
cleanup(){ kill $PID >/dev/null 2>&1 || true; }
trap cleanup EXIT

# wait for /live to be ready (max 45s)
deadline=$((SECONDS+45))
until curl -fsS "http://127.0.0.1:${PORT}/live" >/dev/null 2>&1; do
  [[ $SECONDS -ge $deadline ]] && { echo "Timeout waiting for /live"; exit 4; }
  sleep 1
done

for ep in /live /ready /metrics; do
  curl -fsS "http://127.0.0.1:${PORT}${ep}" >/dev/null || { echo "EP fail: $ep"; exit 5; }
done
echo "✅ CI SMOKE PASS: $APP_DIR on :$PORT"
