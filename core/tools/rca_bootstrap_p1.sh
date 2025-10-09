#!/usr/bin/env bash
# AiCan RCA Bootstrap - P1
# Root Cause Analysis script for system diagnostics
set -euo pipefail

echo "🧠 Running Root Cause Analysis..."

# Create output directory
mkdir -p ~/DevAge/s23g/coordination ~/.aidsm/state/logs

# Capture pane snapshot
tmux list-panes -F "#{pane_index} #{pane_current_command}" > ~/DevAge/s23g/coordination/RCA_pane_status.txt
echo "✅ Pane snapshot captured"

# Check wrappers
echo "Checking wrappers..."
for w in p1_wrapper.sh p2_wrapper.sh p3_wrapper.sh; do
  if [ -x "$HOME/bin/$w" ]; then
    echo "✔ $w OK"
  else
    echo "❌ Missing or not executable: $w"
  fi
done

# Check PATH and Node
echo "🔍 Checking PATH and Node..."
if command -v node >/dev/null; then
  echo "✔ Node available: $(node --version)"
else
  echo "❌ Node not found"
fi

# Check Claude CLI
if command -v claude >/dev/null; then
  echo "✔ Claude CLI available: $(claude --version)"
elif [ -x "$HOME/bin/ccli" ]; then
  echo "✔ ccli shim available"
else
  echo "❌ Claude CLI not found"
fi

# Check tmux session
echo "📦 Checking tmux session..."
if tmux -S ~/.tmux/aican_trinity.sock has-session -t AICAN_TRINITY 2>/dev/null; then
  echo "✔ Session AICAN_TRINITY active"
  tmux -S ~/.tmux/aican_trinity.sock list-panes -t AICAN_TRINITY -F "#{pane_index} #{pane_current_command} #{pane_width}x#{pane_height}"
else
  echo "❌ Session AICAN_TRINITY missing"
fi

# Check agent processes
echo "🤖 Checking persistent agents..."
ps -p 66987,47512,16270,16269,68710,68709,52759 -o pid,etime,command 2>/dev/null || echo "Some agents offline"

# Check disk usage
echo "💾 Checking disk usage..."
df -h ~ | tail -1

# Generate summary
SUMMARY="RCA Summary $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "$SUMMARY" > ~/.aidsm/state/logs/rca_summary.log
echo "Hook status: $(grep -c 'enabled.*true' ~/.claude.json 2>/dev/null || echo '0') hooks enabled" >> ~/.aidsm/state/logs/rca_summary.log
echo "Coordination files: $(ls ~/DevAge/s23g/coordination/*.json 2>/dev/null | wc -l)" >> ~/.aidsm/state/logs/rca_summary.log
echo "📋 RCA complete - summary saved to ~/.aidsm/state/logs/rca_summary.log"

cat ~/.aidsm/state/logs/rca_summary.log
