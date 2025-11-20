#!/bin/bash
# Install autonomous agents as macOS LaunchAgent service
# Authority: SOP v25.2 + Adversarial Analysis 2025-11-19

set -e

echo "🚀 Installing AiCan Autonomous Agents Service"
echo "=" * 70

# Check if Redis is running
if ! pgrep -q redis; then
    echo "⚠️ Redis is not running. Installing..."
    if command -v brew &> /dev/null; then
        brew install redis
        brew services start redis
        echo "✅ Redis installed and started"
    else
        echo "❌ Homebrew not found. Please install Redis manually:"
        echo "   brew install redis"
        echo "   brew services start redis"
        exit 1
    fi
else
    echo "✅ Redis is running"
fi

# Copy launchd plist
PLIST_SOURCE="/Users/nguythe/AiCan_2.0/config/com.aican.autonomous-agents.plist"
PLIST_DEST="$HOME/Library/LaunchAgents/com.aican.autonomous-agents.plist"

echo "📝 Installing LaunchAgent..."
cp "$PLIST_SOURCE" "$PLIST_DEST"
echo "✅ Copied plist to $PLIST_DEST"

# Load the service
echo "🔄 Loading service..."
launchctl unload "$PLIST_DEST" 2>/dev/null || true
launchctl load "$PLIST_DEST"
echo "✅ Service loaded"

# Start the service
echo "▶️ Starting service..."
launchctl start com.aican.autonomous-agents
echo "✅ Service started"

# Wait a moment for startup
sleep 3

# Verify
echo ""
echo "🔍 Verifying installation..."
if pgrep -f "deploy_autonomous_agents_production.py" > /dev/null; then
    echo "✅ Service is running!"
    echo ""
    echo "📊 Service Status:"
    launchctl list | grep com.aican.autonomous-agents || true
    echo ""
    echo "📝 Logs:"
    echo "   tail -f ~/AiCan_2.0/logs/autonomous-agents-production.log"
    echo "   tail -f ~/AiCan_2.0/logs/autonomous-agents-stdout.log"
    echo "   tail -f ~/AiCan_2.0/logs/autonomous-agents-stderr.log"
    echo ""
    echo "📊 Metrics:"
    echo "   cat ~/AiCan_2.0/logs/agent_metrics.prom"
    echo ""
    echo "🛑 Stop service:"
    echo "   launchctl stop com.aican.autonomous-agents"
    echo "   launchctl unload ~/Library/LaunchAgents/com.aican.autonomous-agents.plist"
else
    echo "⚠️ Service may not be running. Check logs:"
    echo "   tail -20 ~/AiCan_2.0/logs/autonomous-agents-stderr.log"
    exit 1
fi

echo ""
echo "🎉 Installation complete!"
