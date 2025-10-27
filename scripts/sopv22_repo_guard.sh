#!/usr/bin/env bash
#
# sopv22_repo_guard.sh - SOP v22 Repository Governance Automation
#
# Purpose:
#   Automate GitHub repository settings and branch protection rules
#   consistent with SOP v22 F²S² principles (Fast, Safe, Simple, Scalable).
#
# Usage:
#   export OWNER="your-org-or-username"
#   export REPO="your-repo-name"
#   export BRANCH="main"  # optional, defaults to "main"
#   export GITHUB_TOKEN="ghp_..."  # required for gh CLI authentication
#   ./scripts/sopv22_repo_guard.sh
#
# Requirements:
#   - gh CLI installed and authenticated (GITHUB_TOKEN environment variable)
#   - Repository admin permissions
#   - GitHub App secrets configured (GITHUB_APP_PRIVATE_KEY, GITHUB_APP_ID, GITHUB_INSTALLATION_ID)
#   - RELAY_HMAC_SECRET configured for Trusted Bridge
#
# What it does:
#   1. Configure repository merge settings (disable merge commits and rebase, enable squash and auto-merge)
#   2. Set Actions permissions (write token, allow Actions to approve PRs)
#   3. Apply branch protection rules with required status checks
#   4. Attempt to enable commit signature verification (best effort)
#
# SOP v22 Conformance:
#   - Enforces required checks: "SOP v22 Conformance / conformance", "ci", "code-quality", 
#     "scorecard", "CodeQL", "workflow-lint", "red_team_ci"
#   - Requires Code Owners approval
#   - Dismisses stale reviews
#   - Requires conversation resolution
#   - Enforces rules for admins
#   - Requires branch to be up-to-date before merge

set -euo pipefail

# Configuration
OWNER="${OWNER:-}"
REPO="${REPO:-}"
BRANCH="${BRANCH:-main}"

# Validation
if [[ -z "$OWNER" ]]; then
  echo "❌ ERROR: OWNER environment variable not set"
  echo "Usage: export OWNER=your-org-or-username"
  exit 1
fi

if [[ -z "$REPO" ]]; then
  echo "❌ ERROR: REPO environment variable not set"
  echo "Usage: export REPO=your-repo-name"
  exit 1
fi

if ! command -v gh &> /dev/null; then
  echo "❌ ERROR: gh CLI not found. Please install: https://cli.github.com/"
  exit 1
fi

echo "🔧 SOP v22 Repository Guard - Configuring $OWNER/$REPO"
echo ""

# Step 1: Configure repository settings
echo "📋 Step 1: Configuring repository merge settings..."

gh api \
  --method PATCH \
  -H "Accept: application/vnd.github+json" \
  "/repos/$OWNER/$REPO" \
  -f allow_merge_commit=false \
  -f allow_rebase_merge=false \
  -f allow_squash_merge=true \
  -f allow_auto_merge=true \
  -f delete_branch_on_merge=true \
  -f allow_update_branch=true \
  -f use_squash_pr_title_as_default=true \
  > /dev/null

echo "  ✅ Merge settings configured:"
echo "     - Merge commits: disabled"
echo "     - Rebase merge: disabled"
echo "     - Squash merge: enabled"
echo "     - Auto-merge: enabled"
echo "     - Delete head branches: enabled"
echo "     - Update branch suggestions: enabled"
echo "     - Use PR title as squash commit message: enabled"
echo ""

# Step 2: Configure Actions permissions
echo "📋 Step 2: Configuring GitHub Actions permissions..."

gh api \
  --method PUT \
  -H "Accept: application/vnd.github+json" \
  "/repos/$OWNER/$REPO/actions/permissions" \
  -f default_workflow_permissions=write \
  -F can_approve_pull_request_reviews=true \
  > /dev/null

echo "  ✅ Actions permissions configured:"
echo "     - Default token permissions: write"
echo "     - Can approve pull request reviews: enabled"
echo ""

# Step 3: Apply branch protection rules
echo "📋 Step 3: Applying branch protection for '$BRANCH'..."

# Define required status checks for SOP v22 compliance
REQUIRED_CHECKS='[
  "SOP v22 Conformance / sop-v22-conformance",
  "ci",
  "code-quality",
  "scorecard / Scorecard analysis",
  "CodeQL",
  "workflow-lint",
  "red_team_ci"
]'

# shellcheck disable=SC2102
# Note: Bracket notation in parameter names (e.g., field[subfield]=value) is valid gh CLI syntax
# for nested JSON fields, not shell glob patterns.
gh api \
  --method PUT \
  -H "Accept: application/vnd.github+json" \
  "/repos/$OWNER/$REPO/branches/$BRANCH/protection" \
  -f required_status_checks[strict]=true \
  -f "required_status_checks[checks]=$REQUIRED_CHECKS" \
  -F required_pull_request_reviews[dismiss_stale_reviews]=true \
  -F required_pull_request_reviews[require_code_owner_reviews]=true \
  -F required_pull_request_reviews[required_approving_review_count]=1 \
  -f required_conversation_resolution[enabled]=true \
  -f enforce_admins[enabled]=true \
  -F allow_force_pushes=false \
  -F allow_deletions=false \
  -F required_linear_history=false \
  -f restrictions=null \
  > /dev/null

echo "  ✅ Branch protection configured for '$BRANCH':"
echo "     - Required status checks:"
echo "       • SOP v22 Conformance / sop-v22-conformance"
echo "       • ci"
echo "       • code-quality"
echo "       • scorecard / Scorecard analysis"
echo "       • CodeQL"
echo "       • workflow-lint"
echo "       • red_team_ci"
echo "     - Require branches to be up to date: enabled"
echo "     - Dismiss stale reviews: enabled"
echo "     - Require Code Owner reviews: enabled"
echo "     - Required approving reviews: 1"
echo "     - Require conversation resolution: enabled"
echo "     - Enforce for administrators: enabled"
echo "     - Allow force pushes: disabled"
echo "     - Allow deletions: disabled"
echo ""

# Step 4: Attempt to enable required commit signatures (best effort)
echo "📋 Step 4: Enabling required commit signatures (best effort)..."

if gh api \
  --method PATCH \
  -H "Accept: application/vnd.github+json" \
  "/repos/$OWNER/$REPO/branches/$BRANCH/protection/required_signatures" \
  2>/dev/null; then
  echo "  ✅ Required commit signatures enabled"
else
  echo "  ⚠️  Required commit signatures not available (organization feature or permissions issue)"
  echo "     This is optional and does not affect SOP v22 compliance"
fi
echo ""

echo "✅ SOP v22 Repository Guard configuration complete!"
echo ""
echo "Next steps:"
echo "  1. Verify secrets are configured:"
echo "     - GITHUB_APP_PRIVATE_KEY"
echo "     - GITHUB_APP_ID"
echo "     - GITHUB_INSTALLATION_ID"
echo "     - RELAY_HMAC_SECRET"
echo "  2. Test a PR to ensure status checks run correctly"
echo "  3. Consider enabling merge queue if 'require branch up-to-date' causes churn"
echo "  4. Review branch protection rules in GitHub UI: https://github.com/$OWNER/$REPO/settings/branches"
echo ""
