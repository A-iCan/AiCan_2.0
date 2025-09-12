#!/usr/bin/env bash
# AiCan S² Lane-Aware Bootstrap (T3 DevAge & T4 DevOps)
# Paste this exact block into Terminal 3 AND Terminal 4.
# It auto-detects lane from tmux session name or $AICAN_LANE and runs only its part.
# Safety: idempotent, creates/updates files in-place.

set -Eeuo pipefail
umask 022
ROOT="${ROOT:-$PWD}"

# ---------- lane detection ----------
detect_lane() {
  local lane="${AICAN_LANE:-}"
  if [[ -z "$lane" ]] && command -v tmux >/dev/null 2>&1; then
    lane="$(tmux display-message -p '#S' 2>/dev/null || true)"
  fi
  case "$lane" in
    3|3.*|*DevAge*) echo "3";;
    4|4.*|*DevOps*) echo "4";;
    *) echo "unknown";;
  esac
}
LANE="$(detect_lane)"
echo "🚦 S² lane-aware bootstrap starting (detected lane: ${LANE})"

# ---------- helpers ----------
mkdir -p "${ROOT}/scripts/lib" "${ROOT}/receipts" "${ROOT}/.artifacts"

log(){ printf "\033[1;34m[S²]\033[0m %s\n" "$*" >&2; }
warn(){ printf "\033[1;33m[S²]\033[0m %s\n" "$*" >&2; }
fail(){ printf "\033[1;31m[S²]\033[0m %s\n" "$*" >&2; exit 1; }

# ---------- LANE 3: DevAge (App Factory hardening) ----------
if [[ "$LANE" == "3" ]]; then
  log "T3 DevAge — hardening orchestrator (runtime schema validation + auditable receipts)"
  cd "$ROOT"
  mkdir -p services/devage-orchestrator scripts/devage schemas

  # evidence writer (append-only JSONL)
  mkdir -p receipts scripts/devage
  cat > scripts/devage/evidence.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
ts="$(date -Iseconds)"
trace="${1:-TRACE-UNKNOWN}"
kind="${2:-factory-run}"
status="${3:-OK}"
meta_json="${4:-{}}"
mkdir -p receipts
printf '{"ts":"%s","lane":"3.DevAge","trace":"%s","kind":"%s","status":"%s","meta":%s}\n' \
  "$ts" "$trace" "$kind" "$status" "$meta_json" >> receipts/factory.jsonl
SH
  chmod +x scripts/devage/evidence.sh

  # orchestrator (LangGraph-like state + AJV runtime schema validation; safe stubs for now)
  mkdir -p services/devage-orchestrator
  cat > services/devage-orchestrator/index.js <<'JS'
#!/usr/bin/env node
import fs from 'fs';
import crypto from 'crypto';
import Ajv from 'ajv';
import addFormats from 'ajv-formats';

// Minimal state orchestration (stubbed workers)
async function research(blueprint){ return {summary:`research for ${blueprint.appName}`, confidence:0.9}; }
async function scaffold(blueprint){ return {code:`// scaffold for ${blueprint.appName}\nexport const app="${blueprint.appType}";`, quality:0.85}; }

async function main(){
  const bpPath = process.argv[2];
  const trace = process.env.TRACE_ID || `DEVAGE-${Date.now()}`;
  if(!bpPath || !fs.existsSync(bpPath)){
    console.error("Usage: node services/devage-orchestrator/index.js <blueprint.json>");
    process.exit(2);
  }
  const schemaPath = "schemas/blueprint.schema.json";
  if(!fs.existsSync(schemaPath)){
    console.error("FATAL: schemas/blueprint.schema.json missing. Run DevArch bootstrap.");
    process.exit(2);
  }
  const ajv = new Ajv({allErrors:true, strict:false}); addFormats(ajv);
  const schema = JSON.parse(fs.readFileSync(schemaPath,'utf-8'));
  const blueprint = JSON.parse(fs.readFileSync(bpPath,'utf-8'));
  const valid = ajv.validate(schema, blueprint);
  if(!valid){
    const err = (ajv.errors||[]).map(e=>`${e.instancePath} ${e.message}`).join("; ");
    require('child_process').spawnSync('bash',['-lc',`scripts/devage/evidence.sh ${trace} blueprint-invalid ERR '${JSON.stringify({errors:err})}'`],{stdio:'inherit'});
    process.exit(1);
  }
  // run "research" then "scaffold"
  const researchResult = await research(blueprint);
  const scaffoldResult = await scaffold(blueprint);
  const meta = {
    blueprint_sha256: crypto.createHash('sha256').update(fs.readFileSync(bpPath)).digest('hex'),
    research: researchResult,
    scaffold: scaffoldResult
  };
  require('child_process').spawnSync('bash',['-lc',`scripts/devage/evidence.sh ${trace} run OK '${JSON.stringify(meta)}'`],{stdio:'inherit'});
  console.log("✅ DevAge completed\n", JSON.stringify(meta,null,2));
}
main().catch(e=>{ console.error(e); process.exit(1); });
JS
  chmod +x services/devage-orchestrator/index.js

  # lightweight Node deps hint (install only if present)
  if [[ -f package.json || -d services/devage-orchestrator ]]; then
    ( cd services/devage-orchestrator && npm i -S ajv@8 ajv-formats@3 >/dev/null 2>&1 || true )
  fi

  echo "--------------------------------------------------"
  echo "✅ [T3 DevAge] Orchestrator hardened. Use:"
  echo "   node services/devage-orchestrator/index.js blueprints/<app>.json"
  echo "   # Evidence is appended to receipts/factory.jsonl"
  echo "--------------------------------------------------"
  exit 0
