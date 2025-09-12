#!/usr/bin/env bash
set -euo pipefail

export TMUX_TMPDIR=~/.tmux-sockets
echo "⚙️ Starting search_worker on port 8085"

tmux new-session -d -s search_worker -n main
tmux send-keys -t search_worker "cd /Users/nguythe/AiCan_2.0/.devage" C-m
tmux send-keys -t search_worker "pip install fastapi uvicorn pydantic" C-m
tmux send-keys -t search_worker "python3 search_worker.py" C-m

echo "✅ search_worker started in tmux session: search_worker"
