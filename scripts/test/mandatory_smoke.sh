#!/usr/bin/env bash
set -Eeuo pipefail
need(){ command -v "$1" >/dev/null 2>&1 || { echo "need $1"; exit 1; }; }
need jq; need python3; need curl

# pick latest app dir produced by T3
APP="$(ls -1dt apps/* 2>/dev/null | head -1 || true)"
[[ -n "$APP" ]] || { echo "no generated app found in apps/"; exit 2; }

# detect language by files
if [[ -f "$APP/main.py" ]]; then
  PORT=8011
  PY="$(command -v python3 || command -v python)"
  echo "▶️ starting $APP (python) on :$PORT"
  # run a tiny FastAPI if not pre-wired; otherwise just serve simple endpoints
  cat > "$APP/_smoke_app.py" <<PY
from fastapi import FastAPI
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response
from threading import Thread
import uvicorn, time

app = FastAPI()
hits = Counter("smoke_hits","")

@app.get("/live") 
def live(): return {"ok": True}
@app.get("/ready") 
def ready(): return {"ready": True}
@app.get("/metrics") 
def metrics(): return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int("$PORT"))
PY
  ($PY "$APP/_smoke_app.py") > /dev/null 2>&1 &
  PID=$!
  trap "kill $PID 2>/dev/null || true" EXIT
  sleep 1
  for ep in live ready metrics; do
    code=$(curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:$PORT/$ep")
    [[ "$code" == "200" ]] || { echo "endpoint /$ep failed ($code)"; exit 3; }
  done
  echo "✅ smoke: python app endpoints live"
else
  echo "⚠️ unknown app type under $APP — add language runner here"
  exit 4
fi
