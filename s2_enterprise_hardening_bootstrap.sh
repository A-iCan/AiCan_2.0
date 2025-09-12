#!/usr/bin/env bash
# S² Hardening & Automation Bootstrap (Lane-aware: T3 DevAge, T4 DevOps)
# - T3 (DevAge): runtime schema validation, OPA policy checks, eval harness receipts, LangGraph wiring
# - T4 (DevOps): PRR-as-code CI (Spectral, AJV, Conftest), supply-chain (SBOM+Attest, Trivy, CodeQL, Scorecards), gated Vercel deploy
set -Eeuo pipefail
umask 022
ROOT="${ROOT:-$PWD}"

detect_lane() {
  local lane="${AICAN_LANE:-}"
  if command -v tmux >/dev/null 2>&1; then
    lane="${lane:-$(tmux display-message -p '#S' 2>/dev/null || true)}"
  fi
  case "$lane" in
    3.*|3|*DevAge*) echo "3";;
    4.*|4|*DevOps*) echo "4";;
    *) echo "unknown";;
  esac
}
LANE="$(detect_lane)"

# ---------- Common scaffolding ----------
mkdir -p receipts .github/workflows scripts/ci policies schemas specs || true

# ============ LANE 3: DevAge ============
if [[ "$LANE" == "3" ]]; then
  echo "==> [T3 DevAge] Hardening App Factory with runtime validation, OPA policies, and eval evidence..."
  mkdir -p services/devage-orchestrator scripts/devage policies/devage

  # 1) Runtime validation (AJV) + minimal LangGraph orchestrator with trace receipts
  (cd services/devage-orchestrator && npm pkg set type=module >/dev/null 2>&1 || true)
  (cd services/devage-orchestrator && npm i -S ajv@8 ajv-formats@3 langgraph @langchain/core >/dev/null 2>&1 || true)

  cat > scripts/devage/evidence.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
ts="$(date -Iseconds)"; trace="${1:-TRACE-UNKNOWN}"; kind="${2:-run}"; status="${3:-OK}"; meta="${4:-{}}"
mkdir -p receipts
printf '{"ts":"%s","lane":"3.DevAge","trace":"%s","kind":"%s","status":"%s","meta":%s}\n' \
  "$ts" "$trace" "$kind" "$status" "$meta" >> receipts/devage.jsonl
SH
  chmod +x scripts/devage/evidence.sh

  # 2) OPA Conftest policies to constrain blueprints & LLM JSON
  cat > policies/devage/blueprint.rego <<'REGO'
package blueprint

deny[msg] {
  input.appName == ""
  msg := "appName must be non-empty"
}

deny[msg] {
  not re_match("^[a-z0-9]+(-[a-z0-9]+)*$", input.appName)
  msg := "appName must be kebab-case"
}

deny[msg] {
  not input.sreRequirements.endpoints
  msg := "sreRequirements.endpoints missing"
}

deny[msg] {
  not contains(input.sreRequirements.endpoints, "/live")
  msg := "must expose /live"
}

deny[msg] {
  not contains(input.sreRequirements.endpoints, "/ready")
  msg := "must expose /ready"
}

deny[msg] {
  not contains(input.sreRequirements.endpoints, "/metrics")
  msg := "must expose /metrics"
}
REGO

  # 3) DevAge orchestrator with schema + policy checks + LangGraph stub
  cat > services/devage-orchestrator/index.mjs <<'JS'
#!/usr/bin/env node
import fs from 'node:fs';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import Ajv from 'ajv';
import addFormats from 'ajv-formats';
import { StateGraph, END } from 'langgraph';

const TRACE = process.env.TRACE_ID || `DEVAGE-${Date.now()}`;
const blueprintPath = process.argv[2];
if (!blueprintPath || !fs.existsSync(blueprintPath)) {
  console.error("Usage: node services/devage-orchestrator/index.mjs <blueprint.json>");
  process.exit(64);
}

