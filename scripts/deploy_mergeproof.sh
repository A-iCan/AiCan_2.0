#!/bin/bash
# Deploy MergeProof landing page to public URL
# Day 1: Cash Register Online

set -e

REPO_ROOT="/Users/nguythe/AiCan_2.0"
DOCS_DIR="$REPO_ROOT/DevAge/docs"

echo "🚀 Deploying MergeProof landing page..."

# Option 1: Vercel (if authenticated)
if command -v vercel &> /dev/null; then
    echo "📦 Deploying via Vercel..."
    cd "$DOCS_DIR"
    vercel --prod --yes
    echo "✅ Deployed! Check output above for URL"
    exit 0
fi

# Option 2: GitHub Pages
echo "📦 Preparing for GitHub Pages..."
cd "$REPO_ROOT"

# Ensure mergeproof.html is in docs
if [ ! -f "$DOCS_DIR/mergeproof.html" ]; then
    echo "❌ mergeproof.html not found!"
    exit 1
fi

# Create index.html if needed
if [ ! -f "$DOCS_DIR/index.html" ]; then
    cp "$DOCS_DIR/mergeproof.html" "$DOCS_DIR/index.html"
fi

# Commit and push (user will need to enable Pages in GitHub settings)
git add "$DOCS_DIR/mergeproof.html" "$DOCS_DIR/index.html" 2>/dev/null || true
git commit -m "feat: Deploy MergeProof landing page for Day 1 cash-flow sprint" 2>/dev/null || echo "No changes to commit"

echo "✅ Files ready for GitHub Pages"
echo "📝 Next steps:"
echo "   1. Push to main: git push origin main"
echo "   2. Enable GitHub Pages in repo settings"
echo "   3. Set source to '/docs' folder"
echo "   4. URL will be: https://A-iCan.github.io/AiCan_2.0/mergeproof.html"

