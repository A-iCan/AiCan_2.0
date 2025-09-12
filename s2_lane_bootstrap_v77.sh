#!/usr/bin/env bash
# S² Lane Bootstrap v7.7 — Smoke+CI+GPS (lane-aware)
set -Eeuo pipefail
umask 022

# ---------- helpers ----------
REPO_ROOT="${REPO_ROOT:-$HOME/AiCan_2.0}"
mkdir -p "$REPO_ROOT"; cd "$REPO_ROOT"

ts(){ date -u +"%Y-%m-%dT%H:%M:%SZ"; }
say(){ printf "%s %s\n" "$(ts)" "$*"; }

ensure_dir(){ mkdir -p "$(dirname "$1")"; }
write_atomic(){
  local dest="$1"; local tmp="${dest}.tmp.$$"
  ensure_dir "$dest"; cat > "$tmp"
  mv "$tmp" "$dest"
}
chmodx(){ chmod +x "$1" 2>/dev/null || true; }

has(){ command -v "$1" >/dev/null 2>&1; }

detect_lane(){
  # honor explicit hint
  if [[ -n "${AICAN_LANE:-}" ]]; then echo "$AICAN_LANE"; return; fi
  # heuristics
  if [[ -d "services/devage-orchestrator" || -d "apps" ]]; then echo "3.DevAge"; return; fi
  if [[ -d ".github/workflows" ]] || (has git && git rev-parse --is-inside-work-tree >/dev/null 2>&1); then echo "4.DevOps"; return; fi
  if [[ -x "bin/tu" || -d ".s2_relay" ]]; then echo "1.Tu"; return; fi
  echo "1.Tu"
}

LANE="$(detect_lane)"
say "📍 GPS lane detected: $LANE"
mkdir -p state/gps
echo "{\"lane\":\"$LANE\",\"term\":\"$(tty 2>/dev/null || echo unknown)\",\"ts\":\"$(ts)\"}" > state/gps/last_seen.json

# ---------- lane: T4 (DevOps) ----------
if [[ "$LANE" == "4.DevOps" ]]; then
  say "🔧 Installing real governance pipeline + helper"

  # GitHub Actions workflow
  write_atomic .github/workflows/s2-governance.yml <<'YAML'
name: S² Governance CI/CD v7.7

on:
  push:
  pull_request:
  workflow_dispatch:

permissions:
  contents: read
  security-events: write
  id-token: write
  attestations: write

jobs:
  devarch-validate:
    name: "T2 Contracts (Spectral + AJV)"
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npm i -g @stoplight/spectral-cli ajv-cli ajv-formats
      - name: Lint OpenAPI (if present)
        run: if [ -f specs/s2-api.yaml ]; then spectral lint specs/s2-api.yaml; fi
      - name: Validate Blueprints (if any)
        run: |
          if [ -f schemas/blueprint.schema.json ] && compgen -G "blueprints/*.json" > /dev/null; then 
            ajv validate -s schemas/blueprint.schema.json -d "blueprints/*.json" --strict=false -r ajv-formats
          fi
YAML

  say "✅ T4 governance workflow ready"
fi

# ---------- lane: T1 (Tu) ----------
if [[ "$LANE" == "1.Tu" ]]; then
  say "🔧 Installing T1 smoke orchestrator (CLI wrapper)"
  
  # Keep existing bin/tu; add wrapper
  write_atomic bin/tu-smoke <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
scripts/orch/smoke_orchestrator.sh "$@"
SH
  chmodx bin/tu-smoke

  say "✅ T1 ready — use: bin/tu-smoke \"<your prompt>\""
fi

say "🎉 Lane v7.7 applied for $LANE"