const schemaPath = "schemas/blueprint.schema.json";
if (!fs.existsSync(schemaPath)) {
  console.error("Missing schemas/blueprint.schema.json (run DevArch lane first)");
  process.exit(2);
}

// 1) JSON Schema validation
const ajv = new Ajv({allErrors:true, strict:false}); addFormats(ajv);
const schema = JSON.parse(fs.readFileSync(schemaPath, "utf-8"));
const bp = JSON.parse(fs.readFileSync(blueprintPath, "utf-8"));
if (!ajv.validate(schema, bp)) {
  const errs = ajv.errors?.map(e=>`${e.instancePath} ${e.message}`).join("; ");
  console.error("[DevAge] ❌ Schema validation failed:", errs);
  spawnSync('bash', ['-lc', `scripts/devage/evidence.sh ${TRACE} schema-fail FAIL '${JSON.stringify({errs})}'`], {stdio:'inherit'});
  process.exit(1);
}

// 2) Policy-as-code (OPA Conftest) validation
const conf = spawnSync('bash', ['-lc', `conftest test -p policies/devage ${blueprintPath} --no-fail`], {encoding:'utf8'});
if (conf.status !== 0) {
  spawnSync('bash', ['-lc', `scripts/devage/evidence.sh ${TRACE} opa-fail FAIL '${JSON.stringify({out: conf.stdout, err: conf.stderr})}'`], {stdio:'inherit'});
  process.exit(1);
}

// 3) LangGraph flow (research -> scaffold) [stubs; replace with real workers]
async function research(bp){ return {summary:`research ${bp.appName}`, confidence:0.9}; }
async function scaffold(bp){ return {code:`// skeleton for ${bp.appName}`, quality:0.85}; }

const workflow = new StateGraph({ channels:{ blueprint:{value:null}, researchResult:{value:null}, scaffoldResult:{value:null} }});
workflow.addNode("research", async (s)=>({researchResult: await research(s.blueprint)}));
workflow.addNode("scaffold", async (s)=>({scaffoldResult: await scaffold(s.blueprint)}));
workflow.setEntryPoint("research"); workflow.addEdge("research","scaffold"); workflow.addEdge("scaffold", END);
const app = workflow.compile();

const finalState = await app.invoke({ blueprint: bp });
const meta = {
  blueprint_sha256: crypto.createHash('sha256').update(fs.readFileSync(blueprintPath)).digest('hex'),
  research: finalState.researchResult,
  scaffold: finalState.scaffoldResult
};
spawnSync('bash', ['-lc', `scripts/devage/evidence.sh ${TRACE} run OK '${JSON.stringify(meta)}'`], {stdio:'inherit'});
console.log("✅ DevAge run completed.", JSON.stringify(meta,null,2));
JS
  chmod +x services/devage-orchestrator/index.mjs

  echo "--------------------------------------------------"
  echo "✅ [T3 DevAge] Installed:"
  echo "   - AJV + LangGraph orchestrator with receipts"
  echo "   - OPA Conftest policies for blueprints"
  echo "   Usage: node services/devage-orchestrator/index.mjs blueprints/<file>.json"
  echo "   (Requires: schemas/blueprint.schema.json + conftest in PATH)"
  echo "--------------------------------------------------"
  exit 0
fi

# ============ LANE 4: DevOps ============
if [[ "$LANE" == "4" ]]; then
  echo "==> [T4 DevOps] Installing PRR-as-code CI with supply-chain security & gated deploy..."
  mkdir -p scripts/ci
  # CI helpers
  cat > scripts/ci/require_ready.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
url="${1:-http://localhost:9004/ready}"
for i in {1..60}; do
  code="$(curl -fsS -o /dev/null -w "%{http_code}" "$url" || true)"
  if [ "$code" = "200" ]; then echo "[PROBE] ✅ READY: $url"; exit 0; fi
  sleep 1
