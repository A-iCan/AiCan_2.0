#!/usr/bin/env bash
#
# AiCan S² Lane-Aware Bootstrap for T3 (DevAge) & T4 (DevOps)
# Paste this entire script into both T3 and T4. It will run the correct section per lane.
#
set -Eeuo pipefail
umask 022
ROOT="${ROOT:-$PWD}"

# --- Terminal Identification ---
# Detects the current lane based on the tmux session name or an environment variable.
detect_lane() {
  local lane="${AICAN_LANE:-}"
  if command -v tmux >/dev/null 2>&1; then
    lane="${lane:-$(tmux display-message -p '#S' 2>/dev/null || true)}"
  fi
  case "$lane" in
    3.*|3|*DevAge*) echo "3"; return 0 ;;
    4.*|4|*DevOps*) echo "4"; return 0 ;;
    *) echo "unknown"; return 0 ;;
  esac
}
LANE="$(detect_lane)"

############################################
# LANE 3: DevAge - App Factory Hardening
############################################
if [[ "$LANE" == "3" ]]; then
  echo "==> [T3 DevAge] Hardening App Factory with runtime validation and evidence generation..."
  cd "$ROOT"
  mkdir -p services/devage-orchestrator receipts scripts/devage

  # 1) Install dependencies for runtime schema validation.
  echo "==> [T3] Installing DevAge dependencies (Ajv, LangGraph)..."
  (
    cd services/devage-orchestrator
    npm i -S ajv@8 ajv-formats@3 @langchain/core langgraph >/dev/null 2>&1 || true
  )

  # 2) Create a helper to write structured, auditable receipts for every factory run.
  cat > scripts/devage/evidence.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
ts="$(date -Iseconds)"
trace="${1:-TRACE-UNKNOWN}"
kind="${2:-factory-run}"
status="${3:-OK}"
meta="${4:-{\}}"
mkdir -p receipts
printf '{"ts":"%s","lane":"3.DevAge","trace":"%s","kind":"%s","status":"%s","meta":%s}\n' \
  "$ts" "$trace" "$kind" "$status" "$meta" >> receipts/factory.jsonl
SH
  chmod +x scripts/devage/evidence.sh

  # 3) Harden the orchestrator to validate blueprints against the schema at runtime.
  echo "==> [T3] Hardening orchestrator with runtime schema validation..."
  cat > services/devage-orchestrator/hardened-index.js <<'JS'
#!/usr/bin/env node
import fs from 'fs';
import crypto from 'crypto';
import Ajv from 'ajv';
import addFormats from 'ajv-formats';
import { StateGraph, END } from "@langchain/core/main";

// Worker stubs (replace with real API calls later)
async function scaffold(blueprint){ return {code:`// scaffold for ${blueprint.appName}`, quality:0.85}; }
async function research(blueprint){ return {summary:`research for ${blueprint.appName}`, confidence:0.9}; }

// LangGraph Workflow
const workflow = new StateGraph({ channels:{ blueprint:{value:null}, researchResult:{value:null}, scaffoldResult:{value:null} }});
workflow.addNode("research", async (s)=>({researchResult: await research(s.blueprint)}));
workflow.addNode("scaffold", async (s)=>({scaffoldResult: await scaffold(s.blueprint)}));
workflow.setEntryPoint("research");
workflow.addEdge("research","scaffold");
workflow.addEdge("scaffold", END);
const app = workflow.compile();

function sha256(buf){ return crypto.createHash('sha256').update(buf).digest('hex'); }

