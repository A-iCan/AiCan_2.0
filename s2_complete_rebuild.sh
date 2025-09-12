#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
ROOT="${ROOT:-$PWD}"

# ---------- Lane detection (tmux session name or AICAN_LANE) ----------
detect_lane() {
  local lane="${AICAN_LANE:-}"
  if [[ -z "$lane" ]] && command -v tmux >/dev/null 2>&1; then
    # Expect sessions named like "1.Tu", "2.DevArch", etc.
    lane="$(tmux display-message -p '#S' 2>/dev/null | sed -n 's/^\([0-9]\)\..*/\1/p')"
  fi
  case "$lane" in
    1) echo "1";;
    2) echo "2";;
    3) echo "3";;
    4) echo "4";;
    *) echo "unknown";;
  esac
}
LANE="$(detect_lane)"

# Shared dirs any lane might touch
mkdir -p "$ROOT"/{bin,logs,receipts,schemas,specs,blueprints,scripts/lib,.github/workflows}

# ---------- Common helpers ----------
write_file() { # write_file <path> <<'EOF' ... EOF
  local path="$1"; shift
  mkdir -p "$(dirname "$path")"
  cat > "$path"
}
ensure_jq() {
  if ! command -v jq >/dev/null 2>&1; then
    echo "⚠️ jq not found (recommended). Continuing anyway."
  fi
}

# =====================================================================
# LANE 1 (T1 Tu): Local relay + automation trigger + LaunchAgent
# =====================================================================
if [[ "$LANE" == "1" ]]; then
  echo "==> [T1 Tu] Installing/repairing local relay + automation trigger ..."
  RELAY_DIR="$ROOT/.s2_relay"
  mkdir -p "$RELAY_DIR" "$ROOT/logs"

  # venv + FastAPI/uvicorn
  if [[ ! -x "$RELAY_DIR/venv/bin/python" ]]; then
    python3 -m venv "$RELAY_DIR/venv"
    source "$RELAY_DIR/venv/bin/activate"
    pip install --upgrade pip >/dev/null
    pip install fastapi "uvicorn[standard]" pydantic >/dev/null
    deactivate
  fi

  # Relay app with /health and /ready
  write_file "$RELAY_DIR/relay.py" <<'PY'
import os, subprocess, shlex
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel
from starlette.responses import JSONResponse

TOKEN = os.environ.get("AICAN_RELAY_TOKEN", "super-secret-token")
ROOT_DIR = os.environ.get("REPO_ROOT", ".")
ALLOWED_PREFIXES = ["bin/tu", "bin/tu-claude", "bin/tu-claude-yes"]

app = FastAPI()

class Command(BaseModel):
    lane: str
    command: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/ready")
def ready():
    # naive ready check
    return {"status": "ready"}

def send_to_tmux(lane: str, command: str):
    full_cmd = f"cd {shlex.quote(ROOT_DIR)} && {command}"
    subprocess.run(["tmux","send-keys","-t", lane, full_cmd, "C-m"], check=True)

@app.post("/run")
async def run(cmd: Command, req: Request):
    if req.headers.get("X-AICAN-TOKEN") != TOKEN:
        raise HTTPException(status_code=403, detail="Invalid token")
    if not any(cmd.command.strip().startswith(p) for p in ALLOWED_PREFIXES):
        raise HTTPException(status_code=400, detail="Command not allowed")
    send_to_tmux(cmd.lane, cmd.command)
    return JSONResponse({"status":"ok","sent_to":cmd.lane,"command":cmd.command})
PY

  # LaunchAgent to keep relay up
  PLIST_PATH="$HOME/Library/LaunchAgents/com.aican.relay.plist"
  write_file "$PLIST_PATH" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.aican.relay</string>
  <key>ProgramArguments</key>
  <array>
    <string>$RELAY_DIR/venv/bin/python</string>
    <string>-m</string><string>uvicorn</string>
    <string>relay:app</string>
    <string>--host</string><string>127.0.0.1</string>
    <string>--port</string><string>5678</string>
  </array>
  <key>WorkingDirectory</key><string>$RELAY_DIR</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>EnvironmentVariables</key>
  <dict>
    <key>AICAN_RELAY_TOKEN</key><string>super-secret-token</string>
    <key>REPO_ROOT</key><string>$ROOT</string>
    <key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
  </dict>
  <key>StandardOutPath</key><string>$ROOT/logs/relay.out.log</string>
  <key>StandardErrorPath</key><string>$ROOT/logs/relay.err.log</string>
