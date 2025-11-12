#!/bin/bash

# Fly.io Deployment Manager
# Check, monitor, and optimize Fly.io apps

echo "════════════════════════════════════════════════════════════════════"
echo "🚀 Fly.io Deployment Manager"
echo "════════════════════════════════════════════════════════════════════"
echo ""

# Check if fly CLI is installed
if ! command -v fly &> /dev/null; then
    echo "⚠️  Fly CLI not installed"
    echo ""
    echo "OPTION 1: Install Fly CLI (Recommended)"
    echo "────────────────────────────────────"
    echo "  brew install flyctl"
    echo ""
    echo "  Then run:"
    echo "  fly auth login"
    echo "  bash $0"
    echo ""
    echo "OPTION 2: Check via Web Dashboard"
    echo "────────────────────────────────────"
    echo "  1. Visit: https://fly.io/dashboard"
    echo "  2. Login with your account"
    echo "  3. View 'Apps' section"
    echo "  4. Check status and scaling of each app"
    echo "  5. Click app → Settings → Scaling to adjust"
    echo ""
    echo "OPTION 3: Install Fly CLI via Homebrew"
    echo "────────────────────────────────────"
    echo "  • Run: brew install flyctl"
    echo "  • Then: flyctl auth login"
    echo "  • Then: flyctl apps list"
    echo ""
    exit 0
fi

echo "✅ Fly CLI found"
echo ""

# Check authentication
if ! fly auth whoami &>/dev/null; then
    echo "❌ Not authenticated"
    echo ""
    echo "Run: fly auth login"
    exit 1
fi

echo "✅ Authenticated"
echo ""

echo "📋 Listing all Fly.io apps..."
echo "─────────────────────────────────────────"
echo ""

fly apps list

echo ""
echo "════════════════════════════════════════════════════════════════════"
echo "💰 Cost Optimization Guide"
echo "════════════════════════════════════════════════════════════════════"
echo ""

echo "For each app:"
echo ""
echo "1. If NOT in use → Scale to 0 (FREE)"
echo "   Command: fly scale count 0 -a <app-name>"
echo ""
echo "2. If occasionally used → Keep 1 shared VM (~$0.27/month)"
echo "   Command: fly scale count 1 -a <app-name>"
echo ""
echo "3. If actively used → Keep running as needed"
echo "   Monitor: https://fly.io/dashboard"
echo ""

echo "════════════════════════════════════════════════════════════════════"
echo "📊 Detailed App Status"
echo "════════════════════════════════════════════════════════════════════"
echo ""

# Get list of apps
APPS=$(fly apps list 2>/dev/null | tail -n +2 | awk '{print $1}' | grep -v '^$')

if [ -z "$APPS" ]; then
    echo "✅ No apps found (you may have no running deployments)"
    exit 0
fi

count=0
for app in $APPS; do
    count=$((count + 1))
    echo "[$count] App: $app"
    echo "    ─────────────────────────────────────"
    
    # Get status
    STATUS=$(fly status -a "$app" 2>/dev/null | head -5)
    echo "$STATUS" | sed 's/^/    /'
    
    echo ""
done

echo "════════════════════════════════════════════════════════════════════"
echo "🎯 Common Commands"
echo "════════════════════════════════════════════════════════════════════"
echo ""
echo "List all apps:"
echo "  fly apps list"
echo ""
echo "Get app status:"
echo "  fly status -a <app-name>"
echo ""
echo "Scale app (change instance count):"
echo "  fly scale count 0 -a <app-name>     # Stop (free)"
echo "  fly scale count 1 -a <app-name>     # Start (minimal cost)"
echo ""
echo "View billing:"
echo "  https://fly.io/dashboard → Billing"
echo ""
echo "Detailed app info:"
echo "  fly apps info -a <app-name>"
echo ""

