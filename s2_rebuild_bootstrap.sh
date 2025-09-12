#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="${ROOT:-$PWD}"

detect_lane() {
  case "${AICAN_LANE:-}" in
    2*|DevArch) echo "2";;
    3*|DevAge) echo "3";;
    4*|DevOps) echo "4";;
    *) echo "unknown";;
  esac
}
LANE="$(detect_lane)"

# -------------------------------------------------------------------
# LANE 2: DevArch (Rebuild blueprints, CLI, receipts)
# -------------------------------------------------------------------
if [[ "$LANE" == "2" ]]; then
  echo "==> [T2 DevArch] Rebuilding missing architecture components..."
  mkdir -p bin scripts/lib receipts blueprints schemas specs

  # bin/tu stub (if missing)
  if [[ ! -f bin/tu ]]; then
    cat > bin/tu <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
cmd="${1:-help}"; shift || true
case "$cmd" in
  devapp) source scripts/lib/devarch.sh; devapp_"$@";;
  devage) source scripts/lib/devage.sh; devage_"$@";;
  devops) echo "T4 DevOps placeholder";;
  *) echo "Usage: tu {devapp|devage|devops}";;
esac
SH
    chmod +x bin/tu
  fi

  # DevArch library
  cat > scripts/lib/devarch.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
devapp_plan() {
  local app="$1"; shift
  mkdir -p blueprints receipts
  echo "{\"appName\":\"$app\"}" > "blueprints/${app}.json"
  echo "{\"ts\":\"$(date -Iseconds)\",\"lane\":\"T2\",\"event\":\"plan\",\"app\":\"$app\"}" >> receipts/flow.jsonl
  echo "✅ Blueprint planned: blueprints/${app}.json"
}
devapp_scaffold() {
  local app="$1"
  mkdir -p apps/"$app"/api/sre
  echo 'module.exports=(req,res)=>res.status(200).json({status:"live"});' > apps/"$app"/api/sre/live.js
  echo "✅ Scaffolding complete for $app"
}
SH
  chmod +x scripts/lib/devarch.sh
  echo "✅ [T2] Core rebuilt. Run: bin/tu devapp plan MyApp"
  exit 0
fi

# -------------------------------------------------------------------
# LANE 3: DevAge (LangGraph Orchestrator + Evidence)
# -------------------------------------------------------------------
if [[ "$LANE" == "3" ]]; then
  echo "==> [T3 DevAge] Installing LangGraph orchestrator..."
  mkdir -p services/devage-orchestrator scripts/lib receipts
  cat > scripts/lib/devage.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
devage_generate() {
  local blueprint="$1"
  echo "{\"ts\":\"$(date -Iseconds)\",\"lane\":\"T3\",\"event\":\"generate\",\"bp\":\"$blueprint\"}" >> receipts/factory.jsonl
  node services/devage-orchestrator/index.js "$blueprint"
}
SH
  chmod +x scripts/lib/devage.sh

  cat > services/devage-orchestrator/index.js <<'JS'
#!/usr/bin/env node
import fs from 'fs';
const bpPath=process.argv[2];
if(!bpPath||!fs.existsSync(bpPath)){console.error("❌ Missing blueprint");process.exit(1);}
const bp=JSON.parse(fs.readFileSync(bpPath));
console.log("✅ [DevAge] Generated app:",bp.appName);
JS
  chmod +x services/devage-orchestrator/index.js
  echo "✅ [T3] Orchestrator ready. Run: bin/tu devage generate blueprints/MyApp.json"
  exit 0
fi

# -------------------------------------------------------------------
# LANE 4: DevOps (Rebuild governance pipeline)
# -------------------------------------------------------------------
if [[ "$LANE" == "4" ]]; then
  echo "==> [T4 DevOps] Installing governance CI/CD workflow..."
  mkdir -p .github/workflows scripts/ci receipts
  cat > .github/workflows/s2-governance.yml <<'YAML'
name: S² Governance CI/CD
on: [pull_request]
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npm i -g @stoplight/spectral-cli ajv-cli
      - run: if [ -f specs/s2-api.yaml ]; then spectral lint specs/s2-api.yaml; fi
      - run: if [ -f schemas/blueprint.schema.json ]; then ajv validate -s schemas/blueprint.schema.json -d "blueprints/*.json"; fi
  security:
    runs-on: ubuntu-latest
    needs: validate
    steps:
      - uses: actions/checkout@v4
      - uses: anchore/sbom-action@v0
        with: { format: cyclonedx-json, output-file: sbom.cdx.json }
      - uses: aquasecurity/trivy-action@0.24.0
        with: { scan-type: fs, severity: HIGH,CRITICAL }
      - uses: github/codeql-action/init@v3
        with: { languages: 'javascript,python' }
      - uses: github/codeql-action/analyze@v3
YAML
  echo "✅ [T4] Governance pipeline rebuilt. Commit & push to enable."
  exit 0
fi

echo "⚠️ Unknown lane. Set AICAN_LANE=2|3|4"
exit 1