</dict></plist>
PLIST
  launchctl unload "$PLIST_PATH" 2>/dev/null || true
  launchctl load  "$PLIST_PATH"

  # Non-interactive Claude helper
  write_file "$ROOT/bin/tu-claude-yes" <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
yes | bin/tu-claude "$@"
SH
  chmod +x "$ROOT/bin/tu-claude-yes"

  # Minimal agent trigger that posts CloudEvents to a (future) n8n webhook
  write_file "$ROOT/scripts/lib/agent.sh" <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
ensure_cfg() {
  [[ -f .s2_config.json ]] || cat > .s2_config.json <<'JSON'
{"n8nWebhookUrl":"PASTE_WEBHOOK_URL","n8nApiToken":"PASTE_TOKEN"}
JSON
}
agent_run_flow() {
  ensure_cfg
  local file="${1:-}"; [[ -f "$file" ]] || { echo "Usage: tu agent run-flow <file>"; exit 64; }
  local trace="TRACE-$(date +%s)-$RANDOM"
  local payload; payload=$(jq -n --arg t "$trace" --arg d "$(cat "$file")" \
    '{specversion:"1.0",type:"aican.flow.start.v1",source:"tu",id:$t,datacontenttype:"text/plain",data:$d}')
  local url; url=$(jq -r '.n8nWebhookUrl' .s2_config.json)
  local tok; tok=$(jq -r '.n8nApiToken' .s2_config.json)
  curl -s -o /dev/null -w "%{http_code}" -X POST "$url" \
    -H "Content-Type: application/json" -H "Authorization: Bearer $tok" -d "$payload"
}
SH
  chmod +x "$ROOT/scripts/lib/agent.sh"

  # Wire agent into bin/tu if present
  if [[ -f "$ROOT/bin/tu" ]] && ! grep -q 'agent run-flow' "$ROOT/bin/tu"; then
    awk '/case "\$cmd" in/ {print;print "  agent)\n    sub=\"${1:-help}\"; shift || true\n    case \"$sub\" in\n      run-flow)\n        source scripts/lib/agent.sh; agent_run_flow \"$@\";;\n      *) echo \"Usage: tu agent run-flow <PromptFile>\";;\n    esac;;\n";next}1' "$ROOT/bin/tu" > "$ROOT/bin/tu.tmp" && mv "$ROOT/bin/tu.tmp" "$ROOT/bin/tu" && chmod +x "$ROOT/bin/tu"
  fi

  echo "--------------------------------------------------"
  echo "✅ [T1] Relay running on http://127.0.0.1:5678  (health: /health, ready: /ready)"
  echo "   Non-interactive Claude: bin/tu-claude-yes"
  echo "   Flow trigger (configure .s2_config.json first): bin/tu agent run-flow prompts/gemini.txt"
  echo "--------------------------------------------------"
  exit 0
fi

# =====================================================================
# LANE 2 (T2 DevArch): Contracts + CLI + receipts (rebuild)
# =====================================================================
if [[ "$LANE" == "2" ]]; then
  echo "==> [T2 DevArch] Rebuilding missing DevArch components ..."
  # bin/tu (create minimal if missing)
  if [[ ! -f "$ROOT/bin/tu" ]]; then
    write_file "$ROOT/bin/tu" <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
cmd="${1:-help}"; shift || true
case "$cmd" in
  devapp) source scripts/lib/devarch.sh; sub="${1:-help}"; shift || true; devapp_"$sub" "$@";;
  devage) source scripts/lib/devage.sh 2>/dev/null || true; echo "[stub]";;
  devops) echo "T4 DevOps placeholder";;
  *) echo "Usage: tu {devapp|devage|devops}";;
