#!/usr/bin/env bash
# Monitor Cockpit: Alternative to tmux for PM2 + Synergy monitoring

echo "🚀 AiCan Fly Monitoring Cockpit (PM2 + Synergy)"
echo "================================================"

# Function to show current status
show_status() {
    echo ""
    echo "📊 Current System Status:"
    echo "=========================="

    # PM2 process status
    echo ""
    echo "🔄 PM2 Processes:"
    pm2 ls | grep -E "(aican-|aicanfly-)" || echo "No AiCan processes found"

    # Synergy agents status
    echo ""
    echo "🤖 Autonomous Agents:"
    ps aux | grep -E "(claude_code|workflow_manager|general_purpose)" | grep -v grep | wc -l | xargs echo "Active agents:"

    # Memory usage
    echo ""
    echo "💾 Memory Usage:"
    ps aux | grep -E "(python3.*agents|node.*aican)" | awk '{sum+=$4} END {printf "Agent memory: %.1f%%\n", sum}'

    # Port status
    echo ""
    echo "🔌 Service Ports:"
    lsof -i :3000 >/dev/null 2>&1 && echo "✅ Web (3000)" || echo "❌ Web (3000)"
    lsof -i :3001 >/dev/null 2>&1 && echo "✅ Collab (3001)" || echo "❌ Collab (3001)"
    lsof -i :8899 >/dev/null 2>&1 && echo "✅ Hub (8899)" || echo "❌ Hub (8899)"
}

# Main monitoring interface
while true; do
    clear
    show_status

    echo ""
    echo "🎛️ Monitoring Commands:"
    echo "======================="
    echo "1) Hub logs        - pm2 logs aican-hub"
    echo "2) Web logs        - pm2 logs aican-fly-web"
    echo "3) Collab logs     - pm2 logs aicanfly-collab"
    echo "4) All logs        - pm2 logs --lines 20"
    echo "5) Real-time stats - pm2 monit"
    echo "6) Agent status    - ps aux | grep agents"
    echo ""
    echo "Press Ctrl+C to exit, or wait 30s for refresh..."

    sleep 30
done
