#!/usr/bin/env bash
# S² DevArch Reintegration + Automation (Lane-aware: T2/T3/T4)
set -Eeuo pipefail
umask 022
ROOT="${ROOT:-$PWD}"

# --- Lane detection (tmux session name "2.DevArch"/"3.DevAge"/"4.DevOps" or AICAN_LANE=2|3|4) ---
detect_lane() {
  local lane="${AICAN_LANE:-}"
  if command -v tmux >/dev/null 2>&1; then
    lane="${lane:-$(tmux display-message -p '#S' 2>/dev/null || true)}"
  fi
  case "$lane" in
    2.*|2|*DevArch*) echo "2" ;;
    3.*|3|*DevAge*) echo "3" ;;
    4.*|4|*DevOps*) echo "4" ;;
    *) echo "unknown" ;;
  esac
}
LANE="$(detect_lane)"
mkdir -p .github/workflows scripts/lib specs schemas blueprints receipts

# --- Shared small helpers (idempotent) ---
if [ ! -f scripts/lib/log.sh ]; then
cat > scripts/lib/log.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
log(){ printf "%s\n" "$(jq -nc --arg t "$(date -Iseconds)" --arg l "$1" --arg c "$2" --arg m "$3" '{ts:$t,level:$l,comp:$c,msg:$m}')" 2>/dev/null || echo "[$1][$2] $3" >&2; }
fail(){ log "FATAL" "$1" "$2"; exit 1; }
SH
chmod +x scripts/lib/log.sh
fi

# ===== LANE 2: DevArch ========================================================
if [ "$LANE" = "2" ]; then
  source scripts/lib/log.sh
  log INFO T2 "Installing contract-first DevArch gate (Spectral + AJV + CLI)..."

  # 1) Minimal OpenAPI + Spectral ruleset (lint baseline)
  [ -f specs/s2-api.yaml ] || cat > specs/s2-api.yaml <<'YAML'
openapi: 3.1.0
info: { title: S2 Platform API, version: "1.0.0" }
paths:
  /live: { get: { responses: { "200": { description: "OK" } } } }
  /ready:{ get: { responses: { "200": { description: "OK" } } } }
YAML

  [ -f .spectral.yaml ] || cat > .spectral.yaml <<'YAML'
extends: ["spectral:oas"]
rules:
  operation-operationId: warn
  info-contact: off
YAML

  # 2) JSON Schema for blueprints + an example blueprint
  [ -f schemas/blueprint.schema.json ] || cat > schemas/blueprint.schema.json <<'JSON'
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "S2 App Blueprint",
  "type": "object",
  "required": ["appName"],
  "properties": {
    "appName": { "type": "string", "minLength": 1 }
  }
}
JSON
  [ -f blueprints/sample.json ] || echo '{"appName":"hello-s2"}' > blueprints/sample.json

  # 3) DevArch CLI (plan -> writes blueprint; validate -> AJV + Spectral)
  cat > scripts/lib/devarch.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
source scripts/lib/log.sh
cmd="$1"; shift || true
case "$cmd" in
  plan)
    app="$1"; shift || true
    [ -n "$app" ] || fail DEVARCH "Usage: tu devarch plan <AppName> \"<prompt>\""
    mkdir -p blueprints
    echo "{\"appName\":\"$app\"}" > "blueprints/${app}.json"
    log INFO DEVARCH "Blueprint created: blueprints/${app}.json"
    ;;
  validate)
    # requires: npm i -g @stoplight/spectral-cli ajv-cli (done in CI; locally optional)
    set +e
    spectral lint specs/s2-api.yaml; SPECTRAL=$?
    ajv validate -s schemas/blueprint.schema.json -d "blueprints/*.json" --strict=false; AJV=$?
    set -e
    if [ "$SPECTRAL" -eq 0 ] && [ "$AJV" -eq 0 ]; then
      log INFO DEVARCH "Contracts OK"
      exit 0
    else
      fail DEVARCH "Contract validation failed (spectral=$SPECTRAL, ajv=$AJV)"
    fi
    ;;
  *) fail DEVARCH "Usage: tu devarch {plan|validate}" ;;
esac
SH
  chmod +x scripts/lib/devarch.sh

  # 4) Wire into bin/tu (idempotent)
  if [ -f bin/tu ] && ! grep -q 'devarch' bin/tu; then
    awk '/^case "\$cmd" in/{print;print "  devarch)\n    shift; source scripts/lib/devarch.sh \"${1:-help}\" \"$@\" ;;\n";next}1' bin/tu > bin/tu.tmp && mv bin/tu.tmp bin/tu && chmod +x bin/tu
  fi

  log INFO T2 "DevArch ready. Use: bin/tu devarch plan <AppName>; bin/tu devarch validate"
  exit 0
