#!/usr/bin/env bash
# S² Lane Bootstrap v7.5 — T3 (DevAge) / T4 (DevOps) + GPS + Mandatory Smoke
# Paste into Terminal 3 (then paste again into Terminal 4). It patches per lane.

set -Eeuo pipefail

ROOT="${REPO_ROOT:-$HOME/AiCan_2.0}"
mkdir -p "$ROOT" && cd "$ROOT"

# --- tiny GPS so you (and I) know which lane shell we're looking at ---
GPS_DIR="$HOME/.aican/gps"
mkdir -p "$GPS_DIR"
detect_lane() {
  if [[ -n "${AICAN_LANE:-}" ]]; then echo "$AICAN_LANE"; return 0; fi
  if command -v tmux >/dev/null 2>&1; then
    local s; s="$(tmux display-message -p '#S' 2>/dev/null || true)"
    case "$s" in
      3.DevAge|T3|*DevAge*) echo "3.DevAge"; return 0 ;;
      4.DevOps|T4|*DevOps*) echo "4.DevOps"; return 0 ;;
      2.DevArch|T2|*DevArch*) echo "2.DevArch"; return 0 ;;
    esac
  fi
  # fallback: ask user to export AICAN_LANE; default to DevAge so smoke runs
  echo "3.DevAge"
}
ROLE="$(detect_lane)"
echo "$ROLE" > "$GPS_DIR/current_lane"
echo "📍 GPS set: $(cat "$GPS_DIR/current_lane")"

# --- helpers ---
log(){ printf "%s\n" "[$(date -u +%H:%M:%S)] $*"; }
need(){ command -v "$1" >/dev/null 2>&1 || { echo "❌ need $1"; exit 1; }; }
write_atomic(){ # write_atomic <path> + stdin
  local dest="$1"; local tmp="${dest}.tmp.$"
  mkdir -p "$(dirname "$dest")"
  cat > "$tmp"
  mv "$tmp" "$dest"
}

# --- light deps for what follows ---
for t in jq curl; do need "$t"; done

# =====================================================================
# T3 (DevAge) — generator with SRE endpoints + mandatory smoke
# =====================================================================
if [[ "$ROLE" == "3.DevAge" ]]; then
  log "🧩 Patching T3 (DevAge): generator + smoke"

  # DevAge orchestrator writes runnable stubs for python/node/go
  write_atomic services/devage-orchestrator/index.js <<'JS'
#!/usr/bin/env node
import fs from "fs";
import path from "path";

const bpPath = process.argv[2];
if (!bpPath) { console.error("usage: node .../index.js <blueprint.json>"); process.exit(64); }
const bp = JSON.parse(fs.readFileSync(bpPath, "utf8"));

const app = bp.appName || "app-unknown";
const lang = (bp.parameters && bp.parameters.language) || "node";
const appDir = path.join("apps", app);
fs.mkdirSync(appDir, { recursive: true });

function w(p, s){ fs.mkdirSync(path.dirname(p), {recursive:true}); fs.writeFileSync(p, s); }