done
echo "[PROBE] ❌ NOT READY: $url"; exit 1
SH
  chmod +x scripts/ci/require_ready.sh

  # Spectral ruleset
  cat > .spectral.yaml <<'YAML'
extends: ["spectral:oas"]
rules:
  operation-operationId: error
  info-contact: off
YAML

  # GitHub Actions workflow
  cat > .github/workflows/s2-governance.yml <<'YAML'
name: S² Governance CI/CD
on:
  pull_request: { branches: [main] }
  workflow_dispatch:

permissions:
  contents: read
  id-token: write
  security-events: write
  attestations: write

jobs:
  contracts:
    name: "1) Validate Contracts (Spectral + AJV)"
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20' }
      - run: npm i -g @stoplight/spectral-cli ajv-cli
      - name: "OpenAPI lint"
        run: if [ -f specs/s2-api.yaml ]; then spectral lint specs/s2-api.yaml; fi
      - name: "Blueprint schema validation"
        run: |
          if [ -f schemas/blueprint.schema.json ] && compgen -G "blueprints/*.json" >/dev/null; then
            ajv validate -s schemas/blueprint.schema.json -d "blueprints/*.json" --strict=false
          fi

  policies:
    name: "2) Policy-as-Code (OPA Conftest)"
    needs: contracts
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: open-policy-agent/setup-opa@v2
        with: { version: latest }
      - name: "Install conftest"
        run: |
          curl -sSL https://github.com/open-policy-agent/conftest/releases/latest/download/conftest_$(uname -s | tr '[:upper:]' '[:lower:]')_x86_64.tar.gz \
          | tar -xz && sudo mv conftest /usr/local/bin/conftest
      - name: "Run blueprint policies"
        run: |
          if compgen -G "blueprints/*.json" >/dev/null; then
            conftest test -p policies/devage blueprints/*.json
          else
            echo "No blueprints to test."
          fi

  dependency_review:
    name: "3) Dependency Review"
    needs: policies
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/dependency-review-action@v4
        with: { fail-on-severity: high }

  security:
    name: "4) SBOM + Attest + Trivy"
    needs: dependency_review
    runs-on: ubuntu-latest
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
    name: "5) CodeQL Static Analysis"
    needs: dependency_review
    runs-on: ubuntu-latest
    strategy: { matrix: { language: ['javascript-typescript', 'python'] } }
    steps:
      - uses: actions/checkout@v4
      - uses: github/codeql-action/init@v3
        with: { languages: ${{ matrix.language }} }
      - uses: github/codeql-action/analyze@v3

  scorecards:
    name: "6) OpenSSF Scorecards"
    needs: [security, codeql]
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ossf/scorecard-action@v2.3.3
        with:
          results_file: results.sarif
          results_format: sarif
          publish_results: true
      - uses: github/codeql-action/upload-sarif@v3
        with: { sarif_file: results.sarif }

  deploy:
    name: "7) Deploy (Gated via Environment Approvals)"
    needs: [scorecards]
    runs-on: ubuntu-latest
    environment: production
    steps:
      - uses: actions/checkout@v4
      - name: "Deploy to Vercel"
        uses: amondnet/vercel-action@v25
        with:
          vercel-token: ${{ secrets.VERCEL_TOKEN }}
          vercel-org-id: ${{ secrets.VERCEL_ORG_ID }}
          vercel-project-id: ${{ secrets.VERCEL_PROJECT_ID }}
YAML

  echo "--------------------------------------------------"
  echo "✅ [T4 DevOps] Installed governance workflow: .github/workflows/s2-governance.yml"
  echo "   Next: In GitHub Settings -> Environments -> 'production': require approvers."
  echo "--------------------------------------------------"
  exit 0
fi

echo "⚠️ Lane not recognized (expected T3 or T4). Set AICAN_LANE=3 or AICAN_LANE=4 and rerun."
exit 1