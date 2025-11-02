#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")"
python3 -m pip -q install --upgrade pip build >/dev/null 2>&1 || true
python3 -m pip -q install fastapi uvicorn >/dev/null 2>&1
exec python3 -m uvicorn app.main:app --host 127.0.0.1 --port "${PORT:-3000}"
  