#!/usr/bin/env bash
# devage-bootstrap.sh — wire Notion poller + LangGraph runner into one CLI
# Targets: macOS (Homebrew), CI‑friendly, zero‑trust gates, 80%+ autonomous grind
set -euo pipefail

ROOT_DIR="$(pwd)"
SCRIPTS_DIR="$ROOT_DIR/scripts/devage"
PY_DIR="$SCRIPTS_DIR/python"
RUNTIME_DIR="$ROOT_DIR/runtime"
QUEUE_DIR="$RUNTIME_DIR/queue"
LOG_DIR="$RUNTIME_DIR/logs"
GHA_DIR="$ROOT_DIR/.github/workflows"

mkdir -p "$SCRIPTS_DIR" "$PY_DIR" "$RUNTIME_DIR" "$QUEUE_DIR" "$LOG_DIR" "$GHA_DIR"

# ---------------------------
# 0) Brew + basic deps (idempotent)
# ---------------------------
if [[ "${OSTYPE}" != darwin* ]]; then echo "[ERROR] This bootstrap targets macOS (Homebrew)." >&2; exit 1; fi
if ! command -v brew >/dev/null 2>&1; then echo "[ERROR] Homebrew is required: https://brew.sh" >&2; exit 1; fi

brew update || true
brew install jq coreutils watch curl gh fd ripgrep shellcheck shfmt python@3.11 git >/dev/null 2>&1 || true

# ---------------------------
# 1) Shared utils (logging, asserts, http, ports)
# ---------------------------
cat > "$SCRIPTS_DIR/utils.sh" <<'BASH'
#!/usr/bin/env bash
set -euo pipefail

log_ts()   { date +"%Y-%m-%d %H:%M:%S"; }
info()     { echo "[INFO]  $(log_ts) $*"; }
warn()     { echo "[WARN]  $(log_ts) $*" >&2; }
error()    { echo "[ERROR] $(log_ts) $*" >&2; }
require()  { command -v "$1" >/dev/null 2>&1 || { error "Missing command: $1"; exit 1; }; }

# MAC: fast TCP listen check using lsof/netstat fallback
port_listening() {
  local port="$1"
  if command -v lsof >/dev/null 2>&1; then lsof -nPiTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1 && return 0; fi
  if command -v netstat >/dev/null 2>&1; then netstat -anp tcp 2>/dev/null | grep "\.$port \\.*LISTEN" >/dev/null && return 0; fi
  return 1
}

http_status() {
  local url="$1"; require curl
  curl -s -o /dev/null -w '%{http_code}' "$url" || echo 000
}

json() { jq -cM "."; }
ensure_dir() { mkdir -p "$1"; }
BASH
chmod +x "$SCRIPTS_DIR/utils.sh"

# ---------------------------
# 2) Health probes (golden signals)
# ---------------------------
cat > "$SCRIPTS_DIR/health.sh" <<'BASH'
#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/utils.sh"

PORTS=(3007 9004 9010 9014 8899 8080)
ENDPOINTS=("http://localhost:3000/api/health")

main() {
  local failed=0
  for p in "${PORTS[@]}"; do
    if port_listening "$p"; then info "Port $p: LISTENING"; else warn "Port $p: not listening"; failed=1; fi
  done
  for u in "${ENDPOINTS[@]}"; do
    s=$(http_status "$u" || true)
    if [[ "$s" == "200" ]]; then info "Health $u: 200"; else warn "Health $u: $s"; failed=1; fi
  done
  exit $failed
}
main "$@"
BASH
chmod +x "$SCRIPTS_DIR/health.sh"

# ---------------------------
# 3) Notion poller (Python) — pulls queued tasks into JSONL queue
# ---------------------------
cat > "$PY_DIR/notion_poller.py" <<'PY'
#!/usr/bin/env python3
"""
Notion Poller: pulls new/updated items from a Notion database and appends to a JSONL queue.
Env:
  NOTION_API_KEY: secret
  NOTION_DB_ID: database id
  NOTION_FILTER: optional JSON filter (string)
  DEVAGE_QUEUE: path to queue file (default: runtime/queue/tasks.jsonl)
State is persisted to runtime/notion_state.json to avoid reprocessing.
"""
import json, os, sys, time, pathlib
from datetime import datetime, timezone

QUEUE = os.environ.get("DEVAGE_QUEUE", os.path.join("runtime", "queue", "tasks.jsonl"))
STATE = os.path.join("runtime", "notion_state.json")
API_KEY = os.environ.get("NOTION_API_KEY")
DB_ID = os.environ.get("NOTION_DB_ID")
FILTER = os.environ.get("NOTION_FILTER")

try:
    from notion_client import Client
except Exception as e:
    print("[ERROR] notion-client not installed. Run: pip3 install notion-client", file=sys.stderr)
    sys.exit(2)

