#!/bin/bash

# Monitor Fly.io Routing Gateway
echo "🔍 Monitoring Fly.io Routing Gateway..."

# Check if gateway is running
if pgrep -f "fly-routing-gateway.js" > /dev/null; then
    echo "✅ Gateway is running"
else
    echo "❌ Gateway is not running"
    exit 1
fi

# Check if compromise detection is running
if pgrep -f "compromise-detection.js" > /dev/null; then
    echo "✅ Compromise detection is running"
else
    echo "❌ Compromise detection is not running"
    exit 1
fi

# Check health
HEALTH=$(curl -s http://localhost:3000/health | jq -r '.status' 2>/dev/null)
if [ "$HEALTH" = "healthy" ]; then
    echo "✅ System is healthy"
else
    echo "❌ System is not healthy"
    exit 1
fi

# Check compromise status
COMPROMISE=$(curl -s http://localhost:3000/compromise-status | jq -r '.compromised' 2>/dev/null)
if [ "$COMPROMISE" = "false" ]; then
    echo "✅ No compromise detected"
else
    echo "⚠️  Compromise detected - using local fallback"
fi

echo "🎯 Monitoring complete"
