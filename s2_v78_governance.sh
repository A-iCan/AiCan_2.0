#!/usr/bin/env bash
# S² Lane Bootstrap v7.8 — T4 DevOps Governance Finisher  
set -Eeuo pipefail

echo "🏗  S² v7.8: Installing T4 DevOps governance controls..."

# Set T4 DevOps lane
export AICAN_LANE="4.DevOps"
mkdir -p state/gps
echo '{ "lane":"4.DevOps", "ts":"'$(date -u +%FT%TZ)'" }' > state/gps/last_seen.json

# 1) Enhanced pre-push smoke gate
mkdir -p .git/hooks
cat > .git/hooks/pre-push << 'GATE'
#!/usr/bin/env bash
set -Eeuo pipefail
echo "🔒 Pre-push: running mandatory smoke..."
scripts/test/mandatory_smoke.sh || { echo "❌ Smoke failed; blocking push."; exit 1; }
GATE
chmod +x .git/hooks/pre-push
echo "✅ Installed pre-push smoke gate"

# 2) Enhanced GitHub Actions governance workflow
mkdir -p .github/workflows
cat > .github/workflows/s2-governance.yml << 'YAML'
name: S2 Governance CI/CD v7.8
on:
  push:
    branches: ["main","ci/**","feature/**"]
  pull_request:
    branches: ["main"]
  workflow_dispatch:

permissions:
  contents: read
  security-events: write
  id-token: write
  attestations: write

jobs:
  build_scan_analyze:
    name: Build+Scan+Analyze
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Setup Python
        uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - name: Setup Node
        uses: actions/setup-node@v4
        with: { node-version: "20" }

      - name: Dependency Review (PR only)
        if: ${{ github.event_name == 'pull_request' }}
        uses: actions/dependency-review-action@v4

      - name: Generate SBOM (CycloneDX)
        uses: anchore/sbom-action@v0.16.0
        with:
          format: cyclonedx-json
          output-file: sbom.cdx.json

      - name: Trivy FS Scan 
        uses: aquasecurity/trivy-action@0.28.0
        with:
          scan-type: fs
          scanners: "vuln,secret,config"
          format: "sarif"
          output: "trivy.sarif"
          severity: "HIGH,CRITICAL"
          exit-code: "1"

      - name: Upload Trivy Results
        uses: github/codeql-action/upload-sarif@v3
        if: always()
        with: { sarif_file: "trivy.sarif" }

      - name: Initialize CodeQL
        uses: github/codeql-action/init@v3
        with:
          languages: python,javascript,go
          queries: +security-extended
      - name: Autobuild
        uses: github/codeql-action/autobuild@v3
      - name: CodeQL Analyze
        uses: github/codeql-action/analyze@v3

  attest_and_deploy:
    name: SLSA Attestation + Gated Deploy
    needs: build_scan_analyze
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Attest Build Provenance
        uses: actions/attest-build-provenance@v1
        with:
          subject-path: "."

      - name: Gated Deploy (placeholder)
        run: echo "Deploy step gated via environment protections"
YAML
echo "✅ Enhanced governance workflow installed"

# 3) Commit and push CI branch
git add -A >/dev/null 2>&1
stamp=$(date +%s)
git commit -m "feat: S² v7.8 governance controls ($stamp)" >/dev/null 2>&1 || true

if git remote get-url origin >/dev/null 2>&1; then
  BR="ci/governance-v78-$stamp"
  git checkout -B "$BR" >/dev/null 2>&1
  echo "⬆️  Pushing $BR to origin..."
  git push -u origin "$BR"
  echo "✅ CI governance branch pushed - will trigger enhanced security pipeline"
else
  echo "⚠️  No git remote configured - skipping push"
fi

echo "🎉 S² v7.8 T4 DevOps governance complete!"
echo "   - Pre-push smoke gates installed"
echo "   - Enhanced GitHub Actions security pipeline"
echo "   - SBOM generation + Trivy scanning + CodeQL analysis"
echo "   - SLSA attestation for supply chain integrity"