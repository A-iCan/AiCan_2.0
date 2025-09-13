#!/bin/bash
echo "🔄 Restarting AiCan Relay service..."
pkill -f "relay.py" 2>/dev/null || true
sleep 2
cd ~/.aican/relay 2>/dev/null || cd .
python3 relay.py &
echo "✅ Relay restart attempted"
