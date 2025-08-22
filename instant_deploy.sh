#!/bin/bash
# INSTANT DEPLOYMENT SCRIPT
set -e
echo "🚀 Starting instant deployment..."

# Start Redis if not running
if ! pgrep redis-server > /dev/null; then
    redis-server --daemonize yes
    echo "✅ Redis started"
fi

# Deploy with PM2
pm2 start ecosystem.config.json
echo "✅ PM2 ecosystem started"

# Verify deployment
pm2 status
echo "✅ Deployment verification complete"
