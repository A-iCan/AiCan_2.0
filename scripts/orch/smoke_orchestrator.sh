#!/usr/bin/env bash
set -Eeuo pipefail
# requires: bin/tu (with route + start), sqlite3, jq, tmux
REPO_ROOT="${REPO_ROOT:-$HOME/AiCan_2.0}"
cd "$REPO_ROOT"
need(){ command -v "$1" >/dev/null 2>&1 || { echo "need $1"; exit 1; }; }
need jq; need sqlite3

PROMPT="${1:-A minimal Python FastAPI app with /live /ready /metrics and a background task.}"
PROMPT_FILE="prompts/smoke_$(date +%s).txt"
echo "$PROMPT" > "$PROMPT_FILE"

echo "🚀 T1: starting durable flow with prompt: $PROMPT_FILE"
FLOW_OUT="$(bin/tu start "$PROMPT_FILE" || true)"
echo "$FLOW_OUT"

FLOW_ID="$(echo "$FLOW_OUT" | grep -oE 'FLOW-[a-f0-9]+' | tail -1)"
[[ -n "$FLOW_ID" ]] || { echo "could not capture FLOW_ID"; exit 1; }

# wait for RUNNING -> COMPLETE (max 90s)
echo "⏳ waiting for flow to complete… ($FLOW_ID)"
deadline=$((SECONDS+90))
while [[ $SECONDS -lt $deadline ]]; do
  st="$(sqlite3 state/db/s2_flows.db "select status from flows where id='$FLOW_ID';")"
  [[ "$st" == "COMPLETE" ]] && break
  sleep 3
done
sqlite3 state/db/s2_flows.db "select id,status,current_step,updated_at from flows where id='$FLOW_ID';"

# 2) Ask T3 to run mandatory smoke
echo "🧪 asking T3 to run scripts/test/mandatory_smoke.sh …"
bin/tu route "3.DevAge" "scripts/test/mandatory_smoke.sh" || {
  echo "T3 smoke failed"; exit 2;
}

# 3) Ask T4 to push a CI smoke branch (triggers CI)
if [[ -x scripts/ops/ci_smoke_push.sh ]]; then
  echo "📡 asking T4 to push a smoke branch (CI)…"
  bin/tu route "4.DevOps" "scripts/ops/ci_smoke_push.sh" || {
    echo "T4 push failed"; exit 3;
  }
else
  echo "⚠️ scripts/ops/ci_smoke_push.sh not present yet (run T4 bootstrap)."
fi

echo "✅ smoke orchestrator finished (T1→T2→T3→T4)"
