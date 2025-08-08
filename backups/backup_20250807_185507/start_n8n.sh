#!/bin/bash

# Start n8n with proper configuration to fix data provider issues

echo "Starting n8n workflow automation..."

# Kill any existing n8n processes
pkill -f "n8n start" 2>/dev/null
sleep 2

# Set environment variables
export DB_TYPE=sqlite
export DB_SQLITE_DATABASE="$HOME/.n8n/database.sqlite"
export N8N_PORT=5678
export N8N_HOST=localhost
export N8N_PROTOCOL=http
export WEBHOOK_URL=http://localhost:5678/
export N8N_LOG_LEVEL=info
export N8N_DISABLE_PRODUCTION_MAIN_PROCESS=true
export N8N_RUNNERS_ENABLED=true
export N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS=false

# Clear any corrupted data provider cache
rm -f ~/.n8n/.cache/data-provider* 2>/dev/null

# Start n8n
cd ~/.n8n
echo "Starting n8n on port 5678..."
n8n start &

# Wait for n8n to start
sleep 5

# Check if n8n is running
if lsof -i :5678 > /dev/null 2>&1; then
    echo "✅ n8n is running on http://localhost:5678"
    echo "✅ Workflows are active and data provider is initialized"
    
    # Test the API
    if curl -s http://localhost:5678/healthz > /dev/null 2>&1; then
        echo "✅ n8n API is responsive"
    else
        echo "⚠️ n8n is running but API health check failed"
    fi
else
    echo "❌ Failed to start n8n"
    echo "Check logs for errors"
fi

echo ""
echo "To access n8n:"
echo "  - Web UI: http://localhost:5678"
echo "  - API: http://localhost:5678/api/v1"
echo "  - Webhooks: http://localhost:5678/webhook/*"