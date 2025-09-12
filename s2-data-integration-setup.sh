#!/usr/bin/env bash
# s2-data-integration-setup.sh - Deploy S² Data Integration Service
# Redis/Notion integration with data integrity validation
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_DIR="$ROOT/services"

echo "🗄️  S² Data Integration Service Deployment"
echo "========================================="

# Check prerequisites
if ! command -v node >/dev/null 2>&1; then
  echo "❌ Node.js is required but not installed"
  exit 1
fi

# Install PM2 if not present
if ! command -v pm2 >/dev/null 2>&1; then
  echo "📦 Installing PM2 globally..."
  npm install -g pm2
fi

# Make service executable
chmod +x "$SERVICE_DIR/s2-data-integration.js"

# Stop existing service
echo "🔄 Stopping existing data integration service..."
pm2 delete s2-data-integration >/dev/null 2>&1 || true

# Kill any processes using the port
lsof -ti :9024 | xargs kill -9 >/dev/null 2>&1 || true

echo "🚀 Starting S² Data Integration Service..."

# Start data integration service on port 9024
pm2 start "$SERVICE_DIR/s2-data-integration.js" \
  --name "s2-data-integration" \
  --env NODE_ENV=production \
  --env S2_DATA_PORT=9024 \
  --env REDIS_HOST=localhost \
  --env REDIS_PORT=6379 \
  --max-memory-restart 100M \
  --restart-delay 2000

# Save PM2 configuration
pm2 save

echo ""
echo "✅ S² Data Integration Service Deployed Successfully!"
echo "===================================================="
echo ""
echo "🗄️  S² Data Integration (Port 9024):"
echo "  📊 Health:     http://localhost:9024/health"
echo "  📈 Metrics:    http://localhost:9024/metrics"
echo "  🔍 Info:       http://localhost:9024/info"
echo "  ✅ Integrity:  http://localhost:9024/integrity"
echo "  💾 Store:      POST http://localhost:9024/session"
echo "  📝 Retrieve:   GET http://localhost:9024/session/{id}"
echo ""
echo "🛠️  Management Commands:"
echo "  pm2 logs s2-data-integration    # View service logs"
echo "  pm2 restart s2-data-integration # Restart service"
echo "  pm2 stop s2-data-integration    # Stop service"
echo ""

# Health check verification
echo "🔍 Running initial health check..."
sleep 3

if curl -s --max-time 5 http://localhost:9024/health >/dev/null; then
  echo "✅ Data Integration health check: PASSED"
else
  echo "❌ Data Integration health check: FAILED"
fi

echo ""
echo "🎯 Quick Test Commands:"
echo ""
echo "  # Check service health and data integrity"
echo "  curl -s http://localhost:9024/health | jq '.data_integrity'"
echo ""
echo "  # Store session data"
echo "  curl -X POST http://localhost:9024/session \\"
echo "    -H 'Content-Type: application/json' \\"
echo "    -d '{\"sessionId\":\"test-123\",\"data\":{\"task\":\"sample\",\"status\":\"active\"}}' | jq"
echo ""
echo "  # Retrieve session data"
echo "  curl -s http://localhost:9024/session/test-123 | jq"
echo ""
echo "  # Check data integrity"
echo "  curl -s http://localhost:9024/integrity | jq"
echo ""

pm2 status