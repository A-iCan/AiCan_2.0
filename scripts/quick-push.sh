#!/bin/bash

echo "🚀 Quick Push to GitHub - AiCan Official Repository"
echo "=================================================="

# Check if remote exists
if git remote -v | grep -q "origin"; then
    echo "✅ Remote already configured"
    echo "Current remotes:"
    git remote -v
else
    echo "❌ No remote configured"
    echo ""
    echo "Please run one of these commands first:"
    echo ""
    echo "For SSH:"
    echo "git remote add origin git@github.com:YOUR_USERNAME/aican.git"
    echo ""
    echo "For HTTPS:"
    echo "git remote add origin https://github.com/YOUR_USERNAME/aican.git"
    echo ""
    echo "Replace YOUR_USERNAME with your GitHub username"
    exit 1
fi

# Check if we can access remote
echo ""
echo "🔍 Testing remote connection..."
if git ls-remote origin > /dev/null 2>&1; then
    echo "✅ Remote connection successful"
else
    echo "❌ Cannot connect to remote. Please check:"
    echo "1. Repository exists on GitHub"
    echo "2. You have access permissions"
    echo "3. Authentication is set up correctly"
    exit 1
fi

# Push to GitHub
echo ""
echo "📤 Pushing to GitHub..."
git push -u origin main

if [ $? -eq 0 ]; then
    echo ""
    echo "🎉 SUCCESS! AiCan repository pushed to GitHub!"
    echo ""
    echo "Your repository is now available at:"
    REMOTE_URL=$(git remote get-url origin)
    echo "$REMOTE_URL"
    echo ""
    echo "Next steps:"
    echo "1. Configure repository settings on GitHub"
    echo "2. Add topics and description"
    echo "3. Set up branch protection rules"
    echo "4. Configure GitHub Pages for documentation"
    echo ""
    echo "See SETUP_OFFICIAL_REPO.md for detailed instructions"
else
    echo ""
    echo "❌ Push failed. Please check error messages above."
fi
