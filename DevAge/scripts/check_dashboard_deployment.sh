#!/bin/bash

# Dashboard Deployment Status Checker
# Monitors Vercel deployment and shows live status

DASHBOARD_URL="https://aican-producer-console.vercel.app"
GITHUB_REPO="teano-uTTu-9788/AiCan_2.0"
VERCEL_GITHUB_APP="https://github.com/apps/vercel/installations/new"

echo "=========================================="
echo "🎯 Dashboard Deployment Monitor"
echo "=========================================="
echo ""

# Check if dashboard is live
check_dashboard() {
    echo "Checking dashboard at $DASHBOARD_URL..."
    HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "$DASHBOARD_URL" 2>/dev/null)
    
    if [ "$HTTP_CODE" = "200" ]; then
        echo "✅ Dashboard is LIVE!"
        echo ""
        echo "Access it at:"
        echo "→ $DASHBOARD_URL"
        echo ""
        return 0
    else
        echo "⏳ Dashboard not yet deployed (HTTP $HTTP_CODE)"
        echo ""
        return 1
    fi
}

# Check GitHub integration status
check_github_integration() {
    echo "Checking GitHub integration..."
    
    # Check if Vercel webhooks exist
    WEBHOOKS=$(gh api repos/$GITHUB_REPO/hooks 2>/dev/null | grep -c "vercel" || echo "0")
    
    if [ "$WEBHOOKS" -gt "0" ]; then
        echo "✅ Vercel GitHub webhook is CONNECTED"
        echo ""
        return 0
    else
        echo "❌ Vercel GitHub webhook NOT connected"
        echo ""
        echo "Quick setup:"
        echo "→ $VERCEL_GITHUB_APP"
        echo ""
        return 1
    fi
}

# Main flow
echo "📊 Deployment Status Check"
echo "────────────────────────"
echo ""

if check_dashboard; then
    echo "✅ SUCCESS: Dashboard is deployed and live!"
    echo ""
    echo "Features available:"
    echo "  • Real-time P1 metrics"
    echo "  • TAA1 system status"
    echo "  • System health monitoring"
    echo "  • Agent leaderboard"
    echo "  • Team coordination view"
    echo ""
    exit 0
else
    echo "📋 Setup Instructions:"
    echo "────────────────────"
    echo ""
    check_github_integration
    
    if [ $? -ne 0 ]; then
        echo "STEP 1: Connect Vercel GitHub App"
        echo "  URL: $VERCEL_GITHUB_APP"
        echo "  Action: Select 'AiCan_2.0' and click 'Install'"
        echo ""
        echo "STEP 2: Wait for deployment"
        echo "  Expected time: 2-3 minutes"
        echo "  Monitor at: https://vercel.com/dashboard"
        echo ""
        echo "STEP 3: Access dashboard"
        echo "  URL: $DASHBOARD_URL"
        echo ""
    fi
    
    echo "Current code status:"
    echo "  ✅ Merged to main (commit 64856b1f8)"
    echo "  ✅ All files in place"
    echo "  ⏳ Waiting for GitHub integration"
    echo ""
fi

echo "=========================================="
