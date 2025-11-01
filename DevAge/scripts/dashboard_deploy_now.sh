#!/bin/bash

# One-Command Dashboard Deployment
# This script opens the Vercel GitHub App installation page automatically

echo "🚀 Opening Vercel GitHub App Installation..."
echo ""
echo "This will:"
echo "  1. Open GitHub App installation page"
echo "  2. Let you select the AiCan_2.0 repository"
echo "  3. Complete installation (1 click)"
echo "  4. Dashboard will deploy automatically (2-3 minutes)"
echo ""

# Try to open the URL in default browser
if command -v open &> /dev/null; then
    # macOS
    open "https://github.com/apps/vercel/installations/new"
    echo "✅ Browser opened: https://github.com/apps/vercel/installations/new"
elif command -v xdg-open &> /dev/null; then
    # Linux
    xdg-open "https://github.com/apps/vercel/installations/new"
    echo "✅ Browser opened: https://github.com/apps/vercel/installations/new"
elif command -v start &> /dev/null; then
    # Windows
    start "https://github.com/apps/vercel/installations/new"
    echo "✅ Browser opened: https://github.com/apps/vercel/installations/new"
else
    echo "⚠️  Could not auto-open browser"
    echo ""
    echo "Manual: Copy and paste this URL:"
    echo "→ https://github.com/apps/vercel/installations/new"
fi

echo ""
echo "Then come back and run:"
echo "→ bash /Users/nguythe/DevAge/scripts/check_dashboard_deployment.sh"
echo ""