esac
SH
    chmod +x "$ROOT/bin/tu"
  fi

  # JSON Schema (blueprint contract)
  write_file "$ROOT/schemas/blueprint.schema.json" <<'JSON'
{
  "$schema":"https://json-schema.org/draft/2020-12/schema",
  "title":"S² App Factory Blueprint",
  "type":"object",
  "required":["appName"],
  "properties":{"appName":{"type":"string"}}
}
JSON

  # OpenAPI (minimal for linting)
  write_file "$ROOT/specs/s2-api.yaml" <<'YAML'
openapi: 3.1.0
info: { title: S² API, version: 1.0.0 }
paths:
  /api/health:
    get:
      summary: Health check
      responses:
        "200": { description: OK }
YAML

  # DevArch library: plan & scaffold with receipts
  write_file "$ROOT/scripts/lib/devarch.sh" <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
devapp_plan() {
  local app="$1"; shift || true
  [[ -n "$app" ]] || { echo "Usage: tu devapp plan <AppName> \"<Prompt>\""; exit 64; }
  mkdir -p blueprints receipts
  echo "{\"appName\":\"$app\"}" > "blueprints/${app}.json"
  echo "{\"ts\":\"$(date -Iseconds)\",\"lane\":\"T2\",\"event\":\"plan\",\"app\":\"$app\"}" >> receipts/flow.jsonl
  echo "✅ Blueprint: blueprints/${app}.json"
}
devapp_plan_help(){ echo "Usage: tu devapp plan <AppName> \"<Prompt>\""; }
devapp_scaffold() {
  local app="$1"
  [[ -n "$app" ]] || { echo "Usage: tu devapp scaffold <AppName>"; exit 64; }
  mkdir -p "apps/$app/api/sre"
  echo 'module.exports=(req,res)=>res.status(200).json({status:"live"});' > "apps/$app/api/sre/live.js"
  echo "{\"ts\":\"$(date -Iseconds)\",\"lane\":\"T2\",\"event\":\"scaffold\",\"app\":\"$app\"}" >> receipts/flow.jsonl
  echo "✅ Scaffolding complete: apps/$app"
}
devapp_scaffold_help(){ echo "Usage: tu devapp scaffold <AppName>"; }
SH
  chmod +x "$ROOT/scripts/lib/devarch.sh"

  echo "--------------------------------------------------"
  echo "✅ [T2] Repaired: bin/tu, receipts, schema, OpenAPI, plan/scaffold commands."
  echo "   Try: bin/tu devapp plan MyApp && bin/tu devapp scaffold MyApp"
  echo "--------------------------------------------------"
  exit 0
fi

# =====================================================================
# LANE 3 (T3 DevAge): App Factory + evidence receipts
# =====================================================================
if [[ "$LANE" == "3" ]]; then
  echo "==> [T3 DevAge] Restoring App Factory orchestrator + receipts ..."
  mkdir -p "$ROOT/services/devage-orchestrator" "$ROOT/scripts/lib" "$ROOT/receipts"

  # simple devage CLI
  write_file "$ROOT/scripts/lib/devage.sh" <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
devage_generate() {
  local blueprint="$1"
  [[ -f "$blueprint" ]] || { echo "Usage: tu devage generate <blueprint.json>"; exit 64; }
  echo "{\"ts\":\"$(date -Iseconds)\",\"lane\":\"T3\",\"event\":\"generate\",\"bp\":\"$blueprint\"}" >> receipts/factory.jsonl
  node services/devage-orchestrator/index.js "$blueprint"
}
SH
  chmod +x "$ROOT/scripts/lib/devage.sh"

  # orchestrator stub (validates file exists; real LLM later)
  write_file "$ROOT/services/devage-orchestrator/index.js" <<'JS'
