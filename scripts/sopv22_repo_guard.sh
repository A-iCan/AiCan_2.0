#!/usr/bin/env bash
set -euo pipefail
ALLOW=(
  ".github/workflows/experiment-sanity.yml"
  ".github/workflows/experiment-runner.yml"
  "adversarial-assessment-gate.yml"
  "sop-v22-conformance.yml"
  "vap-run-and-log.yml"
  "publish-bus.yml"
  "sopv22-repo-guard.yml"
)
mkdir -p .github/workflows_legacy
shopt -s nullglob

# Move non-whitelisted workflows to legacy (idempotent - skip if already moved)
for f in .github/workflows/*.yml .github/workflows/*.yaml; do
  basename_f=$(basename "$f")
  keep=false
  for a in "${ALLOW[@]}"; do
    [[ "$basename_f" == "$a" ]] && keep=true && break
  done
  if ! $keep; then
    [ -f "$f" ] && git mv -f "$f" .github/workflows_legacy/ 2>/dev/null || true
  fi
done

echo "== Active workflows (allowlist) =="; printf '%s\n' "${ALLOW[@]}" | sed 's/^/- /'
echo "== Legacy workflows quarantined =="; ls -1 .github/workflows_legacy 2>/dev/null | grep -v '^_README.md$' || echo "(none)"

# Verify only whitelisted workflows remain
VIOLATIONS=0
for f in .github/workflows/*.yml .github/workflows/*.yaml; do
  basename_f=$(basename "$f")
  allowed=false
  for a in "${ALLOW[@]}"; do
    [[ "$basename_f" == "$a" ]] && allowed=true && break
  done
  if ! $allowed; then
    echo "❌ Non-whitelisted workflow: $basename_f"
    VIOLATIONS=$((VIOLATIONS + 1))
  fi
done

[ $VIOLATIONS -eq 0 ] || { echo "❌ $VIOLATIONS non-whitelisted workflow(s) found"; exit 1; }
test -f docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md || { echo "❌ Missing canonical SOP v22 file"; exit 1; }
echo "✅ sopv22_repo_guard: OK"
