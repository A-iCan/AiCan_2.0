#!/bin/bash
# CG_FIX_GITHUB_AUTH.sh - 5-gate diagnostic for GitHub App auth + path validation
# Part of C³ coordination loop for zero-relay workflow validation

set -uo pipefail  # Removed -e to allow better error handling

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

echo "🔍 Running 5-gate GitHub App diagnostic..."
echo "Repository: $REPO_ROOT"
echo ""

# Gate 1: PAT/gh CLI scopes
echo "[1/5] Checking gh CLI authentication..."
PAT_STATUS="SKIP"
if command -v gh >/dev/null 2>&1; then
    if gh auth status >/dev/null 2>&1; then
        PAT_STATUS="OK"
        echo "✅ gh CLI authenticated"
    else
        PAT_STATUS="FIX"
        echo "❌ gh CLI not authenticated"
    fi
else
    echo "⚠️  gh CLI not installed (non-critical for workflow)"
fi
echo ""

# Gate 2: Required repository secrets
echo "[2/5] Checking repository secrets (via GitHub Actions context)..."
SECRETS_STATUS="SKIP"
if [ -n "${GITHUB_WORKSPACE:-}" ]; then
    # Running in GitHub Actions context
    echo "ℹ️  Running in GitHub Actions environment"
    if [ -n "${GITHUB_TOKEN:-}" ]; then
        echo "✅ GITHUB_TOKEN available"
        SECRETS_STATUS="OK"
    else
        echo "ℹ️  GITHUB_TOKEN not available in this context (normal for some workflow steps)"
        SECRETS_STATUS="SKIP"
    fi
    
    if [ -n "${BRIDGE_HMAC_SECRET:-}" ]; then
        echo "✅ BRIDGE_HMAC_SECRET available"
    else
        echo "ℹ️  BRIDGE_HMAC_SECRET not in current context (verify in intake workflows)"
    fi
else
    # Running locally
    echo "ℹ️  Not running in GitHub Actions - cannot verify secrets locally"
    echo "   Secrets are only available during workflow execution"
    SECRETS_STATUS="SKIP"
fi
echo ""

# Gate 3: GitHub App JWT/installation token (workflow-level check)
echo "[3/5] Checking GitHub App configuration..."
APP_STATUS="OK"
if [ -f ".github/workflows/comment_intake_to_outbox.yml" ]; then
    if grep -q "permissions:" ".github/workflows/comment_intake_to_outbox.yml"; then
        echo "✅ Workflow has permissions configuration"
    else
        APP_STATUS="FIX"
        echo "❌ Workflow missing permissions configuration"
    fi
else
    APP_STATUS="FIX"
    echo "❌ comment_intake_to_outbox.yml not found"
fi
echo ""

# Gate 4: HMAC repository_dispatch validation
echo "[4/5] Checking HMAC dispatch workflows..."
DISPATCH_STATUS="OK"
if [ -f ".github/workflows/bus_dispatch_intake.yml" ]; then
    if grep -q "BRIDGE_HMAC_SECRET" ".github/workflows/bus_dispatch_intake.yml"; then
        echo "✅ HMAC validation present in dispatch workflow"
    else
        DISPATCH_STATUS="FIX"
        echo "❌ HMAC validation missing"
    fi
else
    DISPATCH_STATUS="FIX"
    echo "❌ bus_dispatch_intake.yml not found"
fi
echo ""

# Gate 5: Workflow path validation (THE CRITICAL FIX)
echo "[5/5] Checking workflow path configuration..."
PATH_STATUS="OK"

# Check for INCORRECT usage of DevAge/bus/outbox (should be bus/outbox)
INCORRECT_PATHS=$(grep -r "DevAge/bus/outbox" .github/workflows/ --include="*.yml" | \
    grep -v ".deprecated" | \
    grep -v "DevAge/bridge/inbox" | \
    wc -l)

if [ "$INCORRECT_PATHS" -eq 0 ]; then
    echo "✅ All workflows use canonical path: bus/outbox"
    echo "   (Workflows should create bus/outbox/, not use DevAge/bus/outbox/)"
    
    # Check that workflows reference the canonical path
    CANONICAL_REFS=$(grep -r "mkdir -p bus/outbox\|>> bus/outbox/bus_outbox.jsonl" .github/workflows/ --include="*.yml" | wc -l)
    if [ "$CANONICAL_REFS" -gt 0 ]; then
        echo "✅ Found $CANONICAL_REFS references to canonical bus/outbox path"
    else
        PATH_STATUS="WARN"
        echo "⚠️  No workflows reference bus/outbox (verify intake workflow exists)"
    fi
else
    PATH_STATUS="FIX"
    echo "❌ Found $INCORRECT_PATHS workflow(s) incorrectly using 'DevAge/bus/outbox'"
    echo "   Canonical path is 'bus/outbox' (at repo root)"
    echo "   Run: grep -r 'DevAge/bus/outbox' .github/workflows/ --include='*.yml'"
fi
echo ""

# Summary
echo "═══════════════════════════════════════════════════════════"
echo "AUTH SUMMARY => PAT:$PAT_STATUS,SECRETS:$SECRETS_STATUS,APP:$APP_STATUS,DISPATCH:$DISPATCH_STATUS,PATH:$PATH_STATUS"
echo "═══════════════════════════════════════════════════════════"
echo ""

# Recommendations
if [ "$PATH_STATUS" = "FIX" ]; then
    echo "🔧 ACTION REQUIRED: Fix workflow paths"
    echo "   Change 'bus/outbox' to 'DevAge/bus/outbox' in:"
    grep -r "bus/outbox" .github/workflows/ --include="*.yml" -l | \
        grep -v ".deprecated" || echo "   (No files found - may already be fixed)"
    exit 1
elif [ "$APP_STATUS" = "FIX" ] || [ "$DISPATCH_STATUS" = "FIX" ]; then
    echo "⚠️  WARNING: Workflow configuration issues detected"
    exit 1
elif [ "$SECRETS_STATUS" = "FIX" ] || [ "$SECRETS_STATUS" = "WARN" ]; then
    echo "⚠️  WARNING: Secrets may need configuration (verify in GitHub Actions)"
    echo "   This is expected when running locally"
    exit 0
elif [ "$PAT_STATUS" = "FIX" ]; then
    echo "ℹ️  INFO: gh CLI not authenticated (non-critical for workflows)"
    exit 0
else
    echo "✅ All gates passed! Zero-relay workflow ready for testing."
    echo ""
    echo "Next steps:"
    echo "1. Post a comment with \`\`\`bus directive to trigger intake"
    echo "2. Verify git detects changes to DevAge/bus/outbox/bus_outbox.jsonl"
    echo "3. Confirm publisher workflow processes the directive"
    exit 0
fi

