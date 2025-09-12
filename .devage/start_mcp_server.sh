#!/usr/bin/env bash
set -euo pipefail

export TMUX_TMPDIR=~/.tmux-sockets
echo "🚀 Starting MCP Server on port 8080"

# Start MCP server in tmux session
tmux new-session -d -s mcp_server -n main
tmux send-keys -t mcp_server "cd /Users/nguythe/AiCan_2.0/.devage" C-m
tmux send-keys -t mcp_server "python3 -m http.server 8080 --bind localhost" C-m

echo "✅ MCP Server started in tmux session: mcp_server"
echo "📊 Server: localhost:8080"
