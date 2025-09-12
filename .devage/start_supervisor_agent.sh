#!/usr/bin/env bash
set -euo pipefail

export TMUX_TMPDIR=~/.tmux-sockets
echo "👁️ Starting Supervisor Agent on port 8082"

tmux new-session -d -s supervisor_agent -n main
tmux send-keys -t supervisor_agent "cd /Users/nguythe/AiCan_2.0/.devage" C-m
tmux send-keys -t supervisor_agent "pip install fastapi uvicorn pydantic" C-m
tmux send-keys -t supervisor_agent "python3 supervisor_agent.py" C-m

echo "✅ Supervisor Agent started in tmux session: supervisor_agent"
