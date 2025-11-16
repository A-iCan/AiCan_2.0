"""
v3 Bus Integration for Scientific Method Framework

Enables multi-agent experiment coordination via the v3 bus protocol.
Experiments can be triggered, monitored, and reported through bus messages.

Integration Points:
- DIRECTIVE → Start experiment
- STATUS → Report experiment progress
- RESULT → Share experiment outcomes
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional

from aican.science.framework import ScientificMethod, Experiment, ExperimentOutcome


class BusExperimentCoordinator:
    """
    Coordinates experiments via v3 bus protocol.
    
    Enables:
    - CU → CG: "Run monetization radar experiment"
    - CG → CU: "Experiment E2 completed, verdict: KEEP"
    - System → All: "Guardrail violation detected, rolling back"
    
    Example v3 DIRECTIVE:
        {
          "schema": "v3",
          "kind": "DIRECTIVE",
          "source": "CU:devage",
          "role": "CG",
          "from": "CU",
          "to": "CG",
          "correlation_id": "experiment-e2-monetization-radar",
          "idempotency_key": "cu-exp-e2-001",
          "priority": 7,
          "ts": "2025-11-16T00:00:00Z",
          "body": "Run E2: CG Monetization Radar experiment. Scan repos for monetizable features.",
          "pointers": [
            "DevAge/experiments/E2_monetization_radar.md"
          ]
        }
    
    Example v3 STATUS response:
        {
          "schema": "v3",
          "kind": "STATUS",
          "source": "CG:scientific-method",
          "role": "CG",
          "from": "CG",
          "to": "CU",
          "correlation_id": "experiment-e2-monetization-radar",
          "idempotency_key": "cg-exp-e2-result-001",
          "priority": 7,
          "ts": "2025-11-16T01:00:00Z",
          "body": "E2 completed. Verdict: KEEP. NNP: 0.75. Deploying to production.",
          "pointers": [
            "DevAge/experiments/results/E2_result.json"
          ],
          "meta": {
            "verdict": "KEEP",
            "nnp_score": 0.75,
            "violations": 0,
            "rollback_triggered": false
          }
        }
    """
    
    def __init__(self, workspace: Path = None):
        """Initialize bus coordinator"""
        self.workspace = workspace or Path("/home/user/AiCan_2.0")
        self.bus_outbox = self.workspace / "DevAge" / "bus" / "outbox" / "bus_outbox.jsonl"
        self.method = ScientificMethod(workspace)
    
    def post_experiment_directive(
        self,
        experiment_id: str,
        title: str,
        description: str,
        correlation_id: str,
        from_agent: str = "CU",
        to_agent: str = "CG"
    ):
        """
        Post experiment DIRECTIVE to bus.
        
        Args:
            experiment_id: Experiment ID
            title: Experiment title
            description: What to test
            correlation_id: Bus correlation ID
            from_agent: Requesting agent
            to_agent: Target agent
        """
        message = {
            "schema": "v3",
            "kind": "DIRECTIVE",
            "source": f"{from_agent}:experiment-request",
            "role": to_agent,
            "from": from_agent,
            "to": to_agent,
            "correlation_id": correlation_id,
            "idempotency_key": f"{from_agent.lower()}-exp-{experiment_id.lower()}-directive",
            "priority": 7,
            "ts": datetime.now(timezone.utc).isoformat(),
            "body": f"Run experiment {experiment_id}: {title}. {description}",
            "pointers": [
                f"DevAge/experiments/{experiment_id}.md"
            ]
        }
        
        self._append_to_bus(message)
    
    def post_experiment_result(
        self,
        outcome: ExperimentOutcome,
        correlation_id: str,
        from_agent: str = "CG",
        to_agent: str = "CU"
    ):
        """
        Post experiment STATUS/RESULT to bus.
        
        Args:
            outcome: ExperimentOutcome from evaluate_experiment
            correlation_id: Bus correlation ID (matches DIRECTIVE)
            from_agent: Reporting agent
            to_agent: Target agent
        """
        message = {
            "schema": "v3",
            "kind": "STATUS",
            "source": f"{from_agent}:scientific-method",
            "role": from_agent,
            "from": from_agent,
            "to": to_agent,
            "correlation_id": correlation_id,
            "idempotency_key": f"{from_agent.lower()}-exp-{outcome.experiment_id.lower()}-result",
            "priority": 7,
            "ts": datetime.now(timezone.utc).isoformat(),
            "body": (
                f"Experiment {outcome.experiment_id} completed. "
                f"Verdict: {outcome.verdict}. "
                f"NNP: {outcome.nnp_score:.3f}. "
                f"{'Deploying to production.' if outcome.verdict == 'KEEP' else 'Needs iteration.' if outcome.verdict == 'INTEGRATE' else 'Rolling back.'}"
            ),
            "pointers": [
                f"DevAge/experiments/results/{outcome.experiment_id}_result.json"
            ],
            "meta": {
                "verdict": outcome.verdict,
                "nnp_score": outcome.nnp_score,
                "accepted": outcome.accepted,
                "violations": len(outcome.violations),
                "rollback_triggered": outcome.rollback_triggered,
                "reason": outcome.reason
            }
        }
        
        self._append_to_bus(message)
        
        # Also save detailed result
        self._save_experiment_result(outcome)
    
    def _append_to_bus(self, message: Dict):
        """Append message to bus outbox"""
        self.bus_outbox.parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.bus_outbox, "a") as f:
            f.write(json.dumps(message) + "\n")
    
    def _save_experiment_result(self, outcome: ExperimentOutcome):
        """Save detailed experiment result"""
        results_dir = self.workspace / "DevAge" / "experiments" / "results"
        results_dir.mkdir(parents=True, exist_ok=True)
        
        result_file = results_dir / f"{outcome.experiment_id}_result.json"
        
        result_data = {
            "experiment_id": outcome.experiment_id,
            "verdict": outcome.verdict,
            "nnp_score": outcome.nnp_score,
            "accepted": outcome.accepted,
            "reason": outcome.reason,
            "violations": outcome.violations,
            "rollback_triggered": outcome.rollback_triggered,
            "statistical_summary": outcome.statistical_summary,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        with open(result_file, "w") as f:
            json.dumps(result_data, f, indent=2)


def create_bus_coordinator(workspace: Path = None) -> BusExperimentCoordinator:
    """Create bus experiment coordinator"""
    return BusExperimentCoordinator(workspace)
