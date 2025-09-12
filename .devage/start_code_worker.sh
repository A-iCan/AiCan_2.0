#!/usr/bin/env bash
set -euo pipefail

export TMUX_TMPDIR=~/.tmux-sockets
echo "⚙️ Starting code_worker on port 8083"

tmux new-session -d -s code_worker -n main
tmux send-keys -t code_worker "cd /Users/nguythe/AiCan_2.0/.devage" C-m
tmux send-keys -t code_worker "pip install fastapi uvicorn pydantic" C-m
tmux send-keys -t code_worker "python3 code_worker.py" C-m

echo "✅ code_worker started in tmux session: code_worker"
