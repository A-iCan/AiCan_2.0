#!/bin/bash
# Verify Producer Console Deployment Status
# Supports CPP protocol for team coordination

set -e

echo "🎯 Producer Console Deployment Verification"
echo "============================================"
echo ""

# Check if Producer Console has GitHub App integration
PRODUCER_CONSOLE_DIR="/Users/nguythe/DevAge/projects/AiCan_2.0/producer-console"

cd "$PRODUCER_CONSOLE_DIR"

echo "📁 Directory: $PRODUCER_CONSOLE_DIR"
echo ""

# Check for .vercel directory
if [ -d ".vercel" ]; then
    echo "✅ Vercel project found"
    
    # Check project.json
    if [ -f ".vercel/project.json" ]; then
        echo "✅ Vercel project config exists"
        cat .vercel/project.json
    fi
else
    echo "⚠️  No .vercel directory found"
fi

echo ""
echo "🔍 Checking for GitHub App integration..."
echo ""

# Check if Vercel project is linked to GitHub
if command -v vercel &> /dev/null; then
    echo "Checking Vercel link status..."
    vercel ls 2>&1 | head -20
else
    echo "⚠️  Vercel CLI not installed (requires user authentication)"
fi

echo ""
echo "📋 Deployment Test Plan:"
echo ""
echo "1. Verify Git remote:"
echo "   cd $PRODUCER_CONSOLE_DIR"
echo "   git remote -v"
echo ""
echo "2. Check GitHub App integration:"
echo "   Go to: https://vercel.com/dashboard"
echo "   Project: producer-console"
echo "   Settings → Git"
echo ""
echo "3. Test auto-deploy:"
echo "   Make a trivial change (e.g., touch test.txt)"
echo "   git add ."
echo "   git commit -m 'Test: Trigger auto-deploy'"
echo "   git push"
echo "   Watch Vercel dashboard for deployment"
echo ""