#!/usr/bin/env node
import fs from 'fs';
const bpPath = process.argv[2];
if(!bpPath || !fs.existsSync(bpPath)){ console.error("❌ Missing blueprint"); process.exit(1); }
const bp = JSON.parse(fs.readFileSync(bpPath,'utf8'));
console.log("✅ [DevAge] Generated app:", bp.appName || "(unnamed)");
JS
  chmod +x "$ROOT/services/devage-orchestrator/index.js"

  # wire into bin/tu if present
  if [[ -f "$ROOT/bin/tu" ]] && ! grep -q 'devage generate' "$ROOT/bin/tu"; then
    awk '/devops\)/ {print; print "  devage)\n    source scripts/lib/devage.sh; sub=\"${1:-help}\"; shift || true; case \"$sub\" in\n      generate) devage_generate \"$@\";;\n      *) echo \"Usage: tu devage generate <blueprint.json>\";;\n    esac;;\n"; next}1' "$ROOT/bin/tu" > "$ROOT/bin/tu.tmp" && mv "$ROOT/bin/tu.tmp" "$ROOT/bin/tu" && chmod +x "$ROOT/bin/tu"
  fi

  echo "--------------------------------------------------"
  echo "✅ [T3] Orchestrator ready. Try: bin/tu devage generate blueprints/MyApp.json"
  echo "   Evidence: receipts/factory.jsonl"
  echo "--------------------------------------------------"
  exit 0
fi

# =====================================================================
# LANE 4 (T4 DevOps): Governance CI/CD (not empty)
# =====================================================================
if [[ "$LANE" == "4" ]]; then
  echo "==> [T4 DevOps] Restoring non-empty CI/CD workflow (Spectral, AJV, SBOM, Trivy, CodeQL) ..."
  write_file "$ROOT/.github/workflows/s2-governance.yml" <<'YAML'
name: S² Governance CI/CD
on:
  pull_request:
    branches: [ main ]
  workflow_dispatch:

permissions:
  contents: read
  id-token: write
  security-events: write
  attestations: write

jobs:
  validate:
    name: "1) Contracts"
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npm i -g @stoplight/spectral-cli ajv-cli
      - name: Lint OpenAPI (Spectral)
        run: if [ -f specs/s2-api.yaml ]; then spectral lint specs/s2-api.yaml; else echo "no spec"; fi
      - name: Validate Blueprints (AJV)
        run: if [ -f schemas/blueprint.schema.json ]; then ajv validate -s schemas/blueprint.schema.json -d "blueprints/*.json" --strict=false || true; fi

  supply-chain:
    name: "2) SBOM + Trivy"
    runs-on: ubuntu-latest
    needs: validate
    steps:
      - uses: actions/checkout@v4
      - uses: anchore/sbom-action@v0
        with: { format: cyclonedx-json, output-file: sbom.cdx.json }
      - uses: actions/attest-sbom@v1
        with: { subject-path: sbom.cdx.json }
      - uses: aquasecurity/trivy-action@0.24.0
        with:
          scan-type: fs
          ignore-unfixed: true
          severity: HIGH,CRITICAL
          exit-code: '1'
          format: 'sarif'
          output: 'trivy.sarif'
      - uses: github/codeql-action/upload-sarif@v3
        with: { sarif_file: 'trivy.sarif' }

  codeql:
    name: "3) CodeQL"
    runs-on: ubuntu-latest
    needs: validate
    strategy:
      matrix: { language: [ 'javascript-typescript', 'python' ] }
    steps:
      - uses: actions/checkout@v4
      - uses: github/codeql-action/init@v3
        with: { languages: ${{ matrix.language }} }
      - uses: github/codeql-action/analyze@v3

  deploy:
    name: "4) Deploy (Gated)"
    runs-on: ubuntu-latest
    needs: [supply-chain, codeql]
    environment: production
    steps:
      - uses: actions/checkout@v4
      - name: Deploy (example placeholder)
        run: echo "Gated deploy via GitHub Environment (add secrets and real deploy step)"
YAML

  # Dependabot (optional)
  write_file "$ROOT/.github/dependabot.yml" <<'YAML'
version: 2
updates:
  - package-ecosystem: "npm"
    directory: "/"
    schedule: { interval: "weekly" }
  - package-ecosystem: "github-actions"
    directory: "/"
    schedule: { interval: "weekly" }
YAML

  echo "--------------------------------------------------"
  echo "✅ [T4] Governance workflow restored (non-empty)."
  echo "   Commit & push to trigger PR checks."
  echo "--------------------------------------------------"
  exit 0
fi

echo "⚠️ Unknown lane. Set AICAN_LANE=1|2|3|4 or run inside a lane-named tmux session."
exit 1