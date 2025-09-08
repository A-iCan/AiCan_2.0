#!/usr/bin/env bash
# bin/resume.sh - One-liner to resume AiCan Dev session in new terminal
set -euo pipefail

echo "🚀 Resuming AiCan Dev Session..."

# Step 1: Navigate to project directory
cd "$(dirname "$0")/.."
echo "📁 Working directory: $(pwd)"

# Step 2: Source environment variables
if [[ -f ".env.local" ]]; then
  source .env.local
  echo "✅ Loaded .env.local"
fi

if [[ -f ".env" ]]; then
  source .env
  echo "✅ Loaded .env"
fi

# Load shell profile for any aliases/functions
if [[ -f "$HOME/.zshrc" ]]; then
  source "$HOME/.zshrc" 2>/dev/null || true
elif [[ -f "$HOME/.bashrc" ]]; then
  source "$HOME/.bashrc" 2>/dev/null || true
fi

# Step 3: Set GPS session
export AICAN_SESSION_ID="AICAN_DEV_$(date +%s)"
export GPS_CONTEXT="AICAN_DEVAPP"
echo "🛰 GPS Session: $AICAN_SESSION_ID"
echo "🌍 GPS Context: $GPS_CONTEXT"

# Step 4: Check/restart PM2 processes
if command -v pm2 >/dev/null 2>&1; then
  echo "🔄 Checking PM2 processes..."
  pm2 ls 2>/dev/null || pm2 resurrect 2>/dev/null || echo "⚠️ No PM2 processes to resurrect"
else
  echo "⚠️ PM2 not installed"
fi

# Step 5: Check tmux sessions
if command -v tmux >/dev/null 2>&1; then
  echo "📺 Available tmux sessions:"
  tmux list-sessions 2>/dev/null || echo "   No active tmux sessions"
fi

# Step 6: System health check
echo "🔍 System Health Check:"

# Check core services
services=("story-layer:4001" "devapp:3001" "fly:3007")
for service in "${services[@]}"; do
  name=${service%:*}
  port=${service#*:}
  if curl -s "http://localhost:$port/health" >/dev/null 2>&1; then
    echo "   ✅ $name (port $port) - responding"
  else
    echo "   ❌ $name (port $port) - not responding"
  fi
done

# Check for devapp CLI
if [[ -x "./bin/devapp" ]]; then
  echo "   ✅ devapp CLI available"
  ./bin/devapp status 2>/dev/null || echo "   ⚠️ devapp status failed"
else
  echo "   ❌ devapp CLI not found"
fi

# Log session resume
mkdir -p ~/.aican_sessions
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) RESUME $AICAN_SESSION_ID CONTEXT=$GPS_CONTEXT" \
  >> ~/.aican_sessions/enhanced.log

echo ""
echo "✅ Resume complete! Current context:"
echo "   📂 Directory: $(pwd)"
echo "   🌍 Environment: ${NODE_ENV:-development}"
echo "   🆔 Session: $AICAN_SESSION_ID"
echo "   🛰 GPS Context: $GPS_CONTEXT"
echo ""
echo "💡 Quick commands:"
echo "   ./bin/devapp status     # Check platform health"
echo "   claude /status          # Resume Claude Code context"
echo "   pm2 logs               # View service logs"
echo "   tmux attach -t [name]  # Attach to tmux session"
