#!/bin/bash

# Open GitHub repository creation page with pre-filled information
echo "🚀 Opening GitHub to create AiCan repository..."

# Repository details
REPO_NAME="aican"
DESCRIPTION="Production-ready multi-agent orchestration system with research-backed patterns from OpenAI, Anthropic, Google, and Microsoft"

# Open GitHub new repository page
open "https://github.com/new?name=$REPO_NAME&description=$(echo "$DESCRIPTION" | sed 's/ /%20/g')&visibility=public"

echo "✅ GitHub opened in browser"
echo ""
echo "📋 Instructions:"
echo "1. Repository name: aican (already filled)"
echo "2. Description: (already filled)"
echo "3. Set as Public (already selected)"
echo "4. DO NOT initialize with README"
echo "5. Click 'Create repository'"
echo ""
echo "After creating the repository, run:"
echo "git remote add origin https://github.com/YOUR_USERNAME/aican.git"
echo "git push -u origin main"
