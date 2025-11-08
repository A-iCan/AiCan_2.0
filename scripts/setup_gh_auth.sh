#!/bin/bash
# GitHub CLI Authentication Setup for CU2
# Supports both token-based and interactive authentication

set -euo pipefail

echo "═══════════════════════════════════════════════════════════"
echo "  GITHUB CLI AUTHENTICATION SETUP"
echo "═══════════════════════════════════════════════════════════"
echo ""

# Check if GitHub CLI is installed
if ! command -v gh &> /dev/null; then
    echo "❌ GitHub CLI not installed"
    echo "   Install with: brew install gh (macOS) or apt install gh (Linux)"
    exit 1
fi

echo "✅ GitHub CLI installed: $(gh --version | head -1)"
echo ""

# Method 1: Check for GH_TOKEN environment variable
if [ -n "${GH_TOKEN:-}" ]; then
    echo "📝 Found GH_TOKEN environment variable"
    echo "$GH_TOKEN" | gh auth login --with-token
    echo "✅ Authenticated using GH_TOKEN"
    gh auth status
    exit 0
fi

# Method 2: Check for GITHUB_TOKEN environment variable
if [ -n "${GITHUB_TOKEN:-}" ]; then
    echo "📝 Found GITHUB_TOKEN environment variable"
    echo "$GITHUB_TOKEN" | gh auth login --with-token
    echo "✅ Authenticated using GITHUB_TOKEN"
    gh auth status
    exit 0
fi

# Method 3: Check for token in .env file
if [ -f "/workspaces/DevAge/.env" ]; then
    if grep -q "GH_TOKEN\|GITHUB_TOKEN" /workspaces/DevAge/.env; then
        echo "📝 Found token in .env file"
        export $(grep "GH_TOKEN\|GITHUB_TOKEN" /workspaces/DevAge/.env | xargs)
        if [ -n "${GH_TOKEN:-}" ]; then
            echo "$GH_TOKEN" | gh auth login --with-token
            echo "✅ Authenticated using token from .env"
            gh auth status
            exit 0
        fi
    fi
fi

# Method 4: Interactive authentication
echo "⚠️  No token found in environment or .env file"
echo ""
echo "Starting interactive authentication..."
echo "This will open a browser window for GitHub authentication."
echo ""
gh auth login --web --scopes "repo,read:org,workflow"
echo "✅ Authentication complete"
gh auth status