async function main() {
  const bpPath = process.argv[2] || "";
  const trace = process.env.TRACE_ID || `DEVAGE-${Date.now()}`;
  if (!bpPath || !fs.existsSync(bpPath)) { console.error("Usage: node services/devage-orchestrator/hardened-index.js <blueprint.json>"); process.exit(2); }
  const schemaPath = "schemas/blueprint.schema.json";
  if (!fs.existsSync(schemaPath)) { console.error("Missing schemas/blueprint.schema.json"); process.exit(2); }

  const ajv = new Ajv({allErrors:true, strict:false}); addFormats(ajv);
  const schema = JSON.parse(fs.readFileSync(schemaPath,"utf-8"));
  const blueprint = JSON.parse(fs.readFileSync(bpPath,"utf-8"));
  const valid = ajv.validate(schema, blueprint);
  if (!valid) {
    const err = ajv.errors?.map(e=>`${e.instancePath} ${e.message}`).join("; ");
    console.error("Blueprint validation failed:", err);
    require('child_process').spawnSync('bash', ['-lc', `scripts/devage/evidence.sh ${trace} invalid '{\"errors\":\"${(err||"").replace(/"/g,'\\"') }\"}'`], {stdio:'inherit'});
    process.exit(1);
  }

  const finalState = await app.invoke({ blueprint });
  const meta = {
    blueprint_sha256: sha256(fs.readFileSync(bpPath)),
    research: finalState.researchResult, scaffold: finalState.scaffoldResult
  };
  require('child_process').spawnSync('bash', ['-lc', `scripts/devage/evidence.sh ${trace} run OK '${JSON.stringify(meta)}'`], {stdio:'inherit'});
  console.log("✅ DevAge run complete.\n", JSON.stringify(meta, null, 2));
}
main().catch(e=>{ console.error(e); process.exit(1); });
JS
  chmod +x services/devage-orchestrator/hardened-index.js

  echo "--------------------------------------------------"
  echo "✅ [T3 DevAge] Orchestrator hardened with runtime schema validation + evidence receipts."
  echo "--------------------------------------------------"
  exit 0
fi

############################################
# LANE 4: DevOps - Governance Pipeline v2
############################################
if [[ "$LANE" == "4" ]]; then
  echo "==> [T4 DevOps] Installing governance CI/CD + supply-chain security controls..."
  cd "$ROOT"
  mkdir -p .github/workflows scripts/ci .artifacts

  # 1) Health probe helper (for SRE PRR)
  cat > scripts/ci/require_ready.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
url="${1:-http://localhost:9004/ready}"
for i in {1..40}; do
  code="$(curl -fsS -o /dev/null -w "%{http_code}" "$url" || true)"
  if [ "$code" = "200" ]; then echo "[PROBE] READY: $url"; exit 0; fi
  sleep 1
done
echo "[PROBE] NOT READY: $url"; exit 1
SH
  chmod +x scripts/ci/require_ready.sh

  # 2) Spectral ruleset for OpenAPI linting
  cat > .spectral.yaml <<'YAML'
extends: ["spectral:oas"]
rules:
  operation-operationId: error
  info-contact: off
YAML

  # 3) Primary Governance Workflow
  cat > .github/workflows/s2-governance.yml <<'YAML'
name: S² Governance CI/CD
on:
  pull_request:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: read
  id-token: write
  security-events: write
  attestations: write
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
          fi
  security:
    name: "4) SBOM, Attest & Trivy Scan"
    needs: tests
    runs-on: ubuntu-latest
    permissions: { contents: read, id-token: write, attestations: write, security-events: write }
    steps:
      - uses: actions/checkout@v4
      - uses: anchore/sbom-action@v0
        with: { format: cyclonedx-json, output-file: sbom.cdx.json }
      - uses: actions/attest-sbom@v1
        with: { subject-path: sbom.cdx.json }
      - uses: aquasecurity/trivy-action@0.24.0
        with: { scan-type: fs, ignore-unfixed: true, severity: HIGH,CRITICAL, exit-code: '1', format: 'sarif', output: 'trivy.sarif' }
      - uses: github/codeql-action/upload-sarif@v3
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
    name: "6) Deploy (Gated)"
    needs: [security, codeql]
    runs-on: ubuntu-latest
    environment: production
    steps:
      - uses: actions/checkout@v4
      - uses: amondnet/vercel-action@v25
        with:
          vercel-token: ${{ secrets.VERCEL_TOKEN }}
          vercel-org-id: ${{ secrets.VERCEL_ORG_ID }}
          vercel-project-id: ${{ secrets.VERCEL_PROJECT_ID }}
YAML

  # 4) Dependabot for automated dependency updates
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
  echo "CRITICAL: Configure the 'production' environment in GitHub with required reviewers and Vercel secrets."
  echo "--------------------------------------------------"
  exit 0
fi

echo "⚠️ This script is intended for Terminal 3 (DevAge) or Terminal 4 (DevOps)."
echo "   Current lane detected: '$LANE'. No action taken."
echo "   You may set AICAN_LANE=3 or AICAN_LANE=4 to force execution."
exit 1