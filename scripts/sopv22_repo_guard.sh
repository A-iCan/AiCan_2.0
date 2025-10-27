#!/usr/bin/env bash
set -euo pipefail

# Whitelist: keep these workflows active
ALLOW=(
  ".github/workflows/adversarial-assessment-gate.yml"
  ".github/workflows/sop-v22-conformance.yml"
  ".github/workflows/vap-run-and-log.yml"
  ".github/workflows/publish-bus.yml"   # keep if present; remove from ALLOW if absent
)

# Move any other workflow out of CI path
mkdir -p .github/workflows_legacy
shopt -s nullglob
for f in .github/workflows/*.yml .github/workflows/*.yaml; do
  keep=false
  for a in "${ALLOW[@]}"; do
    [[ "$f" == "$a" ]] && keep=true && break
  done
  $keep || git mv -f "$f" .github/workflows_legacy/
done

# CI self-checks
echo "== Active workflows (allowlist) =="
printf '%s\n' "${ALLOW[@]}" | sed 's/^/- /'
echo "== Legacy workflows quarantined =="
ls -1 .github/workflows_legacy || true

# Hard fail if any non-whitelisted workflow remains
EXTRA="$(ls -1 .github/workflows/*.yml .github/workflows/*.yaml 2>/dev/null || true)"
if [ -n "$EXTRA" ]; then
  echo "❌ Non-whitelisted workflows still in .github/workflows:"
  echo "$EXTRA"
  exit 1
fi

# Verify canonical SOP v22 stub exists
test -f docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md || {
  echo "❌ Missing docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md"
  exit 1
}

echo "✅ sopv22_repo_guard: OK"
