#!/usr/bin/env bash
set -euo pipefail

export TMUX_TMPDIR=~/.tmux-sockets
echo "🎯 Starting Planner Agent on port 8081"

# Start Planner Agent in tmux session
tmux new-session -d -s planner_agent -n main
tmux send-keys -t planner_agent "cd /Users/nguythe/AiCan_2.0/.devage" C-m
tmux send-keys -t planner_agent "pip install fastapi uvicorn pydantic" C-m
tmux send-keys -t planner_agent "python3 planner_agent.py" C-m

echo "✅ Planner Agent started in tmux session: planner_agent"
