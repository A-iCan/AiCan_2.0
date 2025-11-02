#!/usr/bin/env bash
# Run the Preflight Team Bus Agent in a safe loop.
# Usage:
#  - Create a Python virtualenv in the repo root: python3 -m venv .venv
#  - Activate and install requirements: source .venv/bin/activate && pip install -r requirements.txt
#  - Export required env vars: export GITHUB_TOKEN=..., export REPO=teano-uTTu-9788/AiCan_2.0, export ISSUE_NUMBER=216
#  - Run: ./scripts/run_agent.sh

set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO_ROOT=$(cd "$SCRIPT_DIR/.." && pwd)
LOG_DIR="$REPO_ROOT/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/preflight-agent-$(date -u +%Y%m%d).log"

# Interval between runs (seconds)
SLEEP_INTERVAL=${SLEEP_INTERVAL:-300}

# Activate virtualenv if present
if [ -f "$REPO_ROOT/.venv/bin/activate" ]; then
  # shellcheck source=/dev/null
  source "$REPO_ROOT/.venv/bin/activate"
else
  echo "Warning: virtualenv not found at $REPO_ROOT/.venv. Running with system Python."
fi

while true; do
  echo "$(date -u +'%Y-%m-%dT%H:%M:%SZ') - Starting preflight run" | tee -a "$LOG_FILE"
  if command -v python3 >/dev/null 2>&1; then
    python3 "$REPO_ROOT/preflight_agent.py" >>"$LOG_FILE" 2>&1 || echo "$(date -u) - agent run failed" | tee -a "$LOG_FILE"
  else
    echo "python3 not found in PATH" | tee -a "$LOG_FILE"
    exit 1
  fi
  echo "$(date -u +'%Y-%m-%dT%H:%M:%SZ') - Finished preflight run" | tee -a "$LOG_FILE"
  sleep "$SLEEP_INTERVAL"
done
