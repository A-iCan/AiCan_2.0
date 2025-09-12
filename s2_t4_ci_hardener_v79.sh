#!/usr/bin/env bash
# S² T4 CI Hardener + CI Smoke v7.9
set -Eeuo pipefail
umask 022

say(){ printf "%b\n" "$*"; }
need(){ command -v "$1" >/dev/null 2>&1; }
abs_repo(){ cd "${REPO_ROOT:-$HOME/AiCan_2.0}" 2>/dev/null || true; pwd; }
atomic_write(){ mkdir -p "$(dirname "$1")"; tmp="$1.tmp.$$"; printf "%s\n" "$2" >"$tmp"; mv "$tmp" "$1"; }

REPO="$(abs_repo)"; cd "$REPO"
mkdir -p state/gps
LANE="${AICAN_LANE:-}"
if [[ -z "$LANE" ]]; then
  if need tmux && tmux display-message -p '#S' >/dev/null 2>&1; then
    SESS="$(tmux display-message -p '#S' 2>/dev/null || echo "")"
    case "$SESS" in *DevOps*) LANE="4.DevOps";; *DevAge*) LANE="3.DevAge";; *DevArch*) LANE="2.DevArch";; *Tu*|*) LANE="4.DevOps";; esac
  else LANE="4.DevOps"; fi
fi
atomic_write state/gps/last_seen.json "{ \"lane\":\"$LANE\",\"ts\":\"$(date -u +%FT%TZ)\" }"
[[ "$LANE" != "4.DevOps" ]] && { say "🧭 lane=$LANE — this hardener targets 4.DevOps; exiting safely."; exit 0; }
say "🧭 S² GPS: lane=$LANE  repo=$REPO"

# 1) Ensure CI-friendly smoke script exists
if [[ ! -f scripts/test/mandatory_smoke_ci.sh ]]; then
  say "🔧 creating scripts/test/mandatory_smoke_ci.sh"
  atomic_write scripts/test/mandatory_smoke_ci.sh '#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR="${1:-$(ls -1d apps/app-* 2>/dev/null | tail -1 || true)}"
PORT="${PORT:-8787}"
if [[ -z "$APP_DIR" ]]; then
  echo "No app found under apps/"; exit 2
fi
if [[ ! -x "$APP_DIR/run.sh" ]]; then
  echo "Missing or non-executable $APP_DIR/run.sh"; exit 3
fi
bash "$APP_DIR/run.sh" >/tmp/app.log 2>&1 &
PID=$!
cleanup(){ kill $PID >/dev/null 2>&1 || true; }
trap cleanup EXIT

# wait for /live to be ready (max 45s)
deadline=$((SECONDS+45))
until curl -fsS "http://127.0.0.1:${PORT}/live" >/dev/null 2>&1; do
  [[ $SECONDS -ge $deadline ]] && { echo "Timeout waiting for /live"; exit 4; }
  sleep 1
done

for ep in /live /ready /metrics; do
  curl -fsS "http://127.0.0.1:${PORT}${ep}" >/dev/null || { echo "EP fail: $ep"; exit 5; }
done
echo "✅ CI SMOKE PASS: $APP_DIR on :$PORT"'
  chmod +x scripts/test/mandatory_smoke_ci.sh
fi

# 2) Author improved GitHub Actions workflow (governance + CI smoke + caching + concurrency)
WF=".github/workflows/s2-governance.yml"
mkdir -p .github/workflows

WF_YAML='name: S² Governance CI/CD

on:
  push:
  pull_request:
  workflow_dispatch:

permissions:
  contents: read
  security-events: write
  id-token: write
  attestations: write