fi

# ===== LANE 3: DevAge =========================================================
if [ "$LANE" = "3" ]; then
  source scripts/lib/log.sh
  log INFO T3 "Wiring DevAge to require T2 success before generation..."
  # Minimal DevAge wrapper that refuses to run if last DevArch receipt != OK
  cat > scripts/lib/devage_gate.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
source scripts/lib/log.sh
# Run T2 validation first (locally optional; CI enforces strictly)
if bin/tu devarch validate; then
  log INFO DEVAGE "Contracts valid → proceeding to generation."
else
  fail DEVAGE "Contracts invalid. Aborting generation."
fi
# stub: invoke orchestrator with provided blueprint
bp="${1:-blueprints/sample.json}"
node services/devage-orchestrator/index.js "$bp"
SH
  chmod +x scripts/lib/devage_gate.sh

  # Ensure a simple orchestrator exists
  mkdir -p services/devage-orchestrator
  [ -f services/devage-orchestrator/index.js ] || cat > services/devage-orchestrator/index.js <<'JS'
#!/usr/bin/env node
import fs from "fs";
const bp = process.argv[2]||"blueprints/sample.json";
if(!fs.existsSync(bp)){ console.error("Blueprint not found:", bp); process.exit(2); }
const blueprint = JSON.parse(fs.readFileSync(bp,"utf-8"));
console.log(`✅ DevAge generated app skeleton for: ${blueprint.appName}`);
JS
  chmod +x services/devage-orchestrator/index.js

  # Wire into bin/tu (idempotent)
  if [ -f bin/tu ] && ! grep -q 'devagegen' bin/tu; then
    awk '/^case "\$cmd" in/{print;print "  devagegen)\n    shift; scripts/lib/devage_gate.sh \"$@\" ;;\n";next}1' bin/tu > bin/tu.tmp && mv bin/tu.tmp bin/tu && chmod +x bin/tu
  fi
  log INFO T3 "Use: bin/tu devagegen blueprints/sample.json"
  exit 0
fi

# ===== LANE 4: DevOps =========================================================
if [ "$LANE" = "4" ]; then
  source scripts/lib/log.sh
  log INFO T4 "Upgrading CI: add T2 DevArch job as mandatory gate + supply-chain stack..."

  mkdir -p .github/workflows
  cat > .github/workflows/s2-governance.yml <<'YAML'
name: S² Governance (DevArch→DevAge→Deploy)

on:
  pull_request:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  id-token: write
  security-events: write
  attestations: write

jobs:
  devarch:
    name: "T2: Contracts (Spectral + AJV)"
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20' }
      - run: npm i -g @stoplight/spectral-cli ajv-cli
      - name: Lint OpenAPI
        run: spectral lint specs/s2-api.yaml
      - name: Validate blueprints
        run: |
          if compgen -G "schemas/*.json" > /dev/null; then
            ajv validate -s schemas/blueprint.schema.json -d "blueprints/*.json" --strict=false
          fi

  devage-tests:
    name: "T3: Build & Smoke (only if T2 passed)"
    runs-on: ubuntu-latest
    needs: devarch
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20' }
      - run: echo "Here you would run unit/integration/e2e as needed"

  supplychain:
    name: "Security: SBOM + Trivy + CodeQL"
    runs-on: ubuntu-latest
    needs: devage-tests
    steps:
      - uses: actions/checkout@v4
      - uses: actions/dependency-review-action@v4
        with: { fail-on-severity: high }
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
      - uses: github/codeql-action/init@v3
        with: { languages: 'javascript-typescript' }
      - uses: github/codeql-action/analyze@v3
      - uses: github/codeql-action/upload-sarif@v3
        with: { sarif_file: 'trivy.sarif' }

  deploy:
    name: "Deploy (Gated environment)"
    runs-on: ubuntu-latest
    needs: [supplychain]
    environment: production
    steps:
      - uses: actions/checkout@v4
      - name: Placeholder deploy
        run: echo "Deploy using your provider (Vercel/AWS/GCP)."
YAML

  log INFO T4 "CI updated. Protect 'production' env with required reviewers."
  exit 0
fi

echo "ℹ️ This script is for T2, T3, or T4. Detected: $LANE. No action taken."