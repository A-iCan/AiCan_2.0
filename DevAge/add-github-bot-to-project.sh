#!/bin/bash
# Script to Add GitHub Bot to Vercel Project
# Project: ai-can-read

set -e

echo "🔧 Adding GitHub Bot to Vercel Project: ai-can-read"
echo "===================================================="
echo ""
echo "This script will guide you through adding the GitHub bot to the Vercel project."
echo ""
echo "⚠️  NOTE: This must be done via the Vercel Dashboard (not CLI)."
echo "   The script will provide you with the exact steps."
echo ""
echo "📋 Manual Steps (2-3 minutes):"
echo ""
echo "1. Go to: https://vercel.com/dashboard"
echo ""
echo "2. Click on project: ai-can-read"
echo ""
echo "3. Navigate to: Settings → Members"
echo ""
echo "4. Click: Add"
echo ""
echo "5. Add user: teano-uTTu-9788"
echo ""
echo "6. Assign role: Developer (minimum)"
echo ""
echo "7. Save"
echo ""
echo "⚠️  If the user doesn't exist, you'll need to:"
echo "   - Get the email address for teano-uTTu-9788"
echo "   - Add that email address instead"
echo ""
echo "✅ Once completed, CC2 will execute the deployment automatically."
echo ""
echo "Press Enter to continue..."
read

echo ""
echo "✅ Manual steps provided above. Proceeding to verify..."
echo ""

# Check if Vercel CLI is available
if command -v vercel &> /dev/null; then
    echo "📡 Checking Vercel project status..."
    cd /Users/nguythe/DevAge/aican-read-v4 2>/dev/null || cd /Users/nguythe/DevAge/projects/AiCan_Read 2>/dev/null || echo "⚠️  Could not find project directory"
    
    if [ -f ".vercel/project.json" ]; then
        echo "✅ Vercel project configuration found"
        cat .vercel/project.json
    else
        echo "⚠️  No .vercel directory found - project may not be linked"
    fi
else
    echo "⚠️  Vercel CLI not found - install with: npm i -g vercel"
fi

echo ""
echo "✅ Script complete. Follow the manual steps above to add the bot."
echo ""
