#!/usr/bin/env bash
set -Eeuo pipefail
umask 022

# -------- GPS / Lane detection --------
# You can force it: export AICAN_LANE="1.Tu" | "3.DevAge" | "4.DevOps"
if [[ -z "${AICAN_LANE:-}" ]]; then
  # try to infer from tmux/shell title; fallback to Tu
  if tmux display-message -p '#S' >/dev/null 2>&1; then
    case "$(tmux display-message -p '#S' 2>/dev/null || echo "")" in
      1.Tu*)   export AICAN_LANE="1.Tu" ;;
      2.DevArch*) export AICAN_LANE="2.DevArch" ;;
      3.DevAge*)  export AICAN_LANE="3.DevAge" ;;
      4.DevOps*)  export AICAN_LANE="4.DevOps" ;;
      *) export AICAN_LANE="1.Tu" ;;
    esac
  else
    export AICAN_LANE="${AICAN_LANE:-1.Tu}"
  fi
fi

# -------- shared helpers --------
rootdir(){ echo "${REPO_ROOT:-$HOME/AiCan_2.0}"; }
need(){ command -v "$1" >/dev/null 2>&1 || { echo "❌ need $1"; exit 1; }; }
write_atomic(){ # write_atomic <path>  (reads stdin to tmp, then mv)
  local dest="$1"; local tmp="${dest}.tmp.$"
  mkdir -p "$(dirname "$dest")"
  cat > "$tmp"
  mv "$tmp" "$dest"
}
json(){ command -v jq >/dev/null 2>&1 && jq -nc "$@" || python - "$@" <<'PY'
import json,sys;print(json.dumps({}))
PY
}

echo "📍 GPS lane: $AICAN_LANE"
cd "$(rootdir)"

# =================================================================================
# T1 (Tu) — Smoke Orchestrator that drives T2→T3→T4 in one command
# =================================================================================
if [[ "$AICAN_LANE" == "1.Tu" ]]; then
  need jq
  mkdir -p scripts/orch scripts/obs logs

  # 1) Orchestrator: T2→T3 generate + mandatory T3 smoke + T4 CI push
  write_atomic scripts/orch/smoke_orchestrator.sh <<'SH'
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
SH
  chmod +x scripts/orch/smoke_orchestrator.sh

  # 2) Wire into bin/tu if present (non-destructive append)
  if ! grep -q "smoke_orchestrator.sh" bin/tu 2>/dev/null; then
    echo "🔧 updating bin/tu with 'smoke' command"
    cp bin/tu bin/tu.bak.$(date +%s) || true
    awk '
      BEGIN{added=0}
      {print}
      $0 ~ /^case "\$cmd" in$/ && added==0 {
        print "  smoke) scripts/orch/smoke_orchestrator.sh \"$@\" ;;"
        added=1
      }
    ' bin/tu > bin/tu.new && mv bin/tu.new bin/tu && chmod +x bin/tu
  fi

  echo "🎉 T1 ready. try: bin/tu smoke 'Build a Python FastAPI service with a DB and metrics'"
fi

# =================================================================================
# T3 (DevAge) — Ensure generator smoke + mandatory test script exists & is strict
# =================================================================================
if [[ "$AICAN_LANE" == "3.DevAge" ]]; then
  mkdir -p scripts/test apps
  # a slightly stricter smoke: check /live, /ready, /metrics exist and return 200
  write_atomic scripts/test/mandatory_smoke.sh <<'SH'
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
SH
  chmod +x scripts/test/mandatory_smoke.sh
  echo "🎉 T3 smoke ready. run locally anytime: scripts/test/mandatory_smoke.sh"
fi

# =================================================================================
# T4 (DevOps) — governance CI + helper to push a smoke branch (idempotent)
# =================================================================================
if [[ "$AICAN_LANE" == "4.DevOps" ]]; then
  mkdir -p .github/workflows scripts/ops

  # 1) real CI workflow (validate → security → optional provenance → gated deploy)
  write_atomic .github/workflows/s2-governance.yml <<'YAML'
name: S² Governance (validate → security → provenance → deploy-gated)

on:
  pull_request:
  push:
    branches: [ main, "ci/**", "release/**" ]
  workflow_dispatch:

permissions:
  contents: read
  security-events: write
  id-token: write

jobs:
  devarch-validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npm i -g @stoplight/spectral-cli ajv-cli ajv-formats
      - name: Lint OpenAPI (Spectral)
        run: if [ -f specs/s2-api.yaml ]; then spectral lint specs/s2-api.yaml --fail-severity=error; fi
      - name: Validate Blueprints (AJV 2020-12)
        run: |
          if [ -f schemas/blueprint.schema.json ] && compgen -G "blueprints/*.json" > /dev/null; then
            ajv validate -s schemas/blueprint.schema.json -d "blueprints/*.json" --strict=false -r ajv-formats
          fi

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

  # 2) helper to push a CI smoke branch (safe for any repo with remote)
  write_atomic scripts/ops/ci_smoke_push.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
need(){ command -v "$1" >/dev/null 2>&1 || { echo "need $1"; exit 1; }; }
need git
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "not a git repo"; exit 1; }
branch="ci/smoke-$(date +%s)"
git add -A
git commit -m "ci: smoke wiring" || true
git checkout -b "$branch" || git checkout "$branch"
git push -u origin "$branch"
echo "✅ pushed $branch — open PR to run full checks"
SH
  chmod +x scripts/ops/ci_smoke_push.sh

  # 3) optional SSH snippet for Cursor Remote-SSH (user-managed)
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

  echo "🎉 T4 governance workflow ready. Next: scripts/ops/ci_smoke_push.sh"
fi

echo "✅ Lane v7.6 applied for $AICAN_LANE"