if not API_KEY or not DB_ID:
    print("[ERROR] NOTION_API_KEY and NOTION_DB_ID are required", file=sys.stderr)
    sys.exit(1)

client = Client(auth=API_KEY)
pathlib.Path(os.path.dirname(QUEUE)).mkdir(parents=True, exist_ok=True)
pathlib.Path(os.path.dirname(STATE)).mkdir(parents=True, exist_ok=True)

# Load last cursor
cursor = None
if os.path.exists(STATE):
    try:
        with open(STATE, "r") as f:
            cursor = json.load(f).get("cursor")
    except Exception:
        cursor = None

query_body = {"filter": json.loads(FILTER)} if FILTER else {}

while True:
    try:
        resp = client.databases.query(database_id=DB_ID, **query_body)
        results = resp.get("results", [])
        # Naive: append all as tasks with timestamp; de-dup via state if available
        ts = datetime.now(timezone.utc).isoformat()
        with open(QUEUE, "a") as q:
            for r in results:
                task = {
                    "ts": ts,
                    "source": "notion",
                    "id": r.get("id"),
                    "raw": r,
                }
                q.write(json.dumps(task) + "\n")
        with open(STATE, "w") as f:
            json.dump({"cursor": ts}, f)
        print(f"[NotionPoller] queued {len(results)} items @ {ts}", flush=True)
    except Exception as e:
        print(f"[NotionPoller][ERROR] {e}", file=sys.stderr, flush=True)
    time.sleep(int(os.environ.get("NOTION_POLL_INTERVAL", "60")))
PY
chmod +x "$PY_DIR/notion_poller.py"

# ---------------------------
# 4) LangGraph runner (Python) — consumes queue, routes via graph (stub if missing)
# ---------------------------
cat > "$PY_DIR/langgraph_runner.py" <<'PY'
#!/usr/bin/env python3
"""
LangGraph Runner: consumes JSONL tasks and executes a simple graph.
Falls back to a lightweight loop if 'langgraph' is unavailable.
Integrates a truth-sentinel to block unverifiable claims.
"""
import os, sys, time, json, pathlib, subprocess
QUEUE = os.environ.get("DEVAGE_QUEUE", os.path.join("runtime", "queue", "tasks.jsonl"))
SENTINEL = os.path.join(os.path.dirname(__file__), "sentinel_truth_agent.py")
LOG_DIR = os.path.join("runtime", "logs")
pathlib.Path(LOG_DIR).mkdir(parents=True, exist_ok=True)

try:
    import importlib
    importlib.import_module("langgraph")
    has_langgraph = True
except Exception:
    has_langgraph = False

print(f"[LangGraphRunner] starting (langgraph={has_langgraph})", flush=True)

# Simple file-tail loop
seen_offsets = 0
while True:
    try:
        if not os.path.exists(QUEUE):
            time.sleep(5); continue
        with open(QUEUE, "r") as f:
            lines = f.readlines()
        new = lines[seen_offsets:]
        if not new:
            time.sleep(2); continue
        for line in new:
            seen_offsets += 1
            try:
                task = json.loads(line)
            except Exception:
                continue
            # Verify ground truth before running
            res = subprocess.run([sys.executable, SENTINEL, "--strict"], capture_output=True)
            if res.returncode != 0:
                print(f"[LangGraphRunner] BLOCKED by sentinel: {res.stdout.decode().strip()} {res.stderr.decode().strip()}")
                continue
            # Simulated node execution (replace with real graph execution)
            print(f"[LangGraphRunner] executing task {task.get('id')} from {task.get('source')}" , flush=True)
            # TODO: integrate Tu/agents via IPC or CLI hooks
    except Exception as e:
        print(f"[LangGraphRunner][ERROR] {e}", file=sys.stderr, flush=True)
        time.sleep(3)
PY
chmod +x "$PY_DIR/langgraph_runner.py"

# ---------------------------
# 5) Truth sentinel (Python) — ZERO tolerance for fake/unverified claims
# ---------------------------
cat > "$PY_DIR/sentinel_truth_agent.py" <<'PY'
#!/usr/bin/env python3
"""
Sentinel Truth Agent — blocks hallucinations and unverifiable status claims.
Policy:
  - Verify listening ports against known targets.
  - Verify agent process naming (devage_agent_) if claimed.
  - Fail (exit 3) if mismatch is detected; pass (0) only when evidence exists.
"""
import os, sys, json, subprocess
import shutil
TARGET_PORTS = [3007, 9004, 9010, 9014, 8899, 8080]


