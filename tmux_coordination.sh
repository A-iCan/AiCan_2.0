#!/usr/bin/env bash
set -euo pipefail

# TMUX Coordination Script for AAG 6-Terminal Setup
say(){ printf "\033[1;32m▶ %s\033[0m\n" "$*"; }
warn(){ printf "\033[1;33m⚠ %s\033[0m\n" "$*"; }

say "🖥️  TMUX AAG 6-Terminal Coordination Setup"

# Check if we're in tmux
if [[ -z "${TMUX:-}" ]]; then
  warn "Not in tmux session. Starting new session..."
  tmux new-session -d -s aag-coordination -c /Users/nguythe/AiCan_2.0
  tmux split-window -h
  tmux split-window -v
  tmux select-pane -t 0
  tmux split-window -v
  tmux select-pane -t 2
  tmux split-window -h
  tmux select-pane -t 4
  tmux split-window -h

  say "✅ Created 6-pane tmux session: aag-coordination"
  say "💡 Attach with: tmux attach-session -t aag-coordination"
  exit 0
fi

# Setup each pane with specific roles
say "Configuring terminal roles..."

# Pane 0: Main coordinator (Tu orchestration)
tmux send-keys -t 0 'export AAG_ROLE="coordinator"; export AAG_MODE="autonomous"' Enter
tmux send-keys -t 0 'echo "🎭 Terminal 1: Tu Coordinator - Autonomous Mode Active"' Enter

# Pane 1: Build & Deploy Agent
tmux send-keys -t 1 'export AAG_ROLE="build_deploy"; export AAG_MODE="autonomous"' Enter
tmux send-keys -t 1 'echo "🔨 Terminal 2: Build/Deploy Agent"' Enter

# Pane 2: Test & QA Agent
tmux send-keys -t 2 'export AAG_ROLE="qa_test"; export AAG_MODE="autonomous"' Enter
tmux send-keys -t 2 'echo "🧪 Terminal 3: QA/Test Agent"' Enter

# Pane 3: Research Agent
tmux send-keys -t 3 'export AAG_ROLE="research"; export AAG_MODE="autonomous"' Enter
tmux send-keys -t 3 'echo "🔍 Terminal 4: Research Agent"' Enter

# Pane 4: Content Agent
tmux send-keys -t 4 'export AAG_ROLE="content"; export AAG_MODE="autonomous"' Enter
tmux send-keys -t 4 'echo "📝 Terminal 5: Content Agent"' Enter

# Pane 5: Monitor & Metrics
tmux send-keys -t 5 'export AAG_ROLE="monitor"; export AAG_MODE="autonomous"' Enter
tmux send-keys -t 5 'echo "📊 Terminal 6: Monitor/Metrics"' Enter
tmux send-keys -t 5 'tail -f /Users/nguythe/.synergy_coordination/aican-fly/daemon.out' Enter

say "✅ All 6 terminals configured with autonomous agents"

echo ""
say "🎮 COORDINATION COMMANDS:"
echo "• Broadcast to all: tmux set-window-option synchronize-panes on"
echo "• Stop broadcast: tmux set-window-option synchronize-panes off"
echo "• Switch panes: Ctrl+B + arrow keys"
echo "• Show panes: Ctrl+B + q"
echo ""

say "🔄 PHASE EXECUTION:"
echo "• Auto-pipeline: all terminals will receive phase commands via AAA bus"
echo "• Manual override: export AAG_MODE=manual in any pane"
echo "• Resume auto: export AAG_MODE=autonomous"
echo ""

say "📡 AAA BUS STATUS:"
DAEMON_PID=$(pgrep -f "auto_approver.sh" || echo "none")
INBOX_COUNT=$(ls /Users/nguythe/.synergy_coordination/aican-fly/inbox/*.json 2>/dev/null | wc -l | tr -d ' ' || echo "0")
OUTBOX_COUNT=$(ls /Users/nguythe/.synergy_coordination/aican-fly/outbox/*.json 2>/dev/null | wc -l | tr -d ' ' || echo "0")

echo "• Daemon PID: $DAEMON_PID"
echo "• Inbox tickets: $INBOX_COUNT"
echo "• Processed: $OUTBOX_COUNT"
echo "• Deployment: https://aican-lq3asy3pj-theanhbach-6594s-projects.vercel.app"
echo ""

say "🚀 READY FOR AUTONOMOUS 6-TERMINAL COORDINATION!"
say "💡 Test with: echo '{\"cmd\":\"echo '\''Phase executed on all terminals'\''\",\"phase\":\"test\",\"risk\":\"low\"}' > /Users/nguythe/.synergy_coordination/aican-fly/inbox/broadcast.json"
