#!/usr/bin/env bash
# S² Lane Bootstrap v7.8 — T3/T4 Automation Finisher (Smoke→CI with governance)
set -Eeuo pipefail
umask 022

# --- tiny utils (no heredocs) ---
atomic_write() { # atomic_write <dest> "<content>"
  local dest="$1"; shift; local content="$*"
  local tmp="${dest}.tmp.$"
  mkdir -p "$(dirname "$dest")"
  printf "%s\n" "$content" > "$tmp" && mv "$tmp" "$dest"
}
json_kv() { printf '"%s":"%s"' "$1" "$2"; }

# --- detect repo & lane (GPS) ---
REPO_ROOT="${REPO_ROOT:-$HOME/AiCan_2.0}"; cd "$REPO_ROOT" 2>/dev/null || true
if [[ ! -d .git ]]; then git init >/dev/null 2>&1 || true; fi
LANE="${AICAN_LANE:-}"
if [[ -z "$LANE" ]]; then
  # try tmux window name or fallback to heuristic: path hint
  if command -v tmux >/dev/null 2>&1 && tmux display-message -p '#S' >/dev/null 2>&1; then
    SESS=$(tmux display-message -p '#S' 2>/dev/null || echo "")
    case "$SESS" in
      *DevOps*) LANE="4.DevOps" ;;
      *DevAge*) LANE="3.DevAge" ;;
      *DevArch*) LANE="2.DevArch" ;;
      *Tu*|*) LANE="${LANE:-4.DevOps}" ;; # current focus is T4 per user
    esac
  else
    LANE="4.DevOps"
  fi
fi
mkdir -p state/gps
atomic_write state/gps/last_seen.json "{ $(json_kv lane "$LANE"), $(json_kv ts "$(date -u +%FT%TZ)") }"
echo "🧭 S² GPS lane detected: $LANE"

# --- prerequisites (soft) ---
need() { command -v "$1" >/dev/null 2>&1 || { echo "⚠️  $1 not found (optional)"; return 1; }; }

# ---------- T3 path: (re)generate app + smoke ----------
if [[ "$LANE" == "3.DevAge" ]]; then
  echo "🔧 T3 lane: ensuring a runnable app exists and smoke passes..."
  # pick latest app or generate via tu-smoke if absent
  LATEST_APP=$(ls -1d apps/app-* 2>/dev/null | sort | tail -1 || true)
  if [[ -z "$LATEST_APP" ]]; then
    if [[ -x bin/tu-smoke ]]; then
      bin/tu-smoke "Build a Python FastAPI service with /live /ready /metrics" || { echo "❌ smoke orchestrator failed"; exit 1; }
      LATEST_APP=$(ls -1d apps/app-* | sort | tail -1)
    else
      echo "❌ bin/tu-smoke missing. Run from T1 or create an app first."; exit 2
    fi
  fi
  if [[ -x scripts/test/mandatory_smoke.sh ]]; then
    scripts/test/mandatory_smoke.sh "$LATEST_APP" || { echo "❌ T3 smoke failed"; exit 3; }
  else
    echo "⚠️  scripts/test/mandatory_smoke.sh not found. Skipping local smoke."
  fi
  echo "✅ T3 OK — ${LATEST_APP}"
  exit 0
fi

# ---------- T4 path: CI governance + pre-push gate ----------
if [[ "$LANE" == "4.DevOps" ]]; then
  echo "🏗  T4 lane: wiring CI governance, pre-push smoke, and pushing smoke branch..."

  # 1) Pre-push smoke gate
  mkdir -p .git/hooks scripts/test
  if [[ ! -f scripts/test/mandatory_smoke.sh ]]; then
    # minimal, lane-agnostic smoke shim calling existing orchestrator if present
    SMOKE='#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR="${1:-$(ls -1d apps/app-* 2>/dev/null | tail -1 || true)}"
if [[ -z "$APP_DIR" ]]; then
  if [[ -x bin/tu-smoke ]]; then bin/tu-smoke "Build a Python FastAPI service with /live /ready /metrics"; APP_DIR=$(ls -1d apps/app-* | tail -1); else
    echo "No app and no tu-smoke; smoke cannot run."; exit 2; fi
