#!/usr/bin/env bash
# S² mandatory smoke: /live /ready /metrics must return 200 on localhost:$PORT
set -Eeuo pipefail
PORT="${PORT:-8787}"
APP_DIR="${1:-apps/_smoke_service}"
PY=python3

say(){ printf "%s %s\n" "$(date -u +"%Y-%m-%dT%H:%M:%SZ")" "$*"; }

ensure_smoke_service(){
  mkdir -p "$APP_DIR"
  # prefer FastAPI (tiny, modern); generate if missing
  if [[ ! -f "$APP_DIR/main.py" ]]; then
    cat > "$APP_DIR/main.py" <<'PY'
from fastapi import FastAPI
from prometheus_client import CollectorRegistry, Counter, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response

app = FastAPI()
reg = CollectorRegistry()
hits = Counter("http_hits_total", "HTTP hits", registry=reg)

@app.get("/live")
def live(): 
    hits.inc(); 
    return {"status":"ok","component":"smoke"}

@app.get("/ready")
def ready():
    hits.inc()
    return {"status":"ok"}

@app.get("/metrics")
def metrics():
    data = generate_latest(reg)
    return Response(content=data, media_type=CONTENT_TYPE_LATEST)
PY
    echo -e "fastapi\nuvicorn\nprometheus-client" > "$APP_DIR/requirements.txt"
  fi
}

run_service(){
  VENV="$APP_DIR/.venv"
  if [[ ! -x "$VENV/bin/python" ]]; then
    $PY -m venv "$VENV"
    "$VENV/bin/pip" -q install --upgrade pip >/dev/null
    "$VENV/bin/pip" -q install -r "$APP_DIR/requirements.txt" >/dev/null
  fi
  "$VENV/bin/python" -m uvicorn main:app --app-dir "$APP_DIR" --host 127.0.0.1 --port "$PORT" >/dev/null 2>&1 &
  echo $! > "$APP_DIR/.pid"
}

wait_ready(){
  for i in {1..40}; do
    if curl -fsS "http://127.0.0.1:$PORT/live" >/dev/null 2>&1; then return 0; fi
    sleep 0.25
  done
  return 1
}

stop_service(){
  if [[ -f "$APP_DIR/.pid" ]]; then
    kill "$(cat "$APP_DIR/.pid")" 2>/dev/null || true
    rm -f "$APP_DIR/.pid"
  fi
}

main(){
  ensure_smoke_service
  run_service
  trap 'stop_service' EXIT
  if ! wait_ready; then echo "❌ live failed"; exit 1; fi
  curl -fsS "http://127.0.0.1:$PORT/ready" >/dev/null || { echo "❌ ready failed"; exit 1; }
  curl -fsS "http://127.0.0.1:$PORT/metrics" | head -n 1 | grep -qiE 'HELP|# TYPE|http_hits_total' || { echo "❌ metrics failed"; exit 1; }
  echo "✅ SMOKE PASS /live /ready /metrics @ :$PORT"
}
main "$@"
