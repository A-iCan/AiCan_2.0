#!/usr/bin/env bash
# P0 Secret Verification Script
# Checks if required secrets are configured in repository
set -euo pipefail

OWNER="teano-uTTu-9788"
REPO="AiCan_2.0"

echo "════════════════════════════════════════════════════════"
echo "  P0 SECRET VERIFICATION"
echo "════════════════════════════════════════════════════════"
echo ""

# Check if gh is authenticated
if ! gh auth status >/dev/null 2>&1; then
  echo "❌ FAILED: gh CLI not authenticated"
  echo "Run: gh auth login"
  exit 1
fi
echo "✅ gh CLI authenticated"
echo ""

# List secrets
echo "=== Repository Secrets ==="
SECRETS=$(gh api "repos/${OWNER}/${REPO}/actions/secrets" --jq '.secrets[] | .name' 2>/dev/null || echo "")

if [ -z "$SECRETS" ]; then
  echo "❌ FAILED: Could not fetch secrets (may lack permissions)"
  exit 1
fi

echo "Found secrets:"
echo "$SECRETS"
echo ""

# Check for required secrets
echo "=== P0 Required Secrets ==="

check_secret() {
  local secret_name="$1"
  if echo "$SECRETS" | grep -q "^${secret_name}$"; then
    echo "✅ ${secret_name}: CONFIGURED"
    return 0
  else
    echo "❌ ${secret_name}: MISSING"
    return 1
  fi
}

MISSING=0

if ! check_secret "RELAY_HMAC_SECRET"; then
  MISSING=$((MISSING + 1))
fi

if ! check_secret "VERCEL_TOKEN"; then
  MISSING=$((MISSING + 1))
fi

echo ""

if [ $MISSING -eq 0 ]; then
  echo "════════════════════════════════════════════════════════"
  echo "  ✅ ALL P0 SECRETS CONFIGURED"
  echo "════════════════════════════════════════════════════════"
  echo ""
  echo "Ready to execute end-to-end test:"
  echo "  ./scripts/p0_end_to_end_test.sh"
  echo ""
  exit 0
else
  echo "════════════════════════════════════════════════════════"
  echo "  ❌ ${MISSING} SECRET(S) MISSING"
  echo "════════════════════════════════════════════════════════"
  echo ""
  echo "Setup instructions: P0_SECRET_SETUP_INSTRUCTIONS.md"
  echo ""
  exit 1
fi