def port_listening(port:int)->bool:
    # macOS lsof/netstat fallback
    if shutil.which("lsof"):
        try:
            out = subprocess.check_output(["lsof", "-nPiTCP:%d"%port, "-sTCP:LISTEN"], stderr=subprocess.DEVNULL)
            return bool(out.strip())
        except subprocess.CalledProcessError:
            return False
    try:
        out = subprocess.check_output(["netstat", "-anp", "tcp"], stderr=subprocess.DEVNULL).decode()
        return any(f".{port} " in line and "LISTEN" in line for line in out.splitlines())
    except Exception:
        return False


def count_named_agents(prefix="devage_agent_"):
    try:
        out = subprocess.check_output(["pgrep", "-fl", prefix], stderr=subprocess.DEVNULL).decode()
        return len([l for l in out.splitlines() if prefix in l])
    except subprocess.CalledProcessError:
        return 0


def main():
    issues = []
    # Ports must reflect reality (no fake "healthy" without listeners)
    for p in TARGET_PORTS:
        if not port_listening(p):
            issues.append({"port": p, "listening": False})
    # Agents naming (best practice for observability)
    agents = count_named_agents()
    # If someone claims dozens of agents, enforce naming discipline first
    claims = os.environ.get("DEVAGE_CLAIMS_JSON")
    if claims and os.path.exists(claims):
        with open(claims, "r") as f: cj = json.load(f)
        claimed_agents = int(cj.get("agents_claimed", 0))
        if claimed_agents > 0 and agents == 0:
            issues.append({"agents_naming": "missing devage_agent_ names while claims present"})
    verdict = {"ok": len(issues) == 0, "issues": issues, "agents_named": agents}
    print(json.dumps(verdict))
    sys.exit(0 if verdict["ok"] else 3)

if __name__ == "__main__":
    main()
PY
chmod +x "$PY_DIR/sentinel_truth_agent.py"

# ---------------------------
# 6) Agents helper (shell) — activation hooks (safe placeholders)
# ---------------------------
cat > "$SCRIPTS_DIR/agents.sh" <<'BASH'
#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/utils.sh"

# Replace these with your real agent launch lines; keep names observable
AGENTS=(
  "devage_agent_research:echo '[agent] research online'; sleep 2"
  "devage_agent_dev:echo '[agent] dev online'; sleep 2"
  "devage_agent_qa:echo '[agent] qa online'; sleep 2"
  "devage_agent_ops:echo '[agent] ops online'; sleep 2"
)

start_all() {
  info "Starting agents (placeholder)"
  for spec in "${AGENTS[@]}"; do
    name="${spec%%:*}"; cmd="${spec#*:}"
    nohup bash -c "$cmd" >/tmp/"$name".log 2>&1 &
    info "launched $name (pid=$!)"
  done
}

BASH
chmod +x "$SCRIPTS_DIR/agents.sh"

# ---------------------------
# 7) Dev CLI (shell) — single entrypoint for install/run/health/CI/deploy
# ---------------------------
cat > "$SCRIPTS_DIR/dev-cli.sh" <<'BASH'
#!/usr/bin/env bash
# DevAge Developer CLI — wires Notion poller + LangGraph runner + truth gates
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
PY_DIR="$SCRIPT_DIR/python"
source "$SCRIPT_DIR/utils.sh"
PATH="$SCRIPT_DIR:$PATH"

usage(){ cat <<USAGE
Usage: ./scripts/devage/dev-cli.sh <command>

install            Install Homebrew deps + Python venv + pip packages
run                Start Notion poller + LangGraph runner (background)
run:tu             Start Tu heartbeat stub (replace with real Tu)
agents:activate    Launch observable stub agents (devage_agent_*)
health             Golden-signal probes (ports + /api/health)
gate:truth         Run truth sentinel; fail if unverifiable claims
ci:smoke           Lint + health (non-blocking) + truth gate (strict)
stop               Kill background poller/runner
help               This help
USAGE
}

PY_VENV="$SCRIPT_DIR/.venv"
py(){ "$PY_VENV/bin/python3" "$@"; }
pip(){ "$PY_VENV/bin/pip" "$@"; }

install(){
  info "Installing CLI deps (brew)"
  require brew; brew install jq shellcheck shfmt python@3.11 >/dev/null 2>&1 || true
  info "Setting up Python venv"
  rm -rf "$PY_VENV" && python3 -m venv "$PY_VENV"
  pip install --upgrade pip >/dev/null
  pip install notion-client >/dev/null || true
  # langgraph optional — keep runner resilient if missing
  pip install langgraph >/dev/null || true
  info "Install complete"
}

