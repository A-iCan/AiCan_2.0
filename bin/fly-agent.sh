#!/usr/bin/env bash
set -euo pipefail

# === CONFIG (edit to taste) ===
REPO="${REPO:-$HOME/AiCan_2.0}"
SESSION="${SESSION:-fly}"
NOTION_WEBHOOK_URL="${NOTION_WEBHOOK_URL:-}"   # optional
PANE1_CMD='cd ~/AiCan_2.0/aicanfly && npm run dev'
PANE2_CMD='cd ~/AiCan_2.0/aicanfly && node scripts/aicanfly-collab.js'
PANE3_CMD='cd ~/AiCan_2.0/aicanfly && pm2 logs --lines 50'
HEALTH_URLS=(
  "http://localhost:3000/api/health"
  "http://localhost:3001/health"
  "http://localhost:8001/health"
  "http://localhost:8002/health"
  "http://localhost:8003/health"
  "http://localhost:8081/health"
)
HEALTH_INTERVAL="${HEALTH_INTERVAL:-30}" # seconds

log() { printf "[%s] %s\n" "$(date '+%F %T')" "$*"; }

post_notion() {
  local msg="$1"
  if [[ -n "$NOTION_WEBHOOK_URL" ]]; then
    curl -sS -X POST "$NOTION_WEBHOOK_URL" \
      -H "Content-Type: application/json" \
      -d "{\"message\":\"${msg//\"/\\\"}\",\"source\":\"fly-agent\"}" >/dev/null || true
  fi
}

require() { command -v "$1" >/dev/null 2>&1 || { echo "Missing $1. Install it and retry."; exit 1; }; }

main() {
  require tmux
  mkdir -p "$REPO/bin"
  cd "$REPO"

  if ! tmux has-session -t "$SESSION" 2>/dev/null; then
    log "Creating tmux session '$SESSION' with 3 panes…"
    tmux new-session -d -s "$SESSION" -n fly
    tmux send-keys    -t "$SESSION":fly.0 "$PANE1_CMD" C-m
    tmux split-window -h -t "$SESSION":fly
    tmux send-keys    -t "$SESSION":fly.1 "$PANE2_CMD" C-m
    tmux split-window -v -t "$SESSION":fly.1
    tmux send-keys    -t "$SESSION":fly.2 "$PANE3_CMD" C-m
    tmux select-layout -t "$SESSION":fly tiled
    post_notion "Fly agent started: 3 panes running (dev, collab, logs)."
  else
    log "Session '$SESSION' already exists; attaching."
  fi

  # Background health loop
  (
    while true; do
      ok=0; total=0
      for url in "${HEALTH_URLS[@]}"; do
        ((total++))
        code="$(curl -s -o /dev/null -w '%{http_code}' "$url" --connect-timeout 3 || echo 000)"
        if [[ "$code" == "200" ]]; then ((ok++)); fi
      done
      msg="AiCan Fly Health: ${ok}/${total} OK"
      log "$msg"
      post_notion "$msg"
      sleep "$HEALTH_INTERVAL"
    done
  ) >/tmp/fly-agent-health.log 2>&1 &

  echo "Health monitoring started in background (logs: /tmp/fly-agent-health.log)"
  echo "Press Ctrl+B, then D to detach from tmux session"
  tmux attach -t "$SESSION"
}

main "$@"
