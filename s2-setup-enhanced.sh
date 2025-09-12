#!/usr/bin/env bash
# s2-setup-enhanced.sh - Deploy Enhanced S² Services
# Following Google SRE, AWS, Microsoft, Salesforce DevOps patterns
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_DIR="$ROOT/services"

echo "🚀 S² Enhanced Services Deployment"
echo "=================================="

# Check prerequisites
if ! command -v node >/dev/null 2>&1; then
  echo "❌ Node.js is required but not installed"
  exit 1
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "❌ npm is required but not installed" 
  exit 1
fi

# Install PM2 globally if not present
if ! command -v pm2 >/dev/null 2>&1; then
  echo "📦 Installing PM2 globally via npm..."
  npm install -g pm2
fi

# Make services executable
chmod +x "$SERVICE_DIR/s2-dashboard-enhanced.js"
chmod +x "$SERVICE_DIR/s2-research-hub.js"

# Stop existing services
echo "🔄 Stopping existing S² services..."
pm2 delete s2-dashboard-enhanced >/dev/null 2>&1 || true
pm2 delete s2-research-hub >/dev/null 2>&1 || true
pm2 delete s2-dashboard >/dev/null 2>&1 || true
pm2 delete s2-research >/dev/null 2>&1 || true

# Kill any processes using the ports
lsof -ti :9004 | xargs kill -9 >/dev/null 2>&1 || true
lsof -ti :9014 | xargs kill -9 >/dev/null 2>&1 || true
lsof -ti :9044 | xargs kill -9 >/dev/null 2>&1 || true

echo "🔄 Starting enhanced S² services..."

# Start enhanced dashboard on port 9004
pm2 start "$SERVICE_DIR/s2-dashboard-enhanced.js" \
  --name "s2-dashboard-enhanced" \
  --env NODE_ENV=production \
  --env S2_PORT=9004 \
  --max-memory-restart 200M \
  --restart-delay 5000

# Start research hub on port 9014  
pm2 start "$SERVICE_DIR/s2-research-hub.js" \
  --name "s2-research-hub" \
  --env NODE_ENV=production \
  --env S2_RESEARCH_PORT=9014 \
  --max-memory-restart 150M \
  --restart-delay 3000

# Save PM2 configuration
pm2 save

echo ""
echo "✅ S² Enhanced Services Deployed Successfully!"
echo "=============================================="
echo ""
echo "🎯 S² Dashboard Enhanced (Port 9004):"
echo "  📊 Health:     http://localhost:9004/health"
echo "  🟢 Ready:      http://localhost:9004/ready" 
echo "  💚 Live:       http://localhost:9004/live"
echo "  📈 Metrics:    http://localhost:9004/metrics"
echo "  📋 Dashboard:  http://localhost:9004/api/dashboard"
echo "  🔍 Status:     http://localhost:9004/s2/status"
echo ""
echo "🧪 S² Research Hub (Port 9014):"
echo "  📊 Health:     http://localhost:9014/health"
echo "  📈 Metrics:    http://localhost:9014/metrics"
echo "  🔍 Info:       http://localhost:9014/info"
echo "  📝 Research:   POST http://localhost:9014/research"
echo "  ⚡ Benchmark: POST http://localhost:9014/benchmark"
echo ""
echo "🛠️  Management Commands:"
echo "  pm2 status                 # Check service status"
echo "  pm2 logs s2-dashboard-enhanced  # View dashboard logs"
echo "  pm2 logs s2-research-hub        # View research hub logs"
echo "  pm2 restart all                 # Restart all services"
echo "  pm2 stop all                    # Stop all services"
echo ""

# Health check verification
echo "🔍 Running initial health checks..."
sleep 3

# Test dashboard health
if curl -s --max-time 5 http://localhost:9004/health >/dev/null; then
  echo "✅ Dashboard health check: PASSED"
else
  echo "❌ Dashboard health check: FAILED"
fi

# Test research hub health  
if curl -s --max-time 5 http://localhost:9014/health >/dev/null; then
  echo "✅ Research Hub health check: PASSED"
else
  echo "❌ Research Hub health check: FAILED"
fi

echo ""
echo "🎯 Quick Test Commands:"
echo "  # Test dashboard health with golden signals"
echo "  curl -s http://localhost:9004/health | jq '.golden_signals'"
echo ""
echo "  # Create test session" 
echo "  curl -X POST http://localhost:9004/test/session | jq"
echo ""
echo "  # Run benchmark"
echo "  curl -X POST http://localhost:9014/benchmark -H 'Content-Type: application/json' -d '{\"type\":\"api-latency\"}' | jq"
echo ""
echo "  # Get research hub metrics"
echo "  curl -s http://localhost:9014/metrics | jq"
echo ""

pm2 status