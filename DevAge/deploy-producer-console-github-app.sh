#!/bin/bash
# Deploy Producer Console via GitHub App Auto-Deploy
# CC1 reports rebuild complete, ready for Phase 2

set -e

echo "🚀 Producer Console Deployment (GitHub App)"
echo "============================================"
echo ""

# Navigate to producer-console
cd /Users/nguythe/DevAge/projects/AiCan_2.0/producer-console

echo "📁 Current directory: $(pwd)"
echo ""

# Verify .next directory exists
if [ ! -d ".next" ]; then
    echo "❌ Error: .next directory not found"
    echo "   Run: npm run build"
    exit 1
fi

echo "✅ Build directory found: $(du -sh .next | awk '{print $1}')"
echo ""

# Check git status
echo "📊 Git Status:"
git status --short || echo "Not a git repository"
echo ""

# Stage and commit changes
echo "📝 Staging changes..."
git add .next package*.json next.config.js vercel.json || echo "No changes to stage"
echo ""

# Commit changes
COMMIT_MSG="deploy: Producer Console rebuild complete (11MB .next directory)"
if git diff --cached --quiet; then
    echo "ℹ️  No changes to commit"
else
    echo "💾 Committing changes..."
    git commit -m "$COMMIT_MSG" || echo "Commit failed or no changes"
fi
echo ""

# Push to main (triggers Vercel GitHub App)
echo "🚀 Pushing to main (triggers Vercel deployment)..."
echo "   Note: This will trigger GitHub App auto-deploy"
echo ""
read -p "Proceed with git push? (y/n): " confirm

if [ "$confirm" = "y" ]; then
    git push origin main
    echo ""
    echo "✅ Push complete! Vercel deployment triggered via GitHub App"
    echo ""
    echo "📊 Next steps:"
    echo "1. Monitor deployment: https://vercel.com/dashboard"
    echo "2. Check build logs for status"
    echo "3. Access dashboard at generated URL"
else
    echo "⏸️  Push cancelled"
fi

echo ""

