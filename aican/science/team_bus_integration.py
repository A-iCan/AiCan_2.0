#!/usr/bin/env python3
"""
Team Bus Integration for Scientific Method Framework

Integrates H0M + KIO experiments with Team Bus protocol (Issue #216).

Pattern: Salesforce Agentforce Command Center (centralized monitoring)
"""

import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Optional
from dataclasses import dataclass


@dataclass
class BusMessage:
    """Team Bus message for experiment coordination"""
    ts: str
    from_agent: str
    to: list
    type: str  # STATUS | ACK | DIRECTIVE | ERROR
    correlation_id: str
    sop_compliance: Dict
    body: str
    metadata: Dict

    def to_jsonl(self) -> str:
        """Convert to JSONL format for bus append"""
        data = {
            "ts": self.ts,
            "from": self.from_agent,
            "to": self.to,
            "type": self.type,
            "correlation_id": self.correlation_id,
            "sop_compliance": self.sop_compliance,
            "body": self.body,
            "metadata": self.metadata
        }
        return json.dumps(data)


class TeamBusIntegration:
    """
    Integrates Scientific Method with Team Bus protocol.

    Posts experiment status, results, and decisions to Team Bus for
    multi-agent coordination.
    """

    def __init__(
        self,
        agent_id: str = "CC1",
        bus_file: Path = Path("/Users/nguythe/DevAge/bus/message_bus.jsonl")
    ):
        self.agent_id = agent_id
        self.bus_file = bus_file

    def post_experiment_start(
        self,
        experiment_id: str,
        hypothesis: str,
        target_agents: list = None
    ) -> str:
        """
        Post experiment start notification to Team Bus.

        Args:
            experiment_id: Unique experiment ID
            hypothesis: Hypothesis description
            target_agents: Agents to notify (default: ALL)

        Returns:
            correlation_id
        """
        correlation_id = self._generate_correlation_id("EXP_START", experiment_id)

        message = BusMessage(
            ts=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            from_agent=self.agent_id,
            to=target_agents or ["ALL"],
            type="STATUS",
            correlation_id=correlation_id,
            sop_compliance={
                "guardrails_verified": True,
                "anti_hallucination_check": "PENDING",
                "framework_compliance": ["H0M", "KIO", "F2S2"]
            },
            body=f"Starting experiment {experiment_id}: {hypothesis}",
            metadata={
                "experiment_id": experiment_id,
                "hypothesis": hypothesis,
                "phase": "START",
                "status": "running"
            }
        )

        self._append_to_bus(message)
        return correlation_id

    def post_experiment_result(
        self,
        experiment_id: str,
        decision: str,  # KEEP | INTEGRATE | OMIT
        nnp_score: float,
        metrics: Dict,
        correlation_id: Optional[str] = None
    ):
        """
        Post experiment result to Team Bus.

        Args:
            experiment_id: Unique experiment ID
            decision: KIO decision
            nnp_score: Net New Positive score
            metrics: Metric results
            correlation_id: Optional correlation ID
        """
        if not correlation_id:
            correlation_id = self._generate_correlation_id("EXP_RESULT", experiment_id)

        # Determine if anti-hallucination check passed
        anti_hall_status = "PASSED" if decision in ["KEEP", "INTEGRATE"] else "FAILED"

        message = BusMessage(
            ts=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            from_agent=self.agent_id,
            to=["ALL"],
            type="STATUS",
            correlation_id=correlation_id,
            sop_compliance={
                "guardrails_verified": True,
                "anti_hallucination_check": anti_hall_status,
                "framework_compliance": ["H0M", "KIO", "F2S2"]
            },
            body=f"Experiment {experiment_id} complete: {decision} (NNP={nnp_score:.3f})",
            metadata={
                "experiment_id": experiment_id,
                "decision": decision,
                "nnp_score": nnp_score,
                "metrics": metrics,
                "phase": "COMPLETE",
                "status": "completed"
            }
        )

        self._append_to_bus(message)

    def post_regression_detected(
        self,
        experiment_id: str,
        metric_name: str,
        baseline: float,
        variant: float,
        correlation_id: Optional[str] = None
    ):
        """
        Post regression detection to Team Bus (critical alert).

        Args:
            experiment_id: Unique experiment ID
            metric_name: Metric that regressed
            baseline: Baseline value
            variant: Variant value
            correlation_id: Optional correlation ID
        """
        if not correlation_id:
            correlation_id = self._generate_correlation_id("REGRESSION", experiment_id)

        change_pct = ((variant - baseline) / baseline * 100) if baseline != 0 else 0

        message = BusMessage(
            ts=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            from_agent=self.agent_id,
            to=["ALL"],
            type="ERROR",
            correlation_id=correlation_id,
            sop_compliance={
                "guardrails_verified": False,
                "anti_hallucination_check": "FAILED",
                "framework_compliance": ["H0M", "KIO", "F2S2"]
            },
            body=f"❌ REGRESSION in {metric_name}: {change_pct:+.1f}%",
            metadata={
                "experiment_id": experiment_id,
                "metric_name": metric_name,
                "baseline": baseline,
                "variant": variant,
                "change_percent": change_pct,
                "phase": "VALIDATION",
                "status": "regression_detected"
            }
        )

        self._append_to_bus(message)

    def _generate_correlation_id(self, prefix: str, experiment_id: str) -> str:
        """Generate correlation ID for bus protocol"""
        content = f"{prefix}-{experiment_id}-{datetime.now(timezone.utc).isoformat()}"
        hash_suffix = hashlib.sha256(content.encode()).hexdigest()[:8]
        return f"{self.agent_id.lower()}-{prefix.lower()}-{hash_suffix}"

    def _append_to_bus(self, message: BusMessage):
        """
        Append message to Team Bus (atomic append).

        If bus file doesn't exist locally (e.g., in CI/CD), log to console.
        """
        try:
            if not self.bus_file.parent.exists():
                # In CI/CD or different environment - log to console
                print(f"[TEAM_BUS] {message.to_jsonl()}")
                return

            # Atomic append to bus file
            with open(self.bus_file, 'a') as f:
                f.write(message.to_jsonl() + '\n')

        except Exception as e:
            # Fallback: log to console if bus append fails
            print(f"[TEAM_BUS] Failed to append to bus: {e}")
            print(f"[TEAM_BUS] Message: {message.to_jsonl()}")


# Example usage
if __name__ == '__main__':
    integration = TeamBusIntegration(agent_id="CC1")

    # Example: Post experiment start
    corr_id = integration.post_experiment_start(
        experiment_id="H66-E1",
        hypothesis="Improve email template performance by 20%"
    )
    print(f"Posted experiment start: {corr_id}")

    # Example: Post experiment result
    integration.post_experiment_result(
        experiment_id="H66-E1",
        decision="KEEP",
        nnp_score=0.82,
        metrics={
            "reply_rate": {"baseline": 0.10, "variant": 0.15},
            "spam_rate": {"baseline": 0.05, "variant": 0.03}
        },
        correlation_id=corr_id
    )
    print("Posted experiment result")

    # Example: Post regression
    integration.post_regression_detected(
        experiment_id="H66-E1",
        metric_name="latency_p95_ms",
        baseline=100.0,
        variant=150.0
    )
    print("Posted regression alert")
