#!/bin/bash
# Producer Console Deployment Script
# Run this after accepting Vercel team invite

set -e

echo "🚀 Deploying Producer Console to Vercel"
echo "=========================================="
echo ""

# Navigate to producer-console
cd /Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/producer-console

echo "📁 Current directory: $(pwd)"
echo ""

# Deploy to production using npx (no global install needed)
echo "🚀 Deploying to Vercel production..."
echo "Press Enter to select 'producer-console' project..."
npx vercel --prod --yes 2>&1 | grep -v "^?"

echo ""
echo "✅ Deployment initiated!"
echo ""
echo "📝 Next steps:"
echo "1. Check deployment at: https://vercel.com/dashboard"
echo "2. Wait 2-3 minutes for build"
echo "3. Access dashboard at generated URL"
echo ""

