#!/bin/bash
# Vietnamese Karaoke Deployment Script

set -e

echo "🎵 Deploying Vietnamese Karaoke System"
echo "Time: $(date)"

# Build and start services
echo "Building services..."
docker-compose -f docker-compose.yml build

echo "Starting services..."
docker-compose -f docker-compose.yml up -d

# Wait for health checks
echo "Waiting for services to be healthy..."
sleep 20

# Verify deployment
if curl -f http://localhost/health; then
    echo "✅ Deployment successful!"
    echo "🌐 Access at: http://localhost"
else
    echo "❌ Deployment failed - health check failed"
    exit 1
fi

echo "📊 View logs: docker-compose logs -f"
