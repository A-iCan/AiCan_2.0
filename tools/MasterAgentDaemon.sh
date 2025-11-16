#!/bin/bash
# Master Agent Persistence Daemon
# Ensures the MasterTAAAgent is always running.
set -euo pipefail

# Set PYTHONPATH to project root for module imports
export PYTHONPATH="/home/user/AiCan_2.0:${PYTHONPATH:-}"

AGENT_SCRIPT="./aican/agents/master_taa_agent.py"
LOG_DIR="./logs"
LOG_FILE="${LOG_DIR}/master_agent_daemon.log"
RESTART_DELAY=10
mkdir -p "$LOG_DIR"
echo "[START] $(date -u +%Y-%m-%dT%H:%M:%SZ) MasterAgentDaemon starting" >> "$LOG_FILE"
while true; do
  echo "[RUN ] $(date -u +%Y-%m-%dT%H:%M:%SZ) launching MasterTAAAgent.py" >> "$LOG_FILE" 2>&1
  if [ -f "$AGENT_SCRIPT" ]; then
    python3 "$AGENT_SCRIPT" >> "$LOG_FILE" 2>&1 || true
    EXIT_CODE=$?
  else
    echo "[ERR ] $(date -u +%Y-%m-%dT%H:%M:%SZ) missing agent: $AGENT_SCRIPT" >> "$LOG_FILE"
    EXIT_CODE=127
  fi
  if [ $EXIT_CODE -ne 0 ]; then
    echo "[RETRY] $(date -u +%Y-%m-%dT%H:%M:%SZ) agent exit=$EXIT_CODE; restart in ${RESTART_DELAY}s" >> "$LOG_FILE"
  else
    echo "[OK  ] $(date -u +%Y-%m-%dT%H:%M:%SZ) agent exited cleanly; restart in ${RESTART_DELAY}s" >> "$LOG_FILE"
  fi
  sleep "$RESTART_DELAY"
done
