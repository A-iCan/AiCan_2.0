#!/usr/bin/env bash
set -euo pipefail

export TMUX_TMPDIR=~/.tmux-sockets
echo "⚙️ Starting data_worker on port 8084"

tmux new-session -d -s data_worker -n main
tmux send-keys -t data_worker "cd /Users/nguythe/AiCan_2.0/.devage" C-m
tmux send-keys -t data_worker "pip install fastapi uvicorn pydantic" C-m
tmux send-keys -t data_worker "python3 data_worker.py" C-m

echo "✅ data_worker started in tmux session: data_worker"
