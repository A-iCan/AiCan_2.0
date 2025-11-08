#!/bin/bash
# Tu Agent Integration Setup Script
# Generated: 2025-08-02T13:58:19.388181

echo "🤖 Setting up Tu Agent Integration for Vietnamese Karaoke"

# Configure Tu Agent endpoint
export TU_AGENT_ENDPOINT="${TU_AGENT_ENDPOINT:-http://localhost:8080}"
export KARAOKE_SERVICE_ID="vietnamese-karaoke-processor"

# Register service with Tu Agent
echo "Registering karaoke service with Tu Agent..."
curl -X POST $TU_AGENT_ENDPOINT/register \
    -H "Content-Type: application/json" \
    -d @tu_workflow_config.json

# Configure API gateway
echo "Configuring API gateway..."
curl -X POST $TU_AGENT_ENDPOINT/configure/gateway \
    -H "Content-Type: application/json" \
    -d @api_gateway_config.json

# Enable monitoring
echo "Enabling Tu Agent monitoring..."
curl -X POST $TU_AGENT_ENDPOINT/monitoring/enable \
    -H "Content-Type: application/json" \
    -d '{"service_id": "'$KARAOKE_SERVICE_ID'", "dashboard": "monitoring_dashboard.md"}'

echo "✅ Tu Agent integration complete!"
echo "📊 View dashboard at: $TU_AGENT_ENDPOINT/dashboard/$KARAOKE_SERVICE_ID"