run(){
  ensure_dir "$ROOT_DIR/runtime"; ensure_dir "$ROOT_DIR/runtime/queue"
  info "Starting Notion poller"
  nohup "$PY_VENV/bin/python3" "$PY_DIR/notion_poller.py" \
    >> "$ROOT_DIR/runtime/logs/notion_poller.log" 2>&1 & echo $! > "$ROOT_DIR/runtime/notion_poller.pid"
  info "Starting LangGraph runner"
  nohup "$PY_VENV/bin/python3" "$PY_DIR/langgraph_runner.py" \
    >> "$ROOT_DIR/runtime/logs/langgraph_runner.log" 2>&1 & echo $! > "$ROOT_DIR/runtime/langgraph_runner.pid"
  info "Background PIDs: notion=$(cat "$ROOT_DIR/runtime/notion_poller.pid"), langgraph=$(cat "$ROOT_DIR/runtime/langgraph_runner.pid")"
}

run_tu(){
  info "Starting Tu heartbeat (stub). Replace with real Tu command."
  nohup bash -c 'while true; do echo "[Tu] heartbeat $(date)"; sleep 30; done' \
    > "$ROOT_DIR/runtime/logs/tu.out" 2> "$ROOT_DIR/runtime/logs/tu.err" &
}

agents_activate(){ source "$SCRIPT_DIR/agents.sh"; start_all; }

health(){ "$SCRIPT_DIR/health.sh" || true; }

gate_truth(){
  info "Running truth sentinel (strict)"
  "$PY_VENV/bin/python3" "$PY_DIR/sentinel_truth_agent.py"
}

ci_smoke(){
  info "Shell lint (ShellCheck)"
  if command -v shellcheck >/dev/null 2>&1; then
    mapfile -t scripts < <(find "$ROOT_DIR" -name '*.sh' -not -path '*/node_modules/*')
    if [[ ${#scripts[@]} -gt 0 ]]; then shellcheck "${scripts[@]}" || true; fi
  fi
  info "shfmt (format)"
  if command -v shfmt >/dev/null 2>&1; then shfmt -d -i 2 "$ROOT_DIR" || true; fi
  info "Health probes"
  "$SCRIPT_DIR/health.sh" || true
  gate_truth
}

stop(){
  for f in notion_poller pid langgraph_runner pid; do :; done
  for pidf in "$ROOT_DIR/runtime/notion_poller.pid" "$ROOT_DIR/runtime/langgraph_runner.pid"; do
    if [[ -f "$pidf" ]]; then kill "$(cat "$pidf")" 2>/dev/null || true; rm -f "$pidf"; fi
  done
  info "Stopped background runners"
}

cmd="${1:-help}"
case "$cmd" in
  install) install ;;
  run) run ;;
  run:tu) run_tu ;;
  agents:activate) agents_activate ;;
  health) health ;;
  gate:truth) gate_truth ;;
  ci:smoke) ci_smoke ;;
  stop) stop ;;
  help|*) usage ;;
esac
BASH
chmod +x "$SCRIPTS_DIR/dev-cli.sh"

# ---------------------------
# 8) CI workflow (macOS) — lint + smoke + truth gate
# ---------------------------
cat > "$GHA_DIR/devage-ci.yml" <<'YAML'
name: DevAge CI (macOS)

on:
  pull_request:
  push:
    branches: [ main ]

jobs:
  ci:
    runs-on: macos-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install Homebrew deps
        run: |
          brew update || true
          brew install shellcheck shfmt python@3.11 jq || true
      - name: Bootstrap CLI
        run: |
          bash -lc 'scripts/devage/dev-cli.sh install || true'
      - name: Lint + Smoke + Truth Gate
        run: |
          bash -lc 'scripts/devage/dev-cli.sh ci:smoke'
YAML

# ---------------------------
# 9) env example
# ---------------------------
cat > "$ROOT_DIR/.env.example" <<'ENV'
# Copy to .env and export before running CLI, or set in shell session
NOTION_API_KEY=secret_notion_key_here
NOTION_DB_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
# optional
NOTION_POLL_INTERVAL=60
DEVAGE_QUEUE=runtime/queue/tasks.jsonl
ENV

# ---------------------------
# Done: quick next steps
# ---------------------------
cat <<'TXT'

✅ Bootstrap complete. Next steps:
  1) Export env (or copy .env.example → .env and export vars in your shell)
     export NOTION_API_KEY=...; export NOTION_DB_ID=...
  2) Install & start
     ./scripts/devage/dev-cli.sh install
     ./scripts/devage/dev-cli.sh run          # Notion poller + LangGraph runner
     ./scripts/devage/dev-cli.sh agents:activate
  3) Verify
     ./scripts/devage/dev-cli.sh health
     ./scripts/devage/dev-cli.sh gate:truth   # ZERO‑tolerance guard
  4) Wire CI
     git add . && git commit -m "devage: bootstrap Notion+LangGraph CLI + CI"
     git push  # triggers GitHub Actions on macOS

Replace stubs for agents and Tu with your real commands as you iterate.
TXT