if (lang === "python") {
  // minimal FastAPI with /live /ready /metrics
  w(path.join(appDir, "pyproject.toml"), `
[project]
name = "${app}"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = ["fastapi>=0.111", "uvicorn>=0.30"]
  `.trimStart());
  w(path.join(appDir, "app", "main.py"), `
from fastapi import FastAPI, Response
app = FastAPI()
@app.get("/live")  # k8s liveness
def live():  return {"status":"live"}
@app.get("/ready") # k8s readiness
def ready(): return {"status":"ready"}
@app.get("/metrics")
def metrics():
    body = "# HELP app_info Application info\\n# TYPE app_info gauge\\napp_info{version=\\"v7.5\\"} 1\\n"
    return Response(content=body, media_type="text/plain")
  `.trimStart());
  w(path.join(appDir, "start.sh"), `
#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")"
python3 -m pip -q install --upgrade pip build >/dev/null 2>&1 || true
python3 -m pip -q install fastapi uvicorn >/dev/null 2>&1
exec python3 -m uvicorn app.main:app --host 127.0.0.1 --port "\${PORT:-3000}"
  `.trimStart());
  fs.chmodSync(path.join(appDir,"start.sh"), 0o755);
} else if (lang === "go") {
  w(path.join(appDir, "go.mod"), `module ${app}\n\ngo 1.21\n`);
  w(path.join(appDir, "main.go"), `
package main
import ("github.com/gin-gonic/gin")
func main(){
  r := gin.Default()
  r.GET("/live", func(c){ c.JSON(200, gin.H{"status":"live"}) })
  r.GET("/ready",func(c){ c.JSON(200, gin.H{"status":"ready"}) })
  r.GET("/metrics",func(c){ c.Header("Content-Type","text/plain"); c.String(200, "# HELP app_info Application info\\n# TYPE app_info gauge\\napp_info{version=\\"v7.5\\"} 1\\n") })
  r.Run(":3000")
}
  `.trimStart());
} else { // node
  fs.mkdirSync(path.join(appDir,'src'), {recursive:true});
  const pkg = {
    name: app, private: true, version: "0.1.0",
    type: "module",
    scripts: { start: "node src/server.js" },
    dependencies: { express: "^4.19.2" }
  };
  const srv = `
import express from "express";
const app = express();
app.get("/live",  (req,res)=>res.json({status:"live"}));
app.get("/ready", (req,res)=>res.json({status:"ready"}));
app.get("/metrics",(req,res)=>res.type("text/plain").send("# HELP app_info Application info\\n# TYPE app_info gauge\\napp_info{version=\\"v7.5\\"} 1\\n"));
const PORT = process.env.PORT || 3000;
app.listen(PORT, ()=>console.log("up on", PORT));
  `;
  w(path.join(appDir,'package.json'), JSON.stringify(pkg,null,2));
  w(path.join(appDir,'src','server.js'), srv.trimStart());
}
console.log(`✅ T3: generated ${app} (${lang}) with /live,/ready,/metrics`);
JS
  chmod +x services/devage-orchestrator/index.js

  # DevAge CLI wrapper
  write_atomic scripts/lib/devage.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
devage_generate(){
  local bp="${1:-}"; [[ -f "$bp" ]] || { echo "blueprint missing: $bp"; return 64; }
  node services/devage-orchestrator/index.js "$bp"
}
SH
  chmod +x scripts/lib/devage.sh

  # Mandatory smoke: create a python blueprint (if missing), generate app, then start and hit /live,/ready quickly
  write_atomic scripts/test/mandatory_smoke.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
echo "🧪 T3 Mandatory Smoke"
need(){ command -v "$1" >/dev/null 2>&1 || { echo "❌ need $1"; exit 1; }; }
for t in jq curl; do need "$t"; done

BP="blueprints/app-SMOKE.json"
mkdir -p blueprints

if [[ ! -f "$BP" ]]; then
  # Minimal inline blueprint (python) to keep smoke deterministic
  cat > "$BP" <<JSON
{
  "appName": "app-SMOKE",
  "version": "v7.5",
  "description": "Smoke app",
  "parameters": { "language": "python", "framework": "fastapi" },
  "components": [ { "name": "api", "purpose": "SRE endpoints"} ]
}
JSON
fi

source scripts/lib/devage.sh
devage_generate "$BP"
APPDIR="apps/app-SMOKE"

# run short-lived server on a free port and probe endpoints
PORT="${PORT:-3333}"
( PORT="$PORT" bash "$APPDIR/start.sh" ) >/tmp/aican_smoke.out 2>&1 &
PID=$!
cleanup(){ kill "$PID" >/dev/null 2>&1 || true; }
trap cleanup EXIT
# wait for listen
for i in {1..20}; do sleep 0.3; curl -fsS "http://127.0.0.1:$PORT/live" >/dev/null && break; done

curl -fsS "http://127.0.0.1:$PORT/live"    | jq -e '.status=="live"'    >/dev/null
curl -fsS "http://127.0.0.1:$PORT/ready"   | jq -e '.status=="ready"'   >/dev/null
curl -fsS "http://127.0.0.1:$PORT/metrics" | grep -q 'app_info{version="v7.5"}'

echo "✅ Smoke PASSED (HTTP /live,/ready,/metrics reachable)"
SH
  chmod +x scripts/test/mandatory_smoke.sh

  # Auto-run smoke once
  scripts/test/mandatory_smoke.sh || exit 1
fi

