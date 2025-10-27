#!/usr/bin/env bash
set -euo pipefail

# Whitelist: keep these workflows active
ALLOW=(
  "adversarial-assessment-gate.yml"
  "sop-v22-conformance.yml"
  "vap-run-and-log.yml"
  "publish-bus.yml"
)

# Move any other workflow out of CI path
mkdir -p .github/workflows_legacy
shopt -s nullglob
for f in .github/workflows/*.yml .github/workflows/*.yaml; do
  basename="$(basename "$f")"
  keep=false
  for a in "${ALLOW[@]}"; do 
    [[ "$basename" == "$a" ]] && keep=true && break
  done
  if ! $keep; then
    echo "Moving $basename to _legacy/"
    git mv -f "$f" .github/workflows_legacy/ 2>/dev/null || mv -f "$f" .github/workflows_legacy/
  fi
done

# CI self-checks
echo "== Active workflows (allowlist) =="
printf '%s\n' "${ALLOW[@]}" | sed 's/^/- /'
echo "== Legacy workflows quarantined =="
ls -1 .github/workflows_legacy 2>/dev/null || echo "(none)"

# Verify only whitelisted workflows remain
for f in .github/workflows/*.yml .github/workflows/*.yaml; do
  [ -f "$f" ] || continue
  basename="$(basename "$f")"
  allowed=false
  for a in "${ALLOW[@]}"; do
    [[ "$basename" == "$a" ]] && allowed=true && break
  done
  if ! $allowed; then
    echo "❌ Non-whitelisted workflow: $basename"
    exit 1
  fi
done

# Verify canonical SOP v22 stub exists
test -f docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md || {
  echo "❌ Missing docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md"; exit 1; }

# Pass
echo "✅ sopv22_repo_guard: OK"
