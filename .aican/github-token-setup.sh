#!/usr/bin/env bash
# GitHub Token Setup Script for Copilot MCP Integration
# Research-validated configuration for enterprise GitHub Copilot workflows

set -euo pipefail

echo "🔑 GitHub Copilot MCP Integration Setup"
echo "======================================="

# Check if token is already configured
if [[ -n "${GITHUB_TOKEN:-}" ]]; then
    echo "✅ GITHUB_TOKEN already configured (${#GITHUB_TOKEN} chars)"
    exit 0
fi

echo ""
echo "For full GitHub Copilot Enterprise integration, you need a GitHub token with:"
echo "  • repo scope (repository access)"
echo "  • read:org scope (organization access)"  
echo "  • read:user scope (user profile access)"
echo ""

echo "Steps to configure:"
echo "1. Visit: https://github.com/settings/tokens"
echo "2. Click 'Generate new token (classic)'"
echo "3. Select required scopes: repo, read:org, read:user"
echo "4. Copy the generated token"
echo "5. Run: export GITHUB_TOKEN=your_token_here"
echo "6. Add to ~/.bashrc or ~/.zshrc for persistence:"
echo "   echo 'export GITHUB_TOKEN=your_token' >> ~/.bashrc"
echo ""

echo "Once configured, GitHub Copilot will have:"
echo "  ✓ Full repository context via MCP"
echo "  ✓ Autonomous coding agent capabilities"
echo "  ✓ Multi-model routing optimization"
echo "  ✓ Enterprise security compliance"
echo ""

echo "🔐 Security Note: Keep your token secure and never commit it to repositories"