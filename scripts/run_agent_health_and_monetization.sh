#!/usr/bin/env bash
set -euo pipefail

echo ">>> [A] Checking and repairing agents if needed"
python3 scripts/agent_health_and_monetization_orchestrator.py check-agents || {
  echo ">>> Agents unhealthy, attempting repair..."
  python3 scripts/agent_health_and_monetization_orchestrator.py repair-agents
  echo ">>> Re-running agent health check..."
  python3 scripts/agent_health_and_monetization_orchestrator.py check-agents
}

echo ">>> [B] Running MergeProof monetization experiment batch"
python3 scripts/agent_health_and_monetization_orchestrator.py run-mergeproof-experiment

echo ">>> [C] Evaluating AiCan Dev Scientific Method gate"
python3 scripts/agent_health_and_monetization_orchestrator.py evaluate-scientific-gate

echo ">>> SUCCESS: Agents healthy, MergeProof experiments executed, scientific gate enforced."

