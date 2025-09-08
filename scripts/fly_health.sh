#!/usr/bin/env bash
set -euo pipefail

# Health check script for both local and deployed instances
# Intelligently checks cloud deployment first, falls back to local

APP_DIR="${APP_DIR:-apps/aican-fly}"
TIMEOUT="${HEALTH_TIMEOUT:-10}"

echo "🏥 FlyOps Health Check"
echo "⏱️  Timeout: ${TIMEOUT}s"

# Check if we have a deployment URL
DEPLOY_URL=""
if [ -f "$APP_DIR/.last_deploy_url.txt" ]; then
  DEPLOY_URL=$(cat "$APP_DIR/.last_deploy_url.txt" 2>/dev/null || true)
fi

# Function to test a health endpoint
test_endpoint() {
  local url="$1"
  local label="$2"

  echo "🔍 Testing $label: $url"

  if timeout "$TIMEOUT" curl -sf "$url" >/dev/null 2>&1; then
    echo "✅ $label is healthy"

    # Get detailed response
    local response
    response=$(timeout "$TIMEOUT" curl -s "$url" | jq . 2>/dev/null || curl -s "$url" 2>/dev/null || echo "{\"error\":\"no response\"}")
    echo "📊 Response: $response"
    return 0
  else
    echo "❌ $label is unhealthy or unreachable"
    return 1
  fi
}

# Test cloud deployment first
CLOUD_HEALTHY=false
if [ -n "$DEPLOY_URL" ]; then
  if test_endpoint "${DEPLOY_URL}/api/health" "Cloud deployment"; then
    CLOUD_HEALTHY=true
  fi
else
  echo "ℹ️  No cloud deployment URL found"
fi

# Test local instance
LOCAL_HEALTHY=false
LOCAL_PORT="${FLY_PORT:-3006}"
if test_endpoint "http://localhost:${LOCAL_PORT}/api/health" "Local server (port $LOCAL_PORT)"; then
  LOCAL_HEALTHY=true
fi

# Additional checks
echo ""
echo "📡 Additional checks:"

# Check if local server process is running
if lsof -i :$LOCAL_PORT >/dev/null 2>&1; then
  echo "✅ Port $LOCAL_PORT is in use (server likely running)"
else
  echo "❌ Port $LOCAL_PORT is not in use (server not running)"
fi

# Check PM2 processes
if command -v pm2 >/dev/null 2>&1; then
  AGENT_COUNT=$(pm2 list | grep -c "s2\|flyops\|collab" 2>/dev/null || echo "0")
  echo "📊 PM2 agents running: $AGENT_COUNT"
else
  echo "⚠️  PM2 not available"
fi

# Overall status
echo ""
echo "🎯 Overall Status:"
if $CLOUD_HEALTHY || $LOCAL_HEALTHY; then
  echo "✅ System is operational"

  if $CLOUD_HEALTHY && $LOCAL_HEALTHY; then
    echo "💪 Both cloud and local instances are healthy"
  elif $CLOUD_HEALTHY; then
    echo "☁️  Cloud deployment is healthy (local may be offline)"
  else
    echo "🏠 Local instance is healthy (cloud may need deployment)"
  fi

  exit 0
else
  echo "❌ System is not operational"
  echo "💡 Try: flyops grind start && flyops grind enqueue smoke"
  exit 1
fi