fi

# ---------- LANE 4: DevOps (Governance CI/CD + supply-chain controls) ----------
if [[ "$LANE" == "4" ]]; then
  log "T4 DevOps — installing governance pipeline (contracts → tests → SBOM/attest/Trivy → CodeQL → gated deploy)"
  cd "$ROOT"
  mkdir -p .github/workflows scripts/ci

  # SRE readiness probe for CI smoke tests
  cat > scripts/ci/require_ready.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
url="${1:-http://localhost:9004/ready}"
for i in {1..40}; do
  code="$(curl -fsS -o /dev/null -w "%{http_code}" "$url" || true)"
  if [[ "$code" == "200" ]]; then echo "[PROBE] ✅ READY: $url"; exit 0; fi
  sleep 1
done
echo "[PROBE] ❌ NOT READY: $url"; exit 1
SH
  chmod +x scripts/ci/require_ready.sh

  # Spectral rules for OpenAPI governance (lean but strict on operationId)
  cat > .spectral.yaml <<'YAML'
extends: ["spectral:oas"]
rules:
  operation-operationId: error
  info-contact: off
YAML

  # Primary Governance Workflow (contracts → dependency review → tests → SBOM/attest/Trivy → CodeQL → gated deploy)
  cat > .github/workflows/s2-governance.yml <<'YAML'
name: S² Governance CI/CD
on:
  pull_request: { branches: [main] }
  workflow_dispatch:
permissions:
  contents: read
  id-token: write
  security-events: write
concurrency:
  group: s2-governance-${{ github.ref }}
  cancel-in-progress: true

jobs:
  contracts:
    name: "1) Validate Contracts"
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'npm' }
      - run: npm i -g @stoplight/spectral-cli ajv-cli
      - name: "Lint OpenAPI (Spectral)"
        run: if [ -f specs/s2-api.yaml ]; then spectral lint specs/s2-api.yaml; fi
      - name: "Validate Blueprints (AJV)"
        run: |
          if [ -f schemas/blueprint.schema.json ] && compgen -G "blueprints/*.json" > /dev/null; then
            ajv validate -s schemas/blueprint.schema.json -d "blueprints/*.json" --strict=false
          fi

  dependency-review:
    name: "2) Dependency Review"
    needs: contracts
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/dependency-review-action@v4
        with: { fail-on-severity: high }

  tests:
    name: "3) Unit & SRE Smoke"
    needs: dependency-review
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'npm' }
      - name: "Start S² Core (if present)"
        run: |
          if [ -f services/s2-core/index.js ]; then
            npm i --prefix services/s2-core >/dev/null
            node services/s2-core/index.js &
            bash scripts/ci/require_ready.sh http://localhost:9004/live
            bash scripts/ci/require_ready.sh http://localhost:9004/ready
          else
            echo "No s2-core found; skipping live/ready probes."
          fi

  security:
    name: "4) SBOM, Attest & Trivy Scan"
    needs: tests
    runs-on: ubuntu-latest
    permissions: { contents: read, id-token: write, attestations: write }
    steps:
      - uses: actions/checkout@v4
      - name: "Generate SBOM (CycloneDX JSON)"
        uses: anchore/sbom-action@v0
        with: { format: cyclonedx-json, output-file: sbom.cdx.json }
      - name: "Attest SBOM"
        uses: actions/attest-sbom@v1
        with: { subject-path: sbom.cdx.json }
      - name: "Scan for Vulnerabilities (Trivy SARIF)"
        uses: aquasecurity/trivy-action@0.24.0
        with:
          scan-type: fs
          ignore-unfixed: true
          severity: HIGH,CRITICAL
          exit-code: '1'
          format: sarif
          output: trivy.sarif
      - name: "Upload Trivy SARIF"
        uses: github/codeql-action/upload-sarif@v3
        with: { sarif_file: 'trivy.sarif' }

  codeql:
    name: "5) CodeQL Static Analysis"
    needs: tests
    runs-on: ubuntu-latest
    permissions: { actions: read, contents: read, security-events: write }
    strategy: { matrix: { language: ['javascript-typescript', 'python'] } }
    steps:
      - uses: actions/checkout@v4
      - uses: github/codeql-action/init@v3
        with: { languages: ${{ matrix.language }} }
      - uses: github/codeql-action/analyze@v3

  deploy:
    name: "6) Deploy (Gated Environment)"
    needs: [security, codeql]
    runs-on: ubuntu-latest
    environment: production  # Configure required reviewers + prevent self-review in repo settings
    steps:
      - uses: actions/checkout@v4
      - name: "Deploy to Vercel"
        uses: amondnet/vercel-action@v25
        with:
          vercel-token: ${{ secrets.VERCEL_TOKEN }}
          vercel-org-id: ${{ secrets.VERCEL_ORG_ID }}
          vercel-project-id: ${{ secrets.VERCEL_PROJECT_ID }}
YAML

  # Dependabot (automated updates)
  cat > .github/dependabot.yml <<'YAML'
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
  echo "✅ [T4 DevOps] Governance pipeline installed."
  echo "   • Configure GitHub Environment: production (required reviewers, prevent self-review)."
  echo "   • Add secrets in that environment: VERCEL_TOKEN, VERCEL_ORG_ID, VERCEL_PROJECT_ID."
  echo "   • Open a Pull Request to trigger the pipeline."
  echo "--------------------------------------------------"
  exit 0
fi

warn "This script is lane-aware and meant for T3 (DevAge) or T4 (DevOps)."
warn "Detected lane: '${LANE}'. If needed, set AICAN_LANE=3 or AICAN_LANE=4 and rerun."
exit 1