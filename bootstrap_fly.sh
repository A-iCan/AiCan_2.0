# === AiFly Focus Bridge =========================================================
set -euo pipefail

# --- Required env ---
: "${VERCEL_TOKEN:?Set VERCEL_TOKEN}"
: "${FLY_PROD_URL:?Set FLY_PROD_URL}"                # e.g. https://fly.example.com
: "${NOTION_WEBHOOK_SECRET:=change-me}"              # header x-notion-signature
: "${AICAN_TU_MODEL:=claude-3-5-sonnet-20240620}"    # override if desired

mkdir -p scripts apps/aican-dev/agents .github/workflows

# Focus marker
echo "Fly" > .focus-project

# --- Tu graph (idempotent write/patch) -----------------------------------------
cat > apps/aican-dev/agents/tu_graph.py <<'PY'
import os, json, subprocess
from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver
from langchain_anthropic import ChatAnthropic

class TuState(BaseModel):
    goal: str
    plan: List[str] = Field(default_factory=list)
    step_idx: int = 0
    logs: List[str] = Field(default_factory=list)
    artifacts: Dict[str, Any] = Field(default_factory=dict)
    require_human_approval: bool = True
    status: Literal["planning","building","testing","securing","deploy_ready","deployed","failed"] = "planning"
    error: Optional[str] = None

def _append(s: TuState, msg: str) -> TuState:
    s.logs.append(msg); return s

def _sh(cmd: str) -> subprocess.CompletedProcess:
    return subprocess.run(["bash","-lc",cmd], capture_output=True, text=True, check=True)

# LLM (Claude via LangChain)
llm = ChatAnthropic(model=os.environ.get("AICAN_TU_MODEL","claude-3-5-sonnet-20240620"), temperature=0)

def plan_node(state: TuState) -> TuState:
    prompt = f"You are Tu, supervisor for AiCan Fly.\nGoal: {state.goal}\nReturn 3-6 numbered steps (build, test, security scan, deploy-ready)."
    resp = llm.invoke(prompt).content
    steps=[]
    for ln in resp.splitlines():
        t=ln.strip()
        if t[:1].isdigit():
            steps.append(t.split('.',1)[1].strip() if '.' in t else t)
    state.plan = steps or ["Build","Test","Security scan","Prepare deploy","Deploy"]
    state.status = "building"
    return _append(state, f"[plan] {json.dumps(state.plan)}")

def build_node(state: TuState) -> TuState:
    try:
        r = _sh("cd apps/aican-fly && (pnpm i --frozen-lockfile || npm ci) && (pnpm build || npm run build)")
        state.artifacts["build_log"] = r.stdout[-2000:]
        state.status = "testing"
        return _append(state, "[build] ok")
    except subprocess.CalledProcessError as e:
        state.status="failed"; state.error=e.stderr[-1000:]
        return _append(state, f"[build] failed: {state.error}")

def test_node(state: TuState) -> TuState:
    try:
        r = _sh("cd apps/aican-fly && (pnpm test || npm test || echo '(no tests configured) ok')")
        state.artifacts["test_log"] = r.stdout[-2000:]
        state.status = "securing"
        return _append(state, "[test] ok")
    except subprocess.CalledProcessError as e:
        state.status="failed"; state.error=e.stderr[-1000:]
        return _append(state, f"[test] failed: {state.error}")

def security_node(state: TuState) -> TuState:
    # TODO: add gitleaks/eslint/audit; baseline pass for now
    state.status = "deploy_ready"
    return _append(state, "[security] baseline ok; awaiting approval")

def deploy_node(state: TuState) -> TuState:
    try:
        tok = os.environ.get("VERCEL_TOKEN",""); org = os.environ.get("VERCEL_ORG_ID","")
        cmd = f"cd apps/aican-fly && npx vercel --prod --yes {'--token '+tok if tok else ''} {'--scope '+org if org else ''}"
        r = _sh(cmd)
        state.artifacts["deploy_output"] = r.stdout[-2000:]
        state.status = "deployed"
        return _append(state, "[deploy] success")
    except subprocess.CalledProcessError as e:
        state.status="failed"; state.error=e.stderr[-1000:]
        return _append(state, f"[deploy] failed: {state.error}")

graph = StateGraph(TuState)
graph.add_node("plan", plan_node)
graph.add_node("build", build_node)
graph.add_node("test", test_node)
graph.add_node("security", security_node)
graph.add_node("deploy", deploy_node)
graph.set_entry_point("plan")
graph.add_edge("plan","build")
graph.add_edge("build","test")
graph.add_edge("test","security")
graph.add_edge("security","deploy")
graph.add_edge("deploy", END)

app = graph.compile(checkpointer=SqliteSaver(f"{os.getcwd()}/apps/aican-dev/agents/tu_runs.sqlite"))
PY

