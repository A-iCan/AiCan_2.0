#!/bin/bash

echo "🚀 AiCan Fly - Quick Development Startup"
echo "========================================"

# Check if tmuxinator is available
if command -v tmuxinator &> /dev/null; then
    echo "📱 Starting with tmuxinator profile..."
    tmuxinator start aican-fly
else
    echo "📦 tmuxinator not found, starting services manually..."

    # Start PM2 services if not running
    echo "🔄 Checking PM2 services..."
    pm2 status | grep -q "online" || pm2 restart all

    # Quick health check
    echo "🏥 Quick health check..."
    for port in 3005 3007 8081 8083; do
        echo -n "  Port $port: "
        curl -s --max-time 2 "http://localhost:$port/health" > /dev/null && echo "✅" || echo "❌"
    done

    echo ""
    echo "✅ Basic services checked!"
    echo "🛫 To start Fly dev server: cd apps/aican-fly && npm run dev"
    echo "📊 Monitor services: pm2 monit"
    echo "🧪 Test APIs: ./scripts/fly-promote.sh"
    echo ""
    echo "💡 Install tmuxinator for full automated environment:"
    echo "   gem install tmuxinator"
fi