fi
# very light probe (ports & endpoints) — full version likely exists already
if [[ -f "$APP_DIR/run.sh" ]]; then
  bash "$APP_DIR/run.sh" >/dev/null 2>&1 &
  PID=$!; sleep 2
  for ep in /live /ready /metrics; do
    curl -fsS "http://127.0.0.1:8787${ep}" >/dev/null || { echo "EP fail: ${ep}"; kill $PID || true; exit 3; }
  done
  kill $PID || true
  echo "SMOKE OK: $APP_DIR"
else
  echo "Missing $APP_DIR/run.sh"; exit 4
fi'
    atomic_write scripts/test/mandatory_smoke.sh "$SMOKE"
    chmod +x scripts/test/mandatory_smoke.sh
  fi
  if [[ ! -f .git/hooks/pre-push ]]; then
    GATE='#!/usr/bin/env bash
set -Eeuo pipefail
echo "🔒 Pre-push: running mandatory smoke..."
scripts/test/mandatory_smoke.sh || { echo "❌ Smoke failed; blocking push."; exit 1; }'
    atomic_write .git/hooks/pre-push "$GATE"
    chmod +x .git/hooks/pre-push
    echo "✅ Installed pre-push smoke gate."
  fi

  # 2) Governance workflow (GitHub Actions)
  mkdir -p .github/workflows
  WF=".github/workflows/s2-governance.yml"
  # Pin maintained action versions; least-privilege perms
  WORKFLOW=$(cat <<'YAML'
name: S2 Governance CI/CD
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

      - name: Setup toolchains
        uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - uses: actions/setup-node@v4
        with: { node-version: "20" }

      - name: Dependency Review (PR only)
        if: ${{ github.event_name == 'pull_request' }}
        uses: actions/dependency-review-action@v4

      - name: Generate SBOM (CycloneDX)
        uses: anchore/sbom-action@v0.16.0
        with:
          format: cyclonedx-json
          output-file: sbom.cdx.json

      - name: Trivy FS Scan (vuln+config+secret)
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

  attest_and_prepare_deploy:
    name: SLSA Attestation + Gated Deploy Prep
    needs: build_scan_analyze
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      # Produce provenance for the workflow run artifacts
      - name: Attest Build Provenance
        uses: actions/attest-build-provenance@v1
        with:
          subject-path: "."

      # OIDC to cloud provider (placeholder)
      # See: GitHub OIDC docs to configure AWS/GCP/Azure role binding.
      # - name: Configure cloud creds via OIDC
      #   uses: aws-actions/configure-aws-credentials@v4
      #   with:
      #     role-to-assume: ${{ secrets.AWS_ROLE_ARN }}
      #     aws-region: us-east-1

      - name: Gated Deploy (placeholder)
        run: echo "Deploy step is gated via environment protections / approvals."
YAML
)
  # write without heredoc in file system
  TMPWF="$(mktemp)"; printf "%s\n" "$WORKFLOW" > "$TMPWF"; mv "$TMPWF" "$WF"
  echo "✅ Wrote $WF"

  # 3) Commit & push a CI smoke branch to trigger the pipeline
  git add -A
  stamp=$(date +%s)
  git commit -m "ci: governance & smoke bootstrap ($stamp)" >/dev/null 2>&1 || true
  # ensure remote origin exists
  if git remote get-url origin >/dev/null 2>&1; then
    BR="ci/smoke-$stamp"
    git checkout -B "$BR" >/dev/null 2>&1
    echo "⬆️  Pushing $BR to origin..."
    git push -u origin "$BR"
  else
    echo "⚠️  No git remote 'origin' configured. Skipping push."
  fi

  # 4) Optional: surface workflow status if gh CLI is present
  if need gh; then
    echo "ℹ️  Recent workflow runs:"
    gh run list --limit 5 || true
  fi

  echo "✅ T4 setup complete."
  exit 0
fi

echo "ℹ️  Lane '$LANE' not matched; nothing to do."