#!/usr/bin/env bash
set -euo pipefail

# Run agent preflight loop
# Usage: ./scripts/run_agent_preflight.sh <agent_id> [max_cycles]

AGENT_ID="${1:-CC}"
MAX_CYCLES="${2:-10}"
GITHUB_TOKEN="${GITHUB_TOKEN:-}"

if [ -z "$GITHUB_TOKEN" ]; then
  echo "ERROR: GITHUB_TOKEN environment variable not set" >&2
  exit 1
fi

cd "$(dirname "$0")/.."

python3 << EOF
import os
import sys
sys.path.insert(0, '.')

from aican.agents.base_agent import BaseAgent
from aican.agents.io.team_bus_client import TeamBusClient

# Create agent instance
bus = TeamBusClient(github_token=os.getenv("GITHUB_TOKEN"))
agent = BaseAgent(agent_id="${AGENT_ID}", bus=bus)

# Override _execute_tasks with a minimal implementation for testing
def execute_tasks(messages):
    return {
        "tasks_completed": [],
        "tasks_failed": [],
        "errors": ["BaseAgent._execute_tasks() not implemented - use a concrete agent subclass"],
        "execution_time_seconds": 0.0,
        "messages_processed": len(messages),
    }

agent._execute_tasks = execute_tasks

# Run preflight loop
print(f"Running preflight for agent: ${AGENT_ID}")
print(f"Max cycles: ${MAX_CYCLES}")
agent.run_until_idle(max_cycles=int("${MAX_CYCLES}"))
EOF

