#!/bin/bash

# n8n Deployment Script for AiCan
set -e

echo "🚀 Deploying n8n for AiCan Workflow Automation..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if docker-compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-compose is not installed. Please install docker-compose first."
    exit 1
fi

# Navigate to deployment directory
cd "$(dirname "$0")"

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p custom-nodes workflows backup config/ssl monitoring

# Generate encryption key if not exists
if [ ! -f .encryption_key ]; then
    echo "🔐 Generating encryption key..."
    openssl rand -hex 32 > .encryption_key
    # Update .env with the key
    sed -i.bak "s/N8N_ENCRYPTION_KEY=.*/N8N_ENCRYPTION_KEY=$(cat .encryption_key)/" .env
fi

# Start services
echo "🐳 Starting Docker containers..."
docker-compose up -d

# Wait for services to be healthy
echo "⏳ Waiting for services to be ready..."
sleep 10

# Check service health
echo "🏥 Checking service health..."
docker-compose ps

# Display access information
echo ""
echo "✅ n8n deployment complete!"
echo ""
echo "🌐 Access n8n at: http://localhost:5678"
echo "👤 Username: admin"
echo "🔑 Password: aican-n8n-2024!"
echo ""
echo "📊 Service Status:"
docker-compose ps
echo ""
echo "📝 Logs: docker-compose logs -f"
echo "🛑 Stop: docker-compose down"
echo "🔄 Restart: docker-compose restart"
echo ""
