#!/usr/bin/env bash
# tmux cockpit: Hub | Web App | Collab Agent

SESSION="aican-cockpit"
tmux kill-session -t $SESSION 2>/dev/null || true

echo "🚀 Starting AiCan Fly tmux cockpit..."

# Create main session with hub logs
tmux new-session -d -s $SESSION -n hub "pm2 logs aican-hub"

# Split horizontally for web app logs
tmux split-window -h -t $SESSION "pm2 logs aican-fly-web"

# Split the right pane vertically for collab agent
tmux split-window -v -t $SESSION:0.1 "pm2 logs aicanfly-collab"

# Add a status window for PM2 overview
tmux new-window -t $SESSION -n status "watch 'pm2 ls | grep -E \"(aican-|aicanfly-)\"'"

# Add a general logs window for all agents
tmux new-window -t $SESSION -n agents "pm2 logs --lines 50"

# Select the main hub pane
tmux select-window -t $SESSION:0
tmux select-pane -t 0

# Enable mouse support for easier navigation
tmux set-option -g mouse on

# Set better pane titles
tmux set-option -g pane-border-status top
tmux set-option -g pane-border-format "#{pane_index}: #{pane_title}"

# Name the panes for clarity
tmux select-pane -t 0 -T "Hub Logs"
tmux select-pane -t 1 -T "Web App"
tmux select-pane -t 2 -T "Collab Agent"

echo "✅ Cockpit ready!"
echo ""
echo "Commands:"
echo "  📺 Attach: tmux attach -t $SESSION"
echo "  🔌 Detach: Ctrl-b d (while attached)"
echo "  ❌ Kill:   tmux kill-session -t $SESSION"
echo ""
echo "Windows:"
echo "  0: hub     - Main service logs (3 panes)"
echo "  1: status  - PM2 process overview"
echo "  2: agents  - All agent logs combined"
echo ""
echo "Navigation:"
echo "  🔄 Switch windows: Ctrl-b 0/1/2"
echo "  ⬅️➡️ Switch panes: Ctrl-b arrow keys"
