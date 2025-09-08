#!/usr/bin/env bash
set -euo pipefail
SESSION="${SESSION:-s3}"
ROOT="${ROOT:-$HOME/AiCan_2.0}"

echo "🚀 Starting S³ Synergy Bus tmux cockpit..."

if ! redis-cli ping >/dev/null 2>&1; then
    echo "❌ Redis not running. Starting..."
    brew services start redis
    sleep 2
fi

if ! tmux has-session -t "$SESSION" 2>/dev/null; then
  echo "Creating new tmux session: $SESSION"
  tmux new-session -d -s "$SESSION" -n ops
  # Left pane: Next.js dev (Fly)
  tmux send-keys -t "$SESSION":ops.0 "cd $ROOT/aicanfly && npm run dev" C-m
  # Right top: Collab Agent
  tmux split-window -h -t "$SESSION":ops
  tmux send-keys -t "$SESSION":ops.1 "node $ROOT/scripts/s3-collab-agent.js" C-m
  # Right bottom: Bus monitor (live events)
  tmux split-window -v -t "$SESSION":ops.1
  tmux send-keys -t "$SESSION":ops.2 "redis-cli MONITOR" C-m
  tmux select-layout -t "$SESSION":ops tiled
  echo "✅ Created 3-pane layout: Next.js | Collab Agent | Bus Monitor"
else
  echo "Session '$SESSION' already exists"
fi

echo "🔗 S³ Synergy Bus active - attaching to tmux session"
echo "Press Ctrl+B, then D to detach"
tmux attach -t "$SESSION"
