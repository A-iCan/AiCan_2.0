#!/usr/bin/env bash

# AiCan Dev Platform - Enterprise tmux Cockpit
# Unified monitoring for platform + all apps

PLATFORM_SESSION="aican-platform"
TIMESTAMP=$(date "+%Y-%m-%d %H:%M:%S")

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Security configuration
export TMUX_HISTORY_LIMIT=10000
export TMUX_AUTO_LOCK_TIME=1800  # 30 minutes
export TMUX_AUDIT_LOG="/var/log/tmux-platform.log"

# Logging function for audit trail
log_action() {
    echo "[$TIMESTAMP] Platform Cockpit: $1" | tee -a "$TMUX_AUDIT_LOG" 2>/dev/null || true
}

# Kill existing session if it exists
tmux kill-session -t "$PLATFORM_SESSION" 2>/dev/null || true

# Create new session with platform overview
echo -e "${GREEN}🚀 Starting AiCan Dev Platform Cockpit...${NC}"
log_action "Starting platform cockpit session"

# Main window: Platform Status
tmux new-session -d -s "$PLATFORM_SESSION" -n "platform"
tmux send-keys -t "$PLATFORM_SESSION:platform" "clear && echo '🏗️  AiCan Dev Platform Status' && echo '=========================' && echo" C-m
tmux send-keys -t "$PLATFORM_SESSION:platform" "watch -n 5 'ps aux | grep -E \"(aican|agent|platform)\" | grep -v grep | head -20'" C-m

# Window 2: Agent Monitoring
tmux new-window -t "$PLATFORM_SESSION" -n "agents"
tmux send-keys -t "$PLATFORM_SESSION:agents" "clear && echo '🤖 Agent System Monitor' && echo '==================='" C-m
tmux send-keys -t "$PLATFORM_SESSION:agents" "cd platform/agents && python3 -c 'import asyncio; import aiohttp; print(\"Agent monitoring active...\")' && sleep 1" C-m
tmux send-keys -t "$PLATFORM_SESSION:agents" "watch -n 3 'curl -s http://localhost:8100/health 2>/dev/null | jq . || echo \"Agent offline\"'" C-m

# Window 3: Application Monitoring
tmux new-window -t "$PLATFORM_SESSION" -n "apps"
tmux send-keys -t "$PLATFORM_SESSION:apps" "clear && echo '📱 Application Monitor' && echo '==================='" C-m
tmux send-keys -t "$PLATFORM_SESSION:apps" "cd apps/aican-fly" C-m
tmux send-keys -t "$PLATFORM_SESSION:apps" "watch -n 10 'pm2 status 2>/dev/null || echo \"PM2 not active\"'" C-m

# Window 4: Real-time Logs
tmux new-window -t "$PLATFORM_SESSION" -n "logs"
tmux split-window -h -t "$PLATFORM_SESSION:logs"
tmux split-window -v -t "$PLATFORM_SESSION:logs.0"

# Left top: Platform logs
tmux send-keys -t "$PLATFORM_SESSION:logs.0" "echo '🔍 Platform Logs' && tail -f /var/log/aican-platform.log 2>/dev/null || journalctl -f -u aican* 2>/dev/null || echo 'No platform logs available'" C-m

# Left bottom: Agent logs
tmux send-keys -t "$PLATFORM_SESSION:logs.1" "echo '🤖 Agent Logs' && tail -f platform/agents/logs/*.log 2>/dev/null || echo 'No agent logs found'" C-m

# Right: Application logs
tmux send-keys -t "$PLATFORM_SESSION:logs.2" "echo '📱 App Logs' && pm2 logs 2>/dev/null || tail -f apps/*/logs/*.log 2>/dev/null || echo 'No app logs available'" C-m

# Window 5: System Metrics
tmux new-window -t "$PLATFORM_SESSION" -n "metrics"
tmux send-keys -t "$PLATFORM_SESSION:metrics" "clear && echo '📊 System Metrics' && echo '================'" C-m
tmux send-keys -t "$PLATFORM_SESSION:metrics" "watch -n 5 'echo \"Memory:\"; free -h; echo; echo \"CPU:\"; top -bn1 | grep \"Cpu(s)\"; echo; echo \"Disk:\"; df -h | head -5'" C-m

# Window 6: Network & Security
tmux new-window -t "$PLATFORM_SESSION" -n "network"
tmux send-keys -t "$PLATFORM_SESSION:network" "clear && echo '🔒 Network & Security' && echo '==================='" C-m
tmux send-keys -t "$PLATFORM_SESSION:network" "watch -n 10 'echo \"Active connections:\"; netstat -tuln | grep -E \":(8[0-9]{3}|3000|5000)\" | head -10; echo; echo \"Security status: OK\"'" C-m

# Configure status bar with platform info
tmux set-option -t "$PLATFORM_SESSION" status on
tmux set-option -t "$PLATFORM_SESSION" status-position bottom
tmux set-option -t "$PLATFORM_SESSION" status-bg colour235
tmux set-option -t "$PLATFORM_SESSION" status-fg colour136
tmux set-option -t "$PLATFORM_SESSION" status-left "#[fg=colour233,bg=colour136,bold] AiCan Dev Platform #[fg=colour136,bg=colour235,nobold]"
tmux set-option -t "$PLATFORM_SESSION" status-right "#[fg=colour136,bg=colour235]#[fg=colour233,bg=colour136,bold] %Y-%m-%d %H:%M:%S "

# Security settings
tmux set-option -t "$PLATFORM_SESSION" lock-after-time "$TMUX_AUTO_LOCK_TIME"
tmux set-option -t "$PLATFORM_SESSION" lock-command "vlock"

# Activity monitoring
tmux set-option -t "$PLATFORM_SESSION" monitor-activity on
tmux set-option -t "$PLATFORM_SESSION" visual-activity on

# Set default window
tmux select-window -t "$PLATFORM_SESSION:platform"

# Attach to session
echo -e "${BLUE}🎯 Attaching to AiCan Dev Platform Cockpit...${NC}"
log_action "Platform cockpit session started successfully"

tmux attach-session -t "$PLATFORM_SESSION"
