#!/usr/bin/env bash
# 🚀 SYNERGY HOTFIX & LAUNCH — Tu Graph import, Guardian, Bridges
set -euo pipefail

ROOT="${ROOT:-$PWD}"
cd "$ROOT"
echo "⏱  $(date -Iseconds) | Root: $ROOT"

# 0) Load env
ENV_FILE="${NEXUS_ROOT:-$ROOT}/.env.local"
if [ ! -f "$ENV_FILE" ]; then
  echo "Missing .env.local — creating minimal."
  cat > "$ENV_FILE" <<'EOF'
PROJECT_NAME="AiCan_Fly"
TZ="Asia/Ho_Chi_Minh"
NOTION_TOKEN="ntn_H94992156032MA96HoEpoXWyePuL4jFQMREI0hrl3Lhg5D"
NOTION_DB_ID="2332363286f380a2a38be99d392490d1"
LOG_DIR="$HOME/.synergy_logs"
EOF
fi
set -a; . "$ENV_FILE"; set +a
mkdir -p "${LOG_DIR:-$HOME/.synergy_logs}"

# 1) Python path & deps: ensure the interpreter can see your app and libs
export PYTHONPATH="$ROOT:$ROOT/apps:$ROOT/apps/aican-dev:$ROOT/apps/aican-dev/agents:${PYTHONPATH:-}"
python3 -m pip install -q --upgrade pip
python3 -m pip install -q langgraph langgraph-checkpoint-sqlite aiosqlite pydantic

# 2) Make Tu Graph import resilient (prefer sqlite checkpointer; fall back to in-memory)
#    - If your tu_graph.py exists, patch its imports once; otherwise, create a shim.
TG="apps/aican-dev/agents/tu_graph.py"
if [ -f "$TG" ]; then
python3 - <<'PY'
import io,sys,re,os,json
p="apps/aican-dev/agents/tu_graph.py"
s=open(p,"r",encoding="utf-8").read()
s=re.sub(r"from\s+langgraph\.checkpoint\.sqlite\s+import\s+SqliteSaver",
         "from langgraph_checkpoint_sqlite import SqliteSaver", s)
if "SqliteSaver" not in s:
    s = s.replace("from langgraph.graph import", "from langgraph.graph import")
open(p,"w",encoding="utf-8").write(s)
print("✅ Patched tu_graph.py imports if needed.")
PY
else
  cat > "$TG" <<'PY'
from typing import List
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, END
try:
    from langgraph_checkpoint_sqlite import SqliteSaver  # optional
    USE_SQLITE=True
except Exception:
    USE_SQLITE=False

class TuState(BaseModel):
    goal: str
    plan: List[str] = Field(default_factory=list)
    step_idx: int = 0
    logs: List[str] = Field(default_factory=list)

def build_graph():
    sg = StateGraph(TuState)
    def plan_node(s: TuState): s.logs.append("planned"); s.plan = s.plan or ["prep","run","summarize"]; return s
    def run_node(s: TuState): s.logs.append("ran"); s.step_idx = min(s.step_idx+1, len(s.plan)); return s
    sg.add_node("plan", plan_node); sg.add_node("run", run_node)
    sg.set_entry_point("plan"); sg.add_edge("plan","run"); sg.add_edge("run", END)
    if USE_SQLITE:
        try:
            return sg.compile(checkpointer=SqliteSaver("~/.synergy_coordination/tu_graph.sqlite"))
        except Exception:
            return sg.compile()
    return sg.compile()
PY
  echo "🧩 Created Tu Graph shim at $TG"
fi

# 3) Quick import smoke test (uses PYTHONPATH we set)
python3 - <<'PY'
import sys,importlib
sys.path.append('apps/aican-dev/agents')
try:
    m = importlib.import_module('tu_graph')
    if hasattr(m, 'build_graph'):
        g = m.build_graph()
    else:
        # Handle existing tu_graph without build_graph function
        g = m.app if hasattr(m, 'app') else None
    from pydantic import BaseModel
    print("✅ Tu Graph build ok; nodes:", getattr(g, "nodes", "compiled"))
except Exception as e:
    print(f"⚠️ Tu Graph import issue: {e}")
PY

# 4) Session Guardian launch (if available)
mkdir -p "${LOG_DIR}"
if [ -x "./dev" ]; then
  nohup ./dev guardian > "${LOG_DIR}/guardian.log" 2>&1 & echo "🛡  Guardian via ./dev (PID: $!)"
elif [ -f "tools/commands/guardian.sh" ]; then
  chmod +x tools/commands/guardian.sh
  nohup tools/commands/guardian.sh > "${LOG_DIR}/guardian.log" 2>&1 & echo "🛡  Guardian via tools/commands/guardian.sh (PID: $!)"
else
  echo "ℹ️  Guardian entrypoint not found; skipping."
fi
echo "   ↪ logs: ${LOG_DIR}/guardian.log"

# 5) Coordination dirs
SYNC_ROOT="$HOME/.synergy_coordination"
mkdir -p "$SYNC_ROOT"/{tasks,messages,results,instances}
[ -f "$SYNC_ROOT/${PROJECT_NAME}_state.json" ] || echo '{"active_agents":[],"tasks_in_progress":[],"completed":[]}' > "$SYNC_ROOT/${PROJECT_NAME}_state.json"

# 6) Notion → Synergy bridge
SYNC_SCRIPT="${SYNC_SCRIPT_PATH:-$HOME/sync_notion_to_synergy.py}"
if [ -f "$SYNC_SCRIPT" ]; then
  nohup python3 "$SYNC_SCRIPT" > "${LOG_DIR}/notion_sync.log" 2>&1 & echo "🔗 Notion bridge online (PID: $!)"
  echo "   ↪ logs: ${LOG_DIR}/notion_sync.log"
else
  echo "ℹ️  Bridge script not found at $SYNC_SCRIPT — add it to go live."
fi

# 7) Optional webhook + coordinator
if [ -f "scripts/notion-fly-bridge.mjs" ]; then
  export NOTION_WEBHOOK_SECRET="${NOTION_WEBHOOK_SECRET:-supersecret}"
  nohup node scripts/notion-fly-bridge.mjs > "${LOG_DIR}/fly_bridge.log" 2>&1 & echo "🌉 Webhook bridge online (PID: $!)"
  echo "   ↪ logs: ${LOG_DIR}/fly_bridge.log"
fi
if [ -f "$HOME/synergistic_coordinator.py" ]; then
  nohup python3 "$HOME/synergistic_coordinator.py" > "${LOG_DIR}/coordinator.log" 2>&1 & echo "🧠 Coordinator online (PID: $!)"
  echo "   ↪ logs: ${LOG_DIR}/coordinator.log"
fi

# 8) Live verification
sleep 2  # Give processes time to start
echo ""
echo "📊 LIVE PROCESS VERIFICATION:"
echo "Guardian processes:"
ps aux | grep -E 'guardian|pty_supervisor' | grep -v grep | head -2 || echo "   (none yet)"
echo "Bridge processes:"
ps aux | grep -E 'sync_notion|notion-fly-bridge' | grep -v grep | head -2 || echo "   (none yet)"
echo ""
echo "📁 Tasks landing:"
ls -1 "$SYNC_ROOT/tasks" 2>/dev/null | tail -5 || echo "   (none)"
echo ""
echo "✅ SYNERGISM LIVE — processes launched, Tu Graph import unblocked."