# =====================================================================
# T4 (DevOps) — CI governance, OIDC deploy stub, SLSA provenance
# =====================================================================
if [[ "$ROLE" == "4.DevOps" ]]; then
  log "🧩 Patching T4 (DevOps): CI + OIDC + SLSA"

  write_atomic .github/workflows/s2-governance.yml <<'YAML'
name: S² Governance CI/CD
on:
  pull_request:
    branches: [ main ]
  push:
    branches: [ main ]
  workflow_dispatch:

permissions:
  contents: read
  id-token: write
  security-events: write
  attestations: write

jobs:
  devarch-validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npm i -g @stoplight/spectral-cli ajv-cli ajv-formats
      - name: Lint OpenAPI (Spectral)
        run: if [ -f specs/s2-api.yaml ]; then spectral lint specs/s2-api.yaml --fail-severity=error; fi
      - name: Validate Blueprints (AJV 2020-12)
        run: if [ -f schemas/blueprint.schema.json ]; then ajv validate -s schemas/blueprint.schema.json -d "blueprints/*.json" --strict=false -r ajv-formats; fi

  security-scan:
    needs: devarch-validate
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Generate SBOM (CycloneDX)
        uses: anchore/sbom-action@v0
        with:
          format: cyclonedx-json
          output-file: sbom.cdx.json
      - name: Attest SBOM
        uses: actions/attest-sbom@v1
        with:
          subject-path: sbom.cdx.json
      - name: Trivy FS Scan (fail on HIGH/CRITICAL)
        uses: aquasecurity/trivy-action@0.24.0
        with:
          scan-type: fs
          severity: HIGH,CRITICAL
          exit-code: '1'
      - name: Dependency Review (PR only)
        if: ${{ github.event_name == 'pull_request' }}
        uses: actions/dependency-review-action@v4
      - name: Initialize CodeQL
        uses: github/codeql-action/init@v3
        with:
          languages: 'javascript,python'
          queries: security-extended
      - name: Analyze with CodeQL
        uses: github/codeql-action/analyze@v3

  slsa-provenance:
    needs: security-scan
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Generate SLSA provenance (example)
        uses: slsa-framework/slsa-github-generator/.github/actions/generator@v2.0.0
        with:
          base64-subjects: "ZHVtbXk6MQ==" # replace with real artifact digest(s)

  deploy-gated:
    needs: [security-scan]
    runs-on: ubuntu-latest
    environment: production
    permissions:
      id-token: write
      contents: read
    steps:
      - uses: actions/checkout@v4
      - name: Configure AWS credentials via OIDC
        uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-region: us-east-1
          role-to-assume: arn:aws:iam::123456789012:role/aican-deploy
      - name: Deploy (placeholder)
        run: echo "Deploy with infra tooling here (e.g., cdk/terragrunt/kubectl)"
YAML

  # helper to push a smoke branch to trigger CI
  write_atomic scripts/ops/ci_smoke_push.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
need(){ command -v "$1" >/dev/null 2>&1 || { echo "need $1"; exit 1; }; }
for t in git; do need "$t"; done
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "not a git repo"; exit 1; }
branch="ci/smoke-$(date +%s)"
git add -A
git commit -m "ci: smoke wiring" || true
git checkout -b "$branch" || git checkout "$branch"
git push -u origin "$branch"
echo "✅ pushed $branch — open PR to run full checks"
SH
  chmod +x scripts/ops/ci_smoke_push.sh

  # optional SSH snippet for Cursor Remote-SSH config (user-managed)
  write_atomic scripts/ops/cursor_ssh_snippet.sh <<'SH'
#!/usr/bin/env bash
cat <<CONF
# Add to ~/.ssh/config (example)
Host aican-local
  HostName 127.0.0.1
  User cursor
  IdentityFile ~/.ssh/id_ed25519_aican
  ServerAliveInterval 30
  ServerAliveCountMax 6
  PreferredAuthentications publickey
  IdentitiesOnly yes
# Consider a forced-command wrapper for least privilege.
CONF
SH
  chmod +x scripts/ops/cursor_ssh_snippet.sh

  echo "✅ T4 governance workflow written. Run: scripts/ops/ci_smoke_push.sh"
fi

echo "🎉 Lane v7.5 complete for $ROLE"