concurrency:
  group: s2-governance-${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true

jobs:
  build_scan_analyze:
    name: "1) Build+SBOM+Trivy+CodeQL"
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup Python 3.12
        uses: actions/setup-python@v5
        with: { python-version: "3.12" }

      - name: Setup Node 20
        uses: actions/setup-node@v4
        with: { node-version: "20" }

      - name: Cache pip
        uses: actions/cache@v4
        with:
          path: ~/.cache/pip
          key: pip-${{ runner.os }}-${{ hashFiles("**/requirements.txt") }}
          restore-keys: pip-${{ runner.os }}-

      - name: Cache npm
        uses: actions/cache@v4
        with:
          path: ~/.npm
          key: npm-${{ runner.os }}-${{ hashFiles("**/package-lock.json","**/pnpm-lock.yaml","**/yarn.lock") }}
          restore-keys: npm-${{ runner.os }}-

      - name: Generate SBOM (CycloneDX)
        uses: anchore/sbom-action@v0
        with:
          format: cyclonedx-json
          output-file: sbom.cdx.json

      - name: Attest SBOM
        uses: actions/attest-sbom@v1
        with:
          subject-path: sbom.cdx.json

      - name: Trivy FS Scan (HIGH/CRITICAL)
        uses: aquasecurity/trivy-action@0.24.0
        with:
          scan-type: fs
          severity: HIGH,CRITICAL
          exit-code: "1"
          format: sarif
          output: trivy.sarif

      - name: Upload Trivy SARIF
        uses: github/codeql-action/upload-sarif@v3
        with:
          sarif_file: trivy.sarif

      - name: Initialize CodeQL
        uses: github/codeql-action/init@v3
        with:
          languages: javascript, python, go
          queries: security-extended

      - name: Autobuild
        uses: github/codeql-action/autobuild@v3

      - name: Analyze
        uses: github/codeql-action/analyze@v3

      - name: SLSA Build Provenance (Repo)
        uses: actions/attest-build-provenance@v1
        with:
          subject-path: .

  smoke:
    name: "2) CI Smoke (FastAPI /live /ready /metrics)"
    runs-on: ubuntu-latest
    needs: build_scan_analyze
    steps:
      - uses: actions/checkout@v4

      - name: Find latest generated app
        id: app
        shell: bash
        run: |
          APP="$(ls -1d apps/app-* 2>/dev/null | tail -1 || true)"
          if [[ -z "$APP" ]]; then
            echo "No generated apps found under apps/"; exit 2
          fi
          echo "app=$APP" >> $GITHUB_OUTPUT

      - name: Make smoke script executable
        run: chmod +x scripts/test/mandatory_smoke_ci.sh

      - name: Run CI smoke
        env:
          PORT: 8787
        run: scripts/test/mandatory_smoke_ci.sh "${{ steps.app.outputs.app }}"

  deploy_gated:
    name: "3) Deploy (Gated via environment)"
    runs-on: ubuntu-latest
    needs: smoke
    if: github.ref == "refs/heads/main"
    environment:
      name: production
      url: https://example.invalid
    steps:
      - name: OIDC prepare cloud creds (stub)
        run: |
          echo "OIDC would assume a cloud role here (AWS/GCP/Azure)."
          echo "Wire role trust to GitHub OIDC and insert provider-specific step."
      - name: Gate
        run: echo "Deployment gated — enable once cloud wiring is complete."'

# 3) Write workflow and ensure executable bits
atomic_write "$WF" "$WF_YAML"
say "✅ Wrote/updated $WF"

# 4) Commit & push CI branch to trigger pipeline
git add -A
stamp=$(date +%s)
git commit -m "ci(T4): harden governance + add CI smoke ($stamp)" >/dev/null 2>&1 || true
if git remote get-url origin >/dev/null 2>&1; then
  BR="ci/hardener-$stamp"
  git checkout -B "$BR" >/dev/null 2>&1
  say "⬆️  pushing $BR to origin to trigger CI…"
  git push -u origin "$BR"
  if need gh; then
    say "⏳ watching workflow run (gh)…"
    gh run watch --exit-status || true
    say "📋 recent runs:"; gh run list --limit 5 || true
  else
    say "ℹ️  Open GitHub → Actions to watch runs for branch: $BR"
  fi
else
  say "⚠️  No remote 'origin' configured. Add one, then re-run:"
  say "    git remote add origin <git-url> && git push -u origin $(git rev-parse --abbrev-ref HEAD)"
fi

say "🎉 T4 hardening complete."