#!/bin/bash
# n8n Workflow Import Script
# Authority: Standard Operating Procedure v24.1
# Purpose: Automate n8n workflow import via API

set -e

echo "════════════════════════════════════════════════════════════"
echo "📦 n8n Workflow Import Script"
echo "════════════════════════════════════════════════════════════"
echo ""

# Configuration
N8N_URL="${N8N_URL:-http://localhost:5678}"
N8N_API_KEY="${N8N_API_KEY}"
WORKFLOW_FILE="${1:-orchestrator/bridges/n8n_workflow_github_autonomy.json}"

# Validate inputs
if [ -z "$N8N_API_KEY" ]; then
    echo "❌ ERROR: N8N_API_KEY environment variable not set"
    echo ""
    echo "Set it with:"
    echo "  export N8N_API_KEY='your-n8n-api-key'"
    echo ""
    echo "Get API key from n8n:"
    echo "  Settings → API → Create API Key"
    exit 1
fi

if [ ! -f "$WORKFLOW_FILE" ]; then
    echo "❌ ERROR: Workflow file not found: $WORKFLOW_FILE"
    exit 1
fi

echo "Configuration:"
echo "  n8n URL: $N8N_URL"
echo "  Workflow file: $WORKFLOW_FILE"
echo "  API key: ${N8N_API_KEY:0:10}... (${#N8N_API_KEY} chars)"
echo ""

# Import workflow via n8n API
echo "Importing workflow..."

RESPONSE=$(curl -s -w "\n%{http_code}" -X POST \
  "${N8N_URL}/api/v1/workflows" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -H "X-N8N-API-KEY: ${N8N_API_KEY}" \
  --data @"${WORKFLOW_FILE}")

HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | sed '$d')

if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "201" ]; then
    echo "✅ Workflow imported successfully!"
    echo ""
    WORKFLOW_ID=$(echo "$BODY" | jq -r '.id // .data.id // "unknown"')
    WORKFLOW_NAME=$(echo "$BODY" | jq -r '.name // .data.name // "unknown"')
    echo "Workflow ID: $WORKFLOW_ID"
    echo "Workflow name: $WORKFLOW_NAME"
    echo ""
    echo "Next steps:"
    echo "  1. Set environment variable GH_PAT in n8n"
    echo "  2. Activate workflow in n8n UI"
    echo "  3. Test with: gh issue create --label auto:run"
else
    echo "❌ Import failed (HTTP $HTTP_CODE)"
    echo ""
    echo "Response:"
    echo "$BODY" | jq . 2>/dev/null || echo "$BODY"
    echo ""
    echo "Common issues:"
    echo "  - Invalid API key"
    echo "  - n8n URL incorrect (try: http://localhost:5678)"
    echo "  - Workflow already exists (delete old version first)"
    exit 1
fi

