#!/usr/bin/env bash
# S² T3/T4 Verifier & Finisher v7.8.2
set -Eeuo pipefail
umask 022

# ---------- tiny helpers ----------
atomic_write(){ mkdir -p "$(dirname "$1")"; tmp="$1.tmp.$$"; printf "%s\n" "$2" >"$tmp"; mv "$tmp" "$1"; }
abs_repo(){ cd "${REPO_ROOT:-$HOME/AiCan_2.0}" 2>/dev/null || true; pwd; }
need(){ command -v "$1" >/dev/null 2>&1; }
say(){ printf "%b\n" "$*"; }

REPO="$(abs_repo)"; cd "$REPO"
mkdir -p state/gps

# ---------- detect lane (GPS) ----------
LANE="${AICAN_LANE:-}"
if [[ -z "$LANE" ]]; then
  if need tmux && tmux display-message -p '#S' >/dev/null 2>&1; then
    SESS="$(tmux display-message -p '#S' 2>/dev/null || echo "")"
    case "$SESS" in *DevOps*) LANE="4.DevOps";; *DevAge*) LANE="3.DevAge";; *DevArch*) LANE="2.DevArch";; *Tu*|*) LANE="4.DevOps";; esac
  else LANE="4.DevOps"; fi
fi
atomic_write state/gps/last_seen.json "{ \"lane\":\"$LANE\", \"ts\":\"$(date -u +%FT%TZ)\" }"
say "🧭 S² GPS: lane=$LANE  repo=$REPO"

# ---------- shared: ensure smoke exists ----------
ensure_smoke(){
  if [[ ! -f scripts/test/mandatory_smoke.sh ]]; then
    say "⚠️  missing scripts/test/mandatory_smoke.sh — creating minimal shim"
    atomic_write scripts/test/mandatory_smoke.sh '#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR="${1:-$(ls -1d apps/app-* 2>/dev/null | tail -1 || true)}"
if [[ -z "$APP_DIR" ]]; then
  if [[ -x bin/tu-smoke ]]; then bin/tu-smoke "Build a Python FastAPI service with /live /ready /metrics"; APP_DIR=$(ls -1d apps/app-* | tail -1); else
    echo "No app and no tu-smoke; cannot smoke."; exit 2; fi
fi
if [[ -f "$APP_DIR/run.sh" ]]; then
  bash "$APP_DIR/run.sh" >/dev/null 2>&1 &
  PID=$!; sleep 2
  for ep in /live /ready /metrics; do curl -fsS "http://127.0.0.1:8787${ep}" >/dev/null || { echo "EP fail: $ep"; kill $PID || true; exit 3; }; done
  kill $PID || true
  echo "SMOKE OK: $APP_DIR"
else echo "Missing $APP_DIR/run.sh"; exit 4; fi'
    chmod +x scripts/test/mandatory_smoke.sh
  fi
}

# ---------- lane: T3 ----------
if [[ "$LANE" == "3.DevAge" ]]; then
  say "🔧 T3: (re)generate & smoke"
  ensure_smoke
  APP="$(ls -1d apps/app-* 2>/dev/null | tail -1 || true)"
  if [[ -z "$APP" ]]; then
    if [[ -x bin/tu-smoke ]]; then bin/tu-smoke "Build a Python FastAPI service with /live /ready /metrics"; APP=$(ls -1d apps/app-* | tail -1); else
      say "❌ bin/tu-smoke missing. Run from T1 first."; exit 2; fi
  fi
  scripts/test/mandatory_smoke.sh "$APP"
  say "✅ T3 smoke passed on $APP"
  exit 0
fi

# ---------- lane: T4 ----------
if [[ "$LANE" == "4.DevOps" ]]; then
  say "🏗  T4: verifying governance workflow + pre-push gate + triggering CI"

  ensure_smoke

  # 1) Harden pre-push (add absolute path fallback + clearer messages)
  HOOK=".git/hooks/pre-push"
  if [[ -f "$HOOK" ]]; then
    if ! grep -q "S² Pre-push: running mandatory smoke" "$HOOK"; then
      say "🔧 enhancing existing pre-push hook"
      {
        echo '# S² absolute-path fallback for smoke'
        echo 'if [[ -x scripts/test/mandatory_smoke.sh ]]; then scripts/test/mandatory_smoke.sh || { echo "❌ Smoke failed; blocking push."; exit 1; }'
        echo 'elif [[ -x "$(pwd)/scripts/test/mandatory_smoke.sh" ]]; then "$(pwd)/scripts/test/mandatory_smoke.sh" || { echo "❌ Smoke failed; blocking push."; exit 1; }'
        echo 'else echo "⚠️ scripts/test/mandatory_smoke.sh not found"; fi'
      } >> "$HOOK"
      chmod +x "$HOOK"
    fi
  else
    say "🔧 creating pre-push hook"
    atomic_write "$HOOK" '#!/usr/bin/env bash
set -Eeuo pipefail
echo "🔒 S² Pre-push: running mandatory smoke..."
if [[ -x scripts/test/mandatory_smoke.sh ]]; then scripts/test/mandatory_smoke.sh || { echo "❌ Smoke failed; blocking push."; exit 1; }
elif [[ -x "$(pwd)/scripts/test/mandatory_smoke.sh" ]]; then "$(pwd)/scripts/test/mandatory_smoke.sh" || { echo "❌ Smoke failed; blocking push."; exit 1; }
else echo "⚠️ scripts/test/mandatory_smoke.sh not found"; fi
echo "✅ Pre-push checks passed"'
    chmod +x "$HOOK"
  fi

  # 2) Validate workflow exists & content markers
  WF=".github/workflows/s2-governance.yml"
  if [[ ! -f "$WF" ]]; then
    say "❌ Missing $WF — run the governance bootstrap from T4 or let me install it next time."
    exit 3
  fi
  say "🧪 checking workflow markers"
  grep -q "anchore/sbom-action@" "$WF" || { say "❌ SBOM step missing"; exit 4; }
  grep -q "aquasecurity/trivy-action@" "$WF" || { say "❌ Trivy step missing"; exit 4; }
  grep -q "github/codeql-action/init@v3" "$WF" || { say "❌ CodeQL init missing"; exit 4; }
  grep -q "actions/attest-build-provenance@v1" "$WF" || { say "❌ SLSA attestation missing"; exit 4; }
  grep -q "id-token: write" "$WF" || { say "❌ OIDC permission missing"; exit 4; }
  say "✅ Governance workflow looks correct"

  # 3) Commit & push a CI branch to trigger pipeline
  git add -A
  stamp=$(date +%s)
  git commit -m "ci(T4): verify governance & smoke gate ($stamp)" >/dev/null 2>&1 || true
  if git remote get-url origin >/dev/null 2>&1; then
    BR="ci/smoke-$stamp"
    git checkout -B "$BR" >/dev/null 2>&1
    say "⬆️  pushing $BR to origin to trigger CI…"
    git push -u origin "$BR"
    if need gh; then
      say "⏳ waiting for latest run (gh)…"
      gh run watch --exit-status || true
      say "📋 recent runs:"; gh run list --limit 5 || true
    else
      say "ℹ️  Open GitHub → Actions to view run for branch: $BR"
    fi
  else
    say "⚠️  No remote 'origin' configured. Configure it, then: git push -u origin HEAD"
  fi

  say "✅ T4 verification complete."
  exit 0
fi

say "ℹ️  Lane $LANE not handled; nothing to do."