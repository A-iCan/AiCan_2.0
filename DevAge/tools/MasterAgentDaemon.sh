#!/bin/bash
# Master Agent Persistence Daemon
# Ensures the MasterTAAAgent is always running (auto-restart).

set -euo pipefail

AGENT_SCRIPT="$(cd "$(dirname "$0")"/.. && pwd)/aican/agents/master_taa_agent.py"
LOG_DIR="$(cd "$(dirname "$0")"/.. && pwd)/logs"
LOG_FILE="${LOG_DIR}/master_agent_daemon.log"
RESTART_DELAY=10

mkdir -p "${LOG_DIR}"
echo "Starting Master Agent Daemon at $(date)" >> "${LOG_FILE}"

while true; do
  echo "[$(date)] Running MasterTAAAgent.py..." >> "${LOG_FILE}" 2>&1
  PYTHONPATH="$(cd "$(dirname "$0")"/.. && pwd)" /usr/bin/env python3 "${AGENT_SCRIPT}" >> "${LOG_FILE}" 2>&1
  AGENT_EXIT_CODE=$?

  if [ "${AGENT_EXIT_CODE}" -ne 0 ]; then
    echo "[$(date)] MasterTAAAgent exited with code ${AGENT_EXIT_CODE}. Restarting in ${RESTART_DELAY}s." >> "${LOG_FILE}"
  else
    echo "[$(date)] MasterTAAAgent exited cleanly. Restarting in ${RESTART_DELAY}s." >> "${LOG_FILE}"
  fi

  sleep "${RESTART_DELAY}"
done


