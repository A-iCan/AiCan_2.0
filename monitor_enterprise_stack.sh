#!/usr/bin/env bash
# Enterprise Stack Monitoring Dashboard
echo "🚀 AiCan Enterprise Stack Status Dashboard"
echo "========================================"
echo "📊 PM2 Processes:"
pm2 list
echo ""
echo "📺 tmux Sessions:"
tmux list-sessions 2>/dev/null | grep "claude-agent" || echo "No Claude agent sessions found"
echo ""
echo "🔍 System Resources:"
echo "Memory Usage: $(ps -eo pid,ppid,cmd,%mem,%cpu --sort=-%mem | head -10)"
echo ""
echo "📈 Recent Logs (last 5 lines each):"
echo "PM2 Logs:"
pm2 logs --lines 5
