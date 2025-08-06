#!/bin/bash

# Docker and n8n Setup Script for AiCan 2.0
set -e

echo "🐳 Docker and n8n Setup for AiCan 2.0"
echo "====================================="

# Check if Docker is already installed
if command -v docker &> /dev/null; then
    echo "✅ Docker is already installed"
    docker --version
else
    echo "❌ Docker not found. Installation options:"
    echo ""
    echo "Option 1: Download Docker Desktop manually"
    echo "  1. Visit: https://www.docker.com/products/docker-desktop"
    echo "  2. Download Docker Desktop for Mac"
    echo "  3. Install the .dmg file"
    echo "  4. Start Docker Desktop application"
    echo ""
    echo "Option 2: Fix Homebrew permissions and install"
    echo "  sudo chown -R \$(whoami) /opt/homebrew"
    echo "  brew install --cask docker"
    echo ""
    echo "⚠️  Please install Docker and run this script again."
    exit 1
fi

# Check if Docker daemon is running
if ! docker info &> /dev/null; then
    echo "❌ Docker daemon is not running"
    echo "Please start Docker Desktop application and try again"
    exit 1
fi

echo "✅ Docker daemon is running"

# Navigate to n8n deployment directory
cd n8n-deployment

# Check if .env file exists
if [ ! -f .env ]; then
    echo "🔧 Creating environment configuration..."
    cat > .env << EOF
# n8n Configuration
N8N_HOST=localhost
N8N_PORT=5678
WEBHOOK_URL=http://localhost:5678
N8N_ENCRYPTION_KEY=$(openssl rand -hex 32)

# Database Configuration  
POSTGRES_USER=n8n
POSTGRES_PASSWORD=$(openssl rand -base64 32)

# Authentication
N8N_USER=admin
N8N_PASSWORD=$(openssl rand -base64 16)

# Environment
NODE_ENV=production
EOF
    echo "✅ Environment file created"
fi

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p backup
mkdir -p config/ssl
mkdir -p custom-nodes

# Pull Docker images
echo "📦 Pulling Docker images..."
docker pull n8nio/n8n:latest
docker pull postgres:14-alpine
docker pull redis:7-alpine
docker pull nginx:alpine

# Start services
echo "🚀 Starting n8n services..."
docker-compose up -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 30

# Check service status
echo "📊 Service Status:"
docker-compose ps

# Get service information
echo ""
echo "🎉 n8n is now running!"
echo "================================"
echo "n8n Interface: http://localhost:5678"
echo "Username: admin"
echo "Password: $(grep N8N_PASSWORD .env | cut -d'=' -f2)"
echo ""
echo "Database: PostgreSQL on port 5432"
echo "Cache: Redis on port 6379"
echo ""
echo "📋 Next Steps:"
echo "1. Open http://localhost:5678 in your browser"
echo "2. Login with the credentials above"
echo "3. Import workflows from the workflows/ directory"
echo "4. Run integration tests: python3 test_n8n_integration.py"
echo ""
echo "🛑 To stop services: docker-compose down"
echo "📊 To view logs: docker-compose logs -f"