#!/bin/bash
# Auto-generated vault credential loader
# This script automatically loads all credentials from the enterprise vault

echo "🔐 Loading credentials from enterprise vault..."

# Run Python credential injector
python3 "/Users/nguythe/AiCan_2.0/platform/core/credential_injector.py" --inject-only

# Verify key credentials are loaded
if [ -n "$NOTION_API_KEY" ]; then
    echo "   ✅ Notion credentials loaded"
else
    echo "   ⚠️  Notion credentials missing"
fi

if [ -n "$OPENAI_API_KEY" ]; then
    echo "   ✅ OpenAI credentials loaded"
else
    echo "   ⚠️  OpenAI credentials missing"
fi

if [ -n "$GITHUB_TOKEN" ]; then
    echo "   ✅ GitHub credentials loaded"
else
    echo "   ⚠️  GitHub credentials missing"
fi

echo "🎯 Credential loading complete!"