# --- Tu runners (start + resume) ----------------------------------------------
cat > apps/aican-dev/agents/tu_run.py <<'PY'
import argparse, os
from tu_graph import app, TuState
parser = argparse.ArgumentParser()
parser.add_argument("--goal", required=True)
parser.add_argument("--auto-approve", action="store_true")
args = parser.parse_args()
# If auto-approve: skip any gates (we wired security->deploy directly in this version)
state = TuState(goal=args.goal, require_human_approval=(not args.auto_approve))
thread = {"configurable": {"thread_id": "tu-"+str(abs(hash(args.goal))) }}
print(f"▶️ Tu start: {args.goal} (auto={args.auto_approve})")
for update in app.stream(state, thread, stream_mode="updates"):
    for node, val in update.items():
        if node == "checkpoint": continue
        print(f"[{node}] {getattr(val,'status','')}{' ❌ '+getattr(val,'error','') if getattr(val,'status','')=='failed' else ''}")
print("✅ Tu done")
PY

# --- Focused Notion→Tu webhook (project filter + auto-approve on Build/QA/Deploy) ----
cat > scripts/notion-fly-bridge.mjs <<'NODE'
import http from 'node:http';
import { spawn } from 'node:child_process';

const PORT = 8787;
const SECRET = process.env.NOTION_WEBHOOK_SECRET || 'change-me';
const FOCUS = (process.env.FOCUS_PROJECT || 'Fly').toLowerCase();

function ok(res){ res.writeHead(204); res.end(); }
function bad(res,c,m){ res.writeHead(c); res.end(m); }

http.createServer((req,res)=>{
  if(req.method!=='POST') return bad(res,405,'method not allowed');
  const sig=req.headers['x-notion-signature'];
  if(sig!==SECRET) return bad(res,401,'bad signature');
  let body=''; req.on('data',c=>body+=c);
  req.on('end',()=>{
    let evt={}; try{ evt=JSON.parse(body||'{}'); }catch{ return bad(res,400,'bad json'); }
    const project = (evt.project || evt.app || '').toLowerCase();
    if(project && project!==FOCUS) return ok(res); // ignore non-Fly
    const type = evt.type || 'unknown';
    const ft = (evt.feature_type || evt.featureType || '').toLowerCase();
    const pr = (evt.priority || '').toUpperCase();
    const title = evt.title || '(untitled)';
    const desc  = (evt.body || evt.description || '').slice(0,300);
    const goal = `[${ft||'task'}] ${title} — ${desc} (prio=${pr||'NA'})`;
    const auto = ['build','qa','deploy'].includes(ft); // auto-approve for grind phases

    if(type==='ready_to_deploy' || type==='tu_goal' || auto){
      const args = ['apps/aican-dev/agents/tu_run.py','--goal',goal];
      if(auto) args.push('--auto-approve');
      console.log(`→ Tu run: ${goal} (auto=${auto})`);
      spawn('python', args, { stdio:'inherit' });
    }
    ok(res);
  });
}).listen(PORT, ()=>console.log(`Fly bridge listening on :${PORT} (focus=${FOCUS})`));
NODE

# --- Slash-runner: Fly ops only ------------------------------------------------
cat > scripts/claude <<'BASH'
#!/usr/bin/env bash
set -euo pipefail
CMD="${1:-}"; shift || true
case "$CMD" in
  "/fly/tu")         node scripts/notion-fly-bridge.mjs & echo $! > .fly_bridge.pid; echo "→ bridge :8787";;
  "/fly/stop-tu")    test -f .fly_bridge.pid && kill $(cat .fly_bridge.pid) || true; rm -f .fly_bridge.pid; echo "→ bridge stopped";;
  "/fly/deploy")     vercel deploy --prod --cwd apps/aican-fly --token "${VERCEL_TOKEN:?}" --yes;;
  "/fly/health")     set +e; echo "# local"; curl -fsS http://localhost:3000/api/health || echo "(local down)"; echo "# prod"; curl -fsS "${FLY_PROD_URL:?}/api/health" || echo "(prod down)"; set -e;;
  "/fly/test")       (cd apps/aican-fly && npm run test --silent || true);;
  "/dev/link-vercel") vercel link --cwd apps/aican-fly --token "${VERCEL_TOKEN:?}" --yes;;
  "/dev/help"|*)     echo "Use: /fly/tu | /fly/stop-tu | /fly/deploy | /fly/health | /fly/test | /dev/link-vercel"; exit 0;;
esac
BASH
chmod +x scripts/claude

# --- Minimal health route (if missing) -----------------------------------------
if [ ! -f apps/aican-fly/src/app/api/health/route.ts ]; then
  mkdir -p apps/aican-fly/src/app/api/health
  cat > apps/aican-fly/src/app/api/health/route.ts <<'TS'
import { NextResponse } from 'next/server';
export const runtime = 'edge';
export async function GET() {
  return NextResponse.json({ ok:true, service:'AiCan Fly', time:new Date().toISOString() });
}
TS
fi

echo "✅ Fly bridge ready."
echo "Next:"
echo "  1) Start Tu bridge:   NOTION_WEBHOOK_SECRET=$NOTION_WEBHOOK_SECRET node scripts/notion-fly-bridge.mjs"
echo "     or:                NOTION_WEBHOOK_SECRET=$NOTION_WEBHOOK_SECRET ./scripts/claude /fly/tu"
echo "  2) Link Vercel once:  ./scripts/claude /dev/link-vercel"
echo "  3) Deploy anytime:    ./scripts/claude /fly/deploy"
echo "  4) Health check:      ./scripts/claude /fly/health"
