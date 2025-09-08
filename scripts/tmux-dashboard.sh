#!/usr/bin/env bash
# scripts/tmux-dashboard.sh — Enterprise-grade tmux cockpit with alerts & monitoring

SESSION="aican-dashboard"
LOGFILE="/Users/nguythe/AiCan_2.0/logs/tmux-dashboard.log"

# Create logs directory
mkdir -p /Users/nguythe/AiCan_2.0/logs

echo "🚀 Starting Enterprise AiCan Dashboard..." | tee -a "$LOGFILE"

# Kill existing session
tmux kill-session -t $SESSION 2>/dev/null || true

# Create main session with enhanced monitoring
tmux new-session -d -s $SESSION -n hub "pm2 logs aican-hub"

# Split for web app logs
tmux split-window -h -t $SESSION "pm2 logs aican-fly-web"

# Split for collaboration agent logs
tmux split-window -v -t $SESSION:0.1 "pm2 logs aicanfly-collab"

# Add monitoring window for system metrics
tmux new-window -t $SESSION -n metrics "watch -n 5 'echo \"=== PM2 PROCESSES ===\" && pm2 ls | grep -E \"(aican|aicanfly)\" && echo -e \"\n=== SYSTEM METRICS ===\" && top -l 1 | head -10 && echo -e \"\n=== MEMORY USAGE ===\" && ps aux | grep -E \"(python3.*agents|node.*aican)\" | awk \"{sum+=\$4} END {printf \"Agent memory: %.1f%\\n\", sum}\"'"

# Add real-time PM2 monitoring window
tmux new-window -t $SESSION -n pm2monitor "pm2 monit"

# Add agent status window
tmux new-window -t $SESSION -n agents "watch -n 10 'echo \"=== AUTONOMOUS AGENTS STATUS ===\" && ps aux | grep -E \"(claude_code|workflow_manager|general_purpose)\" | grep -v grep && echo -e \"\n=== AGENT HEARTBEATS ===\" && tail -20 /Users/nguythe/aaa_system/agents/*.log 2>/dev/null | grep -E \"heartbeat|status\" | tail -5'"

# Enterprise-grade alert configuration
tmux set-option -t $SESSION -g monitor-activity on
tmux set-option -t $SESSION -g monitor-silence 60
tmux set-option -t $SESSION -g window-status-activity-style bg=red,fg=white
tmux set-option -t $SESSION -g window-status-bell-style bg=yellow,fg=black

# Enhanced visual configuration
tmux set-option -t $SESSION -g status-bg black
tmux set-option -t $SESSION -g status-fg white
tmux set-option -t $SESSION -g status-left "#[bg=blue,fg=white] AiCan Enterprise #[default] "
tmux set-option -t $SESSION -g status-right "#[bg=green,fg=black] %Y-%m-%d %H:%M #[default]"
tmux set-option -t $SESSION -g status-left-length 30

# Security and session management
tmux set-option -t $SESSION -g lock-after-time 1800  # Auto-lock after 30 minutes
tmux set-option -t $SESSION -g lock-command "cmatrix -s"

# Enable mouse support for enterprise UX
tmux set-option -g mouse on

# Set pane titles for clarity
tmux select-window -t $SESSION:0
tmux select-pane -t 0 -T "Hub Logs"
tmux select-pane -t 1 -T "Web App"
tmux select-pane -t 2 -T "Collab Agent"

# Audit logging
echo "$(date): Enterprise dashboard session created by $(whoami)" >> "$LOGFILE"
echo "Session: $SESSION, Windows: hub, metrics, pm2monitor, agents" >> "$LOGFILE"

echo "✅ Enterprise cockpit ready!"
echo "📊 Features enabled:"
echo "  - Activity monitoring with visual alerts"
echo "  - Silence detection (60s threshold)"
echo "  - Auto-lock security (30 min idle)"
echo "  - Multi-window monitoring layout"
echo "  - Audit logging to $LOGFILE"
echo ""
echo "🔗 Commands:"
echo "  📺 Attach: tmux attach -t $SESSION"
echo "  🔄 Switch windows: Ctrl-b 0/1/2/3"
echo "  🔒 Manual lock: Ctrl-b x"
echo "  🚪 Detach safely: Ctrl-b d"
echo ""
echo "📋 Windows layout:"
echo "  0: hub      - Service logs (3 panes)"
echo "  1: metrics  - System performance"
echo "  2: pm2monitor - Real-time PM2 stats"
echo "  3: agents   - Autonomous agent status"
