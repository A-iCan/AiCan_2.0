#!/bin/bash

# Setup GitHub repository for AiCan Agent System

echo "🚀 Setting up AiCan Agent System GitHub repository..."

# Check if gh CLI is installed
if ! command -v gh &> /dev/null; then
    echo "❌ GitHub CLI (gh) is not installed. Please install it first:"
    echo "   brew install gh"
    exit 1
fi

# Check if authenticated
if ! gh auth status &> /dev/null; then
    echo "❌ Not authenticated with GitHub. Please run:"
    echo "   gh auth login"
    exit 1
fi

# Create repository
echo "📦 Creating GitHub repository..."
gh repo create aican-agent-system \
    --public \
    --description "Production-ready multi-agent orchestration system with research-backed patterns" \
    --add-readme=false \
    --license MIT \
    --clone=false

# Add remote
echo "🔗 Adding remote origin..."
git remote add origin https://github.com/$(gh api user --jq .login)/aican-agent-system.git

# Push to GitHub
echo "📤 Pushing to GitHub..."
git push -u origin main

# Set up repository settings
echo "⚙️  Configuring repository settings..."

# Enable features
gh api repos/$(gh api user --jq .login)/aican-agent-system \
    --method PATCH \
    -f has_issues=true \
    -f has_projects=true \
    -f has_wiki=true \
    -f has_downloads=true

# Add topics
gh api repos/$(gh api user --jq .login)/aican-agent-system/topics \
    --method PUT \
    -f names='["ai-agents","multi-agent-systems","orchestration","langchain","langgraph","production-ready","research-backed","openai","anthropic","google","microsoft"]'

# Create initial issues
echo "📋 Creating initial issues..."

gh issue create \
    --title "Add comprehensive test suite" \
    --body "Create unit tests for all agents and orchestrator components" \
    --label "enhancement,testing"

gh issue create \
    --title "Create API documentation" \
    --body "Generate API documentation using Sphinx" \
    --label "documentation"

gh issue create \
    --title "Add monitoring dashboards" \
    --body "Create Grafana dashboards for production monitoring" \
    --label "enhancement,monitoring"

echo "✅ Repository setup complete!"
echo "🔗 View your repository at: https://github.com/$(gh api user --jq .login)/aican-agent-system"
