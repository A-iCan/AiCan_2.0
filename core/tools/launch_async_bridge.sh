#!/bin/bash
# Claude Async Bridge Launcher
# Run this in Terminal.app to start autonomous CC coordination

cd ~/DevAge

echo '🚀 Launching Claude Async Bridge...'
echo ''

# Check if already running
if pgrep -f 'claude_async_bridge.py' > /dev/null; then
    echo '⚠️  Bridge already running:'
    ps aux | grep claude_async_bridge.py | grep -v grep
    exit 1
fi

# Launch daemon
nohup python3 s23g/tools/claude_async_bridge.py > s23g/logs/claude_async_bridge.log 2>&1 &
BRIDGE_PID=\$!

sleep 2

# Verify running
if ps -p \$BRIDGE_PID > /dev/null; then
    echo \$BRIDGE_PID > s23g/monitoring/async_bridge.pid
    echo '✅ Bridge deployed successfully'
    echo '   PID: '\$BRIDGE_PID
    echo '   Log: ~/DevAge/s23g/logs/claude_async_bridge.log'
    echo '   Monitoring: ~/DevAge/s23g/coordination/'
    echo ''
    echo '📡 Bridge will process CD messages every 5 seconds'
    echo '   Watch responses: ls -lt ~/DevAge/s23g/coordination/CC_TO_CD*'
else
    echo '❌ Bridge failed to start'
    exit 1
fi
