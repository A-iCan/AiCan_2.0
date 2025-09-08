#!/usr/bin/env bash
set -euo pipefail

echo "🔧 AiCan Fly - Complete Integration Setup"
echo "=========================================="

# Repository Info
REPO_URL="https://github.com/teano-uTTu-9788/AiCan_2.0.git"
VAULT_PATH="/Users/nguythe/.enterprise_vault"

# Load from .env.local
if [ -f ".env.local" ]; then
    export $(grep -v '^#' .env.local | xargs)
    echo "✅ Loaded environment from .env.local"
fi

# Set integration variables
export PROJECT_NAME="${PROJECT_NAME:-AiCan_Fly}"
export NOTION_API_KEY="${NOTION_TOKEN:-ntn_H94992156032MA96HoEpoXWyePuL4jFQMREI0hrl3Lhg5D}"
export NOTION_DATABASE_ID="${NOTION_DB_ID:-2332363286f380a2a38be99d392490d1}"

echo ""
echo "📊 Configuration:"
echo "  Project: ${PROJECT_NAME}"
echo "  Repository: ${REPO_URL}"
echo "  Notion DB: ${NOTION_DATABASE_ID}"
echo "  Vault: ${VAULT_PATH}"
echo ""

# Test Notion API connection
echo "🔄 Testing Notion API..."
NOTION_TEST=$(curl -s -X GET "https://api.notion.com/v1/databases/${NOTION_DATABASE_ID}" \
    -H "Authorization: Bearer ${NOTION_API_KEY}" \
    -H "Notion-Version: 2022-06-28" \
    --max-time 5 2>/dev/null)

if echo "$NOTION_TEST" | grep -q '"object":"database"'; then
    echo "✅ Notion API connected successfully"
else
    echo "⚠️  Notion API connection failed (check credentials)"
fi

# Check GitHub repository
echo ""
echo "🔄 Checking GitHub repository..."
if git remote get-url origin 2>/dev/null | grep -q "AiCan_2.0"; then
    echo "✅ Repository connected: $(git remote get-url origin)"
    CURRENT_BRANCH=$(git branch --show-current)
    echo "   Current branch: ${CURRENT_BRANCH}"
else
    echo "⚠️  No git remote configured"
fi

# Check vault access
echo ""
echo "🔐 Checking vault..."
if [ -f "${VAULT_PATH}/metadata.json" ]; then
    echo "✅ Vault accessible"
    VAULT_SECRETS=$(jq -r 'keys | length' "${VAULT_PATH}/metadata.json")
    echo "   ${VAULT_SECRETS} secrets stored"
else
    echo "⚠️  Vault not accessible"
fi

# Create webhook integration config
echo ""
echo "📡 Creating webhook configuration..."
cat > webhook_config.json <<EOF
{
  "project": "${PROJECT_NAME}",
  "repository": "${REPO_URL}",
  "notion": {
    "api_key": "${NOTION_API_KEY}",
    "database_id": "${NOTION_DATABASE_ID}"
  },
  "phases": [
    "capture",
    "enrich",
    "research",
    "build",
    "deploy"
  ],
  "webhooks": {
    "n8n_base_url": "${N8N_URL:-http://localhost:5678}",
    "endpoints": {
      "capture": "/webhook/aican-capture",
      "enrich": "/webhook/aican-enrich",
      "research": "/webhook/aican-research",
      "build": "/webhook/aican-build",
      "deploy": "/webhook/aican-deploy"
    }
  }
}
EOF
echo "✅ Webhook config created: webhook_config.json"

# Create GitHub Actions workflow
echo ""
echo "🔄 Creating GitHub Actions workflow..."
mkdir -p .github/workflows
cat > .github/workflows/aican-pipeline.yml <<'EOF'
name: AiCan Pipeline
on:
  repository_dispatch:
    types: [notion-update]
  workflow_dispatch:
  push:
    branches: [main, develop]

jobs:
  pipeline:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'
          cache: 'npm'
          cache-dependency-path: apps/aican-fly/package-lock.json

      - name: Install dependencies
        working-directory: apps/aican-fly
        run: npm ci

      - name: Run TypeScript check
        working-directory: apps/aican-fly
        run: npx tsc --noEmit --skipLibCheck

      - name: Run 88-test suite
        working-directory: apps/aican-fly
        run: python3 test_88_aican_fly.py

      - name: Build application
        working-directory: apps/aican-fly
        run: npm run build

      - name: Deploy to Vercel
        if: github.ref == 'refs/heads/main'
        env:
          VERCEL_TOKEN: ${{ secrets.VERCEL_TOKEN }}
        working-directory: apps/aican-fly
        run: |
          npx vercel --prod --yes --token=$VERCEL_TOKEN
EOF
echo "✅ GitHub Actions workflow created"

# Create n8n workflow template
echo ""
echo "📝 Creating n8n workflow template..."
cat > n8n_workflow.json <<'EOF'
{
  "name": "AiCan Pipeline Webhook",
  "nodes": [
    {
      "name": "Webhook",
      "type": "n8n-nodes-base.webhook",
      "position": [250, 300],
      "webhookId": "aican-{{phase}}",
      "parameters": {
        "path": "aican-{{phase}}",
        "responseMode": "onReceived",
        "responseData": "allEntries"
      }
    },
    {
      "name": "Update Notion",
      "type": "n8n-nodes-base.notion",
      "position": [450, 300],
      "parameters": {
        "operation": "update",
        "databaseId": "={{$json.database_id}}",
        "properties": {
          "Status": "={{$json.phase}}_complete",
          "Last Updated": "={{$now}}"
        }
      }
    },
    {
      "name": "Trigger GitHub",
      "type": "n8n-nodes-base.github",
      "position": [650, 300],
      "parameters": {
        "operation": "createDispatch",
        "owner": "teano-uTTu-9788",
        "repository": "AiCan_2.0",
        "eventType": "notion-update",
        "clientPayload": {
          "phase": "={{$json.phase}}",
          "project": "={{$json.project}}"
        }
      }
    }
  ],
  "connections": {
    "Webhook": {
      "main": [[{"node": "Update Notion", "type": "main", "index": 0}]]
    },
    "Update Notion": {
      "main": [[{"node": "Trigger GitHub", "type": "main", "index": 0}]]
    }
  }
}
EOF
echo "✅ n8n workflow template created"

echo ""
echo "✅ Integration setup complete!"
echo ""
echo "📋 Next Steps:"
echo "1. Import n8n_workflow.json into your n8n instance"
echo "2. Push the GitHub Actions workflow:"
echo "   git add .github/workflows/aican-pipeline.yml"
echo "   git commit -m 'Add AiCan pipeline workflow'"
echo "   git push origin $(git branch --show-current)"
echo "3. Set GitHub secrets:"
echo "   - VERCEL_TOKEN"
echo "   - NOTION_API_KEY"
echo "4. Configure webhook URLs in your environment"
echo ""
echo "🚀 Ready to run pipeline with:"
echo "   ./test_pipeline.sh"
echo "   ./test_webhook.sh"
