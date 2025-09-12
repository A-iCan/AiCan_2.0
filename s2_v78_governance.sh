#!/usr/bin/env bash
# S² T3/T4 Verifier & Finisher v7.8.2 — Final deployment readiness
set -Eeuo pipefail
umask 022

# --- inline utilities ---
atomic_write() { # atomic_write <dest> "<content>"
  local dest="$1"; shift; local content="$*"
  local tmp="${dest}.tmp.$$"
  mkdir -p "$(dirname "$dest")"
  printf "%s\n" "$content" > "$tmp" && mv "$tmp" "$dest"
}
json_kv() { printf '"%s":"%s"' "$1" "$2"; }

# --- repo & lane ---
REPO_ROOT="${REPO_ROOT:-$HOME/AiCan_2.0}"; cd "$REPO_ROOT" 2>/dev/null || { echo "❌ Repo not found at $REPO_ROOT"; exit 1; }
if [[ ! -d .git ]]; then git init >/dev/null 2>&1; fi
LANE="${AICAN_LANE:-4.DevOps}"

mkdir -p state/gps
atomic_write state/gps/last_seen.json "{ $(json_kv lane "$LANE"), $(json_kv ts "$(date -u +%FT%TZ)") }"
echo "🧭 S² GPS: $LANE"

# --- T3 path: verifier ---
if [[ "$LANE" == "3.DevAge" ]]; then
  echo "🔍 T3 verifier: checking app and smoke readiness..."
  
  # check existing app
  LATEST_APP=$(ls -1d apps/app-* 2>/dev/null | sort | tail -1 || true)
  if [[ -z "$LATEST_APP" ]]; then
    echo "❌ No app found. Create one first via T1 or bin/tu-smoke."; exit 2
  fi
  
  # verify smoke test
  if [[ ! -x scripts/test/mandatory_smoke.sh ]]; then
    echo "❌ scripts/test/mandatory_smoke.sh not found"; exit 3
  fi
  
  echo "🧪 Running smoke test validation..."
  if scripts/test/mandatory_smoke.sh "$LATEST_APP"; then
    echo "✅ T3 verification passed: $LATEST_APP"
    echo "📊 Smoke test confirms app is ready for T4 governance"
  else
    echo "❌ T3 verification failed: smoke test issues"; exit 4
  fi
  exit 0
fi

# --- T4 path: finisher + enhanced validation ---
if [[ "$LANE" == "4.DevOps" ]]; then
  echo "🏁 T4 finisher: running complete governance validation..."

  # 1) enhanced pre-push hook validation
  if [[ -x .git/hooks/pre-push ]]; then
    echo "🔒 Validating pre-push hook..."
    # check for enhanced validation vs basic version
    if grep -q "S² v7.8" .git/hooks/pre-push; then
      echo "✅ Enhanced pre-push hook detected"
    else
      echo "⬆️  Upgrading pre-push hook..."
      ENHANCED_HOOK='#!/usr/bin/env bash
set -Eeuo pipefail
remote="$1"; url="$2"
branch="$(git rev-parse --abbrev-ref HEAD)"

# S² v7.8: Mandatory smoke test on all branches
echo "🔒 S² Pre-push: running mandatory smoke..."
if [[ -x scripts/test/mandatory_smoke.sh ]]; then
  scripts/test/mandatory_smoke.sh || { echo "❌ Smoke failed; blocking push."; exit 1; }
else
  echo "⚠️ scripts/test/mandatory_smoke.sh not found"
fi

# Original TRACE summary check for protected branches
case "$branch" in main|master|release/*)
  if git diff --cached --name-only | grep -qE "\.(py|go|ts|js|rs|java|scala|proto|yaml|yml)"; then
    if ! git diff --cached --name-only | grep -qE "docs/summaries/.*_TRACE\.md"; then
      echo "❌ Missing TRACE summary for code push to $branch. Run: sum"
      exit 1
    fi
  fi
  ;;
esac

echo "✅ Pre-push checks passed"
exit 0'
      atomic_write .git/hooks/pre-push "$ENHANCED_HOOK"
      chmod +x .git/hooks/pre-push
    fi
  else
    echo "❌ Pre-push hook not found"; exit 5
  fi

  # 2) verify governance workflow markers
  WF=".github/workflows/s2-governance.yml"
  if [[ -f "$WF" ]]; then
    echo "📋 Validating governance workflow..."
    ERRORS=0
    
    # check for key security markers
    grep -q "anchore/sbom-action" "$WF" || { echo "❌ Missing SBOM generation"; ((ERRORS++)); }
    grep -q "aquasecurity/trivy-action" "$WF" || { echo "❌ Missing Trivy scanning"; ((ERRORS++)); }
    grep -q "codeql-action/init" "$WF" || { echo "❌ Missing CodeQL analysis"; ((ERRORS++)); }
    grep -q "id-token: write" "$WF" || { echo "❌ Missing OIDC permissions"; ((ERRORS++)); }
    # check for artifact preservation (SBOM or SLSA attestation)
    if ! grep -q "upload-artifact" "$WF" && ! grep -q "attest-build-provenance" "$WF"; then
      echo "❌ Missing artifact preservation/attestation"; ((ERRORS++))
    fi
    
    if [[ $ERRORS -eq 0 ]]; then
      echo "✅ All governance markers present"
    else
      echo "❌ $ERRORS governance issues found"; exit 6
    fi
  else
    echo "❌ Governance workflow not found at $WF"; exit 7
  fi

  # 3) create and push CI branch for validation
  git add -A >/dev/null 2>&1 || true
  stamp=$(date +%s)
  if git diff --staged --quiet; then
    echo "📝 No changes to commit"
  else
    git commit -m "ci: S² governance validation ($stamp)" >/dev/null 2>&1
  fi
  
  if git remote get-url origin >/dev/null 2>&1; then
    BR="ci/governance-validation-$stamp"
    git checkout -B "$BR" >/dev/null 2>&1
    echo "⬆️  Pushing $BR..."
    git push -u origin "$BR"
    
    # 4) monitor with gh if available
    if command -v gh >/dev/null 2>&1; then
      echo "👁  Monitoring workflow run..."
      sleep 5  # give GitHub a moment
      
      # get latest run for this branch
      if RUN_ID=$(gh run list --branch "$BR" --limit 1 --json databaseId --jq '.[0].databaseId' 2>/dev/null); then
        if [[ -n "$RUN_ID" && "$RUN_ID" != "null" ]]; then
          echo "📊 Workflow run ID: $RUN_ID"
          echo "🔗 Watch: gh run watch $RUN_ID"
          
          # show status
          echo "📈 Current status:"
          gh run view "$RUN_ID" --json status,conclusion,createdAt --template '{{.status}} ({{.conclusion}}) started {{.createdAt | timeago}}'
        else
          echo "⚠️  No workflow run detected yet"
        fi
      fi
      
      echo "💡 Manual monitoring: gh run list --branch $BR"
    fi
  else
    echo "⚠️  No git remote configured"
  fi
  
  echo "✅ T4 finisher complete - governance validated and CI triggered"
  exit 0
fi

echo "ℹ️  Lane '$LANE' not handled by this verifier/finisher"