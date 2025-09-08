#!/usr/bin/env bash
# 🚀 SYNERGISM ACTIVATE — Guardian + Tu Graph patch + Notion Bridge
set -euo pipefail

ROOT="${ROOT:-$PWD}"
cd "$ROOT"
echo "⏱  $(date -Iseconds) | Root: $ROOT"

# 1) Ensure .env.local (prevents bootstrap faceplant)
ENV_FILE="${NEXUS_ROOT:-$ROOT}/.env.local"
if [ ! -f "$ENV_FILE" ]; then
  cat > "$ENV_FILE" <<'EOF'
PROJECT_NAME="AiCan_Fly"
TZ="Asia/Ho_Chi_Minh"

# Notion API
NOTION_TOKEN="ntn_H94992156032MA96HoEpoXWyePuL4jFQMREI0hrl3Lhg5D"
NOTION_DB_ID="2332363286f380a2a38be99d392490d1"

# Optional bus (next iteration)
REDIS_URL="redis://localhost:6379/0"

# Logs
LOG_DIR="$HOME/.synergy_logs"
EOF
fi
set -a; . "$ENV_FILE"; set +a
mkdir -p "${LOG_DIR:-$HOME/.synergy_logs}"
echo "✅ .env.local loaded (PROJECT_NAME=${PROJECT_NAME:-unset})"

# 2) Runtime + deps
if command -v mise >/dev/null 2>&1 && [ -f ".mise.toml" ]; then
  echo "🔧 mise install…"
  mise install
fi
if [ -f "tools/requirements.txt" ]; then
  echo "📦 pip install tools/requirements.txt…"
  python3 -m pip install --upgrade pip >/dev/null
  python3 -m pip install -r tools/requirements.txt
fi

# 3) Ensure LangGraph checkpoint package and patch Tu Graph import
python3 -m pip install -q langgraph-checkpoint-sqlite aiosqlite
if [ -f "apps/aican-dev/agents/tu_graph.py" ]; then
  sed -i '' 's/from langgraph.checkpoint.sqlite import SqliteSaver/from langgraph_checkpoint_sqlite import SqliteSaver/' apps/aican-dev/agents/tu_graph.py || true
  echo "✅ Tu Graph import patched"
fi

# 4) Smoke test Tu Graph import (no API keys needed)
python3 - <<'PY'
ok=True
try:
    import sys
    sys.path.append('apps/aican-dev/agents')
    from tu_graph import TuState
    print("✅ Tu Graph import OK")
except Exception as e:
    ok=False; print("❌ Tu Graph import failed:", e)
import sys; sys.exit(0 if ok else 1)
PY

# 5) Launch Session Guardian if available
if [ -x "./dev" ]; then
  nohup ./dev guardian > "${LOG_DIR}/guardian.log" 2>&1 & echo "🛡  Guardian via ./dev (logs: ${LOG_DIR}/guardian.log)"
elif [ -f "tools/commands/guardian.sh" ]; then
  chmod +x tools/commands/guardian.sh
  nohup tools/commands/guardian.sh > "${LOG_DIR}/guardian.log" 2>&1 & echo "🛡  Guardian via tools/commands/guardian.sh (logs: ${LOG_DIR}/guardian.log)"
else
  echo "ℹ️  Guardian entrypoint not found; skipping."
fi

# 6) Coordination dirs
SYNC_ROOT="$HOME/.synergy_coordination"
mkdir -p "$SYNC_ROOT"/{tasks,messages,results,instances}
STATE_FILE="${SYNC_ROOT}/${PROJECT_NAME}_state.json"
[ -f "$STATE_FILE" ] || echo '{"active_agents":[],"tasks_in_progress":[],"completed":[]}' > "$STATE_FILE"
echo "✅ Synergy dirs ready at $SYNC_ROOT"

# 7) Start Notion → Synergy bridge if present
SYNC_SCRIPT="${SYNC_SCRIPT_PATH:-$HOME/sync_notion_to_synergy.py}"
if [ -f "$SYNC_SCRIPT" ]; then
  nohup python3 "$SYNC_SCRIPT" > "${LOG_DIR}/notion_sync.log" 2>&1 & echo "🔗 Notion bridge online (logs: ${LOG_DIR}/notion_sync.log)"
else
  echo "ℹ️  Bridge script not found at $SYNC_SCRIPT — add it to go live."
fi

# 8) Start Tu's webhook bridge if present (Node)
if [ -f "scripts/notion-fly-bridge.mjs" ]; then
  export NOTION_WEBHOOK_SECRET="${NOTION_WEBHOOK_SECRET:-supersecret}"
  nohup node scripts/notion-fly-bridge.mjs > "${LOG_DIR}/fly_bridge.log" 2>&1 & echo "🌉 Fly webhook bridge online (logs: ${LOG_DIR}/fly_bridge.log)"
fi

# 9) Optional coordinator daemon
if [ -f "$HOME/synergistic_coordinator.py" ]; then
  nohup python3 "$HOME/synergistic_coordinator.py" > "${LOG_DIR}/coordinator.log" 2>&1 & echo "🧠 Coordinator online (logs: ${LOG_DIR}/coordinator.log)"
fi

# 10) Quick telemetry
echo "📊 PIDs:"
pgrep -fl 'guardian|pty_supervisor|sync_notion_to_synergy.py|notion-fly-bridge.mjs|synergistic_coordinator.py' || echo "   (warming up)"
echo "📁 Tasks:"
ls -1 "$SYNC_ROOT/tasks" 2>/dev/null | head -5 || echo "   (none)"
echo "🎉 SYNERGISM ACTIVE"
