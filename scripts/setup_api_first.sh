#!/bin/bash
# API-First Automation Setup Script
# This script helps configure the GitHub secrets needed for API-first automation

set -e

echo "========================================="
echo "API-First Automation Setup"
echo "========================================="
echo ""
echo "This script will guide you through setting up the API keys"
echo "and budget limits for API-first automation."
echo ""

# Check if gh CLI is installed
if ! command -v gh &> /dev/null; then
    echo "❌ GitHub CLI (gh) is not installed."
    echo "   Install it from: https://cli.github.com/"
    echo "   macOS: brew install gh"
    echo "   Ubuntu: sudo apt install gh"
    exit 1
fi

echo "✅ GitHub CLI detected"
echo ""

# Check if user is authenticated
if ! gh auth status &> /dev/null; then
    echo "❌ Not authenticated with GitHub CLI"
    echo "   Run: gh auth login"
    exit 1
fi

echo "✅ GitHub CLI authenticated"
echo ""

# Prompt for API keys
echo "========================================="
echo "Step 1: Configure API Keys"
echo "========================================="
echo ""
echo "You will need API keys from:"
echo "  1. Google AI Studio (https://makersuite.google.com/app/apikey)"
echo "  2. Anthropic Console (https://console.anthropic.com/)"
echo "  3. OpenAI Platform (https://platform.openai.com/api-keys)"
echo ""

read -p "Do you want to set API keys now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    # Gemini API Key
    read -p "Enter your GEMINI_API_KEY: " GEMINI_KEY
    if [ -n "$GEMINI_KEY" ]; then
        gh secret set GEMINI_API_KEY --body "$GEMINI_KEY"
        echo "✅ GEMINI_API_KEY set"
    fi
    
    # Anthropic API Key
    read -p "Enter your ANTHROPIC_API_KEY: " ANTHROPIC_KEY
    if [ -n "$ANTHROPIC_KEY" ]; then
        gh secret set ANTHROPIC_API_KEY --body "$ANTHROPIC_KEY"
        echo "✅ ANTHROPIC_API_KEY set"
    fi
    
    # OpenAI API Key
    read -p "Enter your OPENAI_API_KEY: " OPENAI_KEY
    if [ -n "$OPENAI_KEY" ]; then
        gh secret set OPENAI_API_KEY --body "$OPENAI_KEY"
        echo "✅ OPENAI_API_KEY set"
    fi
else
    echo "⏭️  Skipping API key setup"
    echo "   You can set them later with:"
    echo "   gh secret set GEMINI_API_KEY --body 'your_key'"
    echo "   gh secret set ANTHROPIC_API_KEY --body 'your_key'"
    echo "   gh secret set OPENAI_API_KEY --body 'your_key'"
fi

echo ""
echo "========================================="
echo "Step 2: Configure Budget Limits"
echo "========================================="
echo ""

read -p "Set daily budget limit in USD? (default: 25) " BUDGET
BUDGET=${BUDGET:-25}
gh secret set DAILY_BUDGET_USD --body "$BUDGET"
echo "✅ DAILY_BUDGET_USD set to $BUDGET"

read -p "Set daily Gemini API call limit? (default: 5000) " GEMINI_LIMIT
GEMINI_LIMIT=${GEMINI_LIMIT:-5000}
gh secret set DAILY_GEMINI_LIMIT --body "$GEMINI_LIMIT"
echo "✅ DAILY_GEMINI_LIMIT set to $GEMINI_LIMIT"

read -p "Set daily Anthropic API call limit? (default: 5000) " ANTHROPIC_LIMIT
ANTHROPIC_LIMIT=${ANTHROPIC_LIMIT:-5000}
gh secret set DAILY_ANTHROPIC_LIMIT --body "$ANTHROPIC_LIMIT"
echo "✅ DAILY_ANTHROPIC_LIMIT set to $ANTHROPIC_LIMIT"

read -p "Set daily OpenAI API call limit? (default: 5000) " OPENAI_LIMIT
OPENAI_LIMIT=${OPENAI_LIMIT:-5000}
gh secret set DAILY_OPENAI_LIMIT --body "$OPENAI_LIMIT"
echo "✅ DAILY_OPENAI_LIMIT set to $OPENAI_LIMIT"

echo ""
echo "========================================="
echo "Setup Complete!"
echo "========================================="
echo ""
echo "✅ GitHub secrets configured"
echo "✅ Budget limits set"
echo ""
echo "Next steps:"
echo "  1. Run API smoke tests: ./scripts/api_smoke_tests/run_all_tests.sh"
echo "  2. Review documentation: docs/API_FIRST_SETUP.md"
echo "  3. Monitor budget usage in GitHub Actions"
echo ""
echo "The budget_guard workflow will run hourly to monitor spending."
echo "You'll receive GitHub issues if usage exceeds 80% of the daily budget."
echo ""
