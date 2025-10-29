#!/usr/bin/env bash
# SOP v22 Branch Protection - Ready to Execute After PR #187 Merge
# Purpose: Enable branch protection requiring all 10 SOP v22 checks
# Prerequisites: PR #187 merged + checks run at least once
# Usage: ./SOPV22_BRANCH_PROTECTION_COMMAND.sh

set -euo pipefail

OWNER=teano-uTTu-9788
REPO=AiCan_2.0

echo "════════════════════════════════════════════════════════"
echo "  SOP v22 Branch Protection Enforcement"
echo "════════════════════════════════════════════════════════"
echo ""
echo "Prerequisites Check:"
echo "  1. PR #187 merged? (verify manually)"
echo "  2. Checks run at least once? (check Actions tab)"
echo ""

# Verify checks are discoverable
echo "Checking for available status checks..."
HEAD_SHA=$(gh api repos/$OWNER/$REPO/commits/main --jq .sha)
AVAILABLE_CHECKS=$(gh api repos/$OWNER/$REPO/commits/$HEAD_SHA/check-runs \
  -H "Accept: application/vnd.github+json" \
  --jq '.check_runs[].name' | sort -u)

echo "Available checks on main:"
echo "$AVAILABLE_CHECKS"
echo ""

# Check if SOP v22 checks are present
REQUIRED_CHECKS=(
  "sop-v22-conformance"
  "VAP/run-and-log"
  "urr-gate"
  "RTP-check"
  "workflow-lint"
  "code-quality"
  "scorecard"
  "CodeQL"
  "red_team_ci"
  "ci"
)

MISSING_CHECKS=()
for check in "${REQUIRED_CHECKS[@]}"; do
  if echo "$AVAILABLE_CHECKS" | grep -q "^$check$"; then
    echo "✅ $check"
  else
    echo "❌ $check (not yet run)"
    MISSING_CHECKS+=("$check")
  fi
done

if [ ${#MISSING_CHECKS[@]} -gt 0 ]; then
  echo ""
  echo "⚠️  WARNING: ${#MISSING_CHECKS[@]} checks haven't run yet"
  echo "   These must run at least once before enabling protection"
  echo "   Create a test PR to trigger them, or wait for next push"
  echo ""
  read -p "Continue anyway? (y/N) " -n 1 -r
  echo
  if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Aborted. Run checks first."
    exit 1
  fi
fi

echo ""
echo "Applying branch protection to main..."
echo ""

gh api -X PUT repos/$OWNER/$REPO/branches/main/protection --input - <<'JSON'
{
  "required_status_checks": {
    "strict": true,
    "checks": [
      {"context": "sop-v22-conformance"},
      {"context": "VAP/run-and-log"},
      {"context": "urr-gate"},
      {"context": "RTP-check"},
      {"context": "workflow-lint"},
      {"context": "code-quality"},
      {"context": "scorecard"},
      {"context": "CodeQL"},
      {"context": "red_team_ci"},
      {"context": "ci"}
    ]
  },
  "enforce_admins": true,
  "required_pull_request_reviews": {
    "required_approving_review_count": 1
  },
  "restrictions": null
}
JSON

if [ $? -eq 0 ]; then
  echo ""
  echo "✅ Branch protection enabled!"
  echo ""
  echo "Verification:"
  gh api repos/$OWNER/$REPO/branches/main/protection --jq '.required_status_checks.checks[].context'
  echo ""
  echo "Next: Create a proof PR to validate enforcement"
else
  echo ""
  echo "❌ Failed to apply branch protection"
  exit 1
fi

