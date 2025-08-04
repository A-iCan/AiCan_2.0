#!/bin/bash

# Railway Deployment Script for n8n
set -e

echo "🚂 Deploying n8n on Railway with Student Credits..."

# Check if Railway CLI is installed
if ! command -v railway &> /dev/null; then
    echo "📦 Installing Railway CLI..."
    
    # Detect OS and install accordingly
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        brew install railway
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Linux
        curl -fsSL https://railway.app/install.sh | sh
    else
        echo "❌ Unsupported OS. Please install Railway CLI manually:"
        echo "   https://docs.railway.app/develop/cli"
        exit 1
    fi
fi

# Login to Railway
echo "🔐 Logging into Railway..."
railway login

# Create new project
echo "📋 Creating new Railway project..."
railway new n8n-aican

# Initialize with n8n template
echo "🎨 Setting up n8n template..."
cat > railway.json << 'EOF'
{
  "$schema": "https://railway.app/railway.schema.json",
  "build": {
    "builder": "NIXPACKS"
  },
  "deploy": {
    "numReplicas": 1,
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10
  }
}
EOF

# Create Dockerfile for n8n with custom settings
cat > Dockerfile << 'EOF'
FROM n8nio/n8n:latest

# Install additional dependencies for custom nodes
USER root
RUN apk add --no-cache python3 py3-pip git

# Switch back to node user
USER node

# Set environment variables
ENV N8N_BASIC_AUTH_ACTIVE=true
ENV N8N_METRICS=true
ENV EXECUTIONS_DATA_SAVE_ON_ERROR=all
ENV EXECUTIONS_DATA_SAVE_ON_SUCCESS=all
ENV EXECUTIONS_DATA_SAVE_ON_PROGRESS=true
ENV NODE_ENV=production

# Expose port
EXPOSE 5678

# Copy custom nodes if they exist
COPY --chown=node:node ./custom-nodes /home/node/.n8n/custom

# Copy workflows to import
COPY --chown=node:node ./workflows /home/node/workflows
EOF

# Create environment variables file
cat > .env.railway << 'EOF'
# n8n Configuration
N8N_HOST=n8n-aican.up.railway.app
N8N_PORT=5678
N8N_PROTOCOL=https
WEBHOOK_URL=https://n8n-aican.up.railway.app

# Authentication
N8N_BASIC_AUTH_USER=admin
N8N_BASIC_AUTH_PASSWORD=aican-railway-2024!

# Database (Railway PostgreSQL)
DB_TYPE=postgresdb
DB_POSTGRESDB_DATABASE=${{PGDATABASE}}
DB_POSTGRESDB_HOST=${{PGHOST}}
DB_POSTGRESDB_PORT=${{PGPORT}}
DB_POSTGRESDB_USER=${{PGUSER}}
DB_POSTGRESDB_PASSWORD=${{PGPASSWORD}}

# Encryption
N8N_ENCRYPTION_KEY=${{N8N_ENCRYPTION_KEY}}

# Integrations
CLAUDE_API_KEY=${{CLAUDE_API_KEY}}
NOTION_API_KEY=${{NOTION_API_KEY}}
GITHUB_TOKEN=${{GITHUB_TOKEN}}
AICAN_API_URL=${{AICAN_API_URL}}
TU_AGENT_URL=${{TU_AGENT_URL}}
EOF

# Generate encryption key
ENCRYPTION_KEY=$(openssl rand -hex 32)

# Set Railway environment variables
echo "🔧 Configuring Railway environment..."
railway variables set N8N_ENCRYPTION_KEY="$ENCRYPTION_KEY"
railway variables set N8N_BASIC_AUTH_USER="admin"
railway variables set N8N_BASIC_AUTH_PASSWORD="aican-railway-2024!"

# Add PostgreSQL plugin
echo "🗄️ Adding PostgreSQL database..."
railway add postgresql

# Deploy
echo "🚀 Deploying to Railway..."
railway up

# Wait for deployment
echo "⏳ Waiting for deployment to complete..."
sleep 30

# Get deployment URL
echo "🌐 Getting deployment URL..."
DEPLOY_URL=$(railway status --json | jq -r '.url')

# Display success message
echo ""
echo "✅ n8n successfully deployed on Railway!"
echo ""
echo "🌐 Access URL: https://$DEPLOY_URL"
echo "👤 Username: admin"
echo "🔑 Password: aican-railway-2024!"
echo ""
echo "📊 Railway Dashboard: https://railway.app/project/$(railway status --json | jq -r '.projectId')"
echo ""
echo "💡 Next Steps:"
echo "1. Visit the n8n URL and login"
echo "2. Import workflows from n8n-deployment/workflows/"
echo "3. Configure API credentials in n8n UI"
echo "4. Test webhook endpoints"
echo ""
echo "📝 Useful Commands:"
echo "- View logs: railway logs"
echo "- Open in browser: railway open"
echo "- Restart: railway restart"
echo "- Add environment variable: railway variables set KEY=value"
echo ""