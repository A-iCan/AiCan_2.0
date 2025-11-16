#!/usr/bin/env python3
"""
Scientific Coordinator Agent - Event-Driven Experiment Orchestration

Architecture: CORE SUBAGENT (NOT daemon, event-driven via bus)
Pattern: Meta AI Lab (rapid experimentation) + Salesforce Agentforce (batch testing)
Integration: Bus Protocol v3 with idempotency keys

Key Differences from CF's Model:
- NOT autonomous daemon (user/event-triggered only)
- Event-driven via bus protocol (not polling)
- Integrates with existing agents (CU, CC, GH)
- Respects Jules 300/day capacity limit
- Zero regression enforcement

References:
    - .claude/CLAUDE.md § 1.0 Agent Architecture Fundamentals
    - CLAUDE.md § 3.4 CONTEXT Framework
    - aican/science/experiment_registry.py
    - aican/science/h0m_validator.py
"""

import asyncio
import hashlib
import json
import logging
import subprocess
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from anthropic import Anthropic

from aican.science.experiment_registry import (
    ExperimentMetadata,
    ExperimentRegistry,
    ExperimentStatus,
    ExperimentVerdict,
    RegressionCheck,
    StatisticalDesign,
    create_registry,
)
from aican.science.h0m_validator import (
    H0MValidator,
    ValidationResult,
)


logger = logging.getLogger(__name__)


@dataclass
class ExperimentDirective:
    """Experiment directive from bus protocol

    Bus Protocol v3 Schema (verified from message_bus.jsonl):
    - correlation_id: Unique ID for tracking
    - from: Source agent
    - to: Target agent(s)
    - type: Message type (DIRECTIVE, COORDINATION, TELEMETRY)
    - action: Specific action
    - ts: Timestamp
    - body: Payload
    """
    correlation_id: str
    hypothesis_id: str
    experiment_id: str
    action: str  # "PROPOSE_EXPERIMENT", "RUN_EXPERIMENT", "EVALUATE_EXPERIMENT"
    payload: Dict

    @classmethod
    def from_bus_message(cls, msg: Dict) -> Optional['ExperimentDirective']:
        """Parse bus message into experiment directive

        Args:
            msg: Bus message (v3 schema)

        Returns:
            ExperimentDirective if valid, None otherwise
        """
        # Validate message type
        if msg.get("type") != "DIRECTIVE":
            return None

        # Validate action
        action = msg.get("action", "")
        if not action.startswith("EXPERIMENT_"):
            return None

        # Extract experiment details
        body = msg.get("body", {})
        hypothesis_id = body.get("hypothesis_id")
        experiment_id = body.get("experiment_id")

        if not hypothesis_id or not experiment_id:
            return None

        return cls(
            correlation_id=msg["correlation_id"],
            hypothesis_id=hypothesis_id,
            experiment_id=experiment_id,
            action=action,
            payload=body
        )


class ScientificCoordinator:
    """Scientific Coordinator Agent - Event-Driven Experiment Orchestration

    Architecture:
    - CORE SUBAGENT (not daemon)
    - Event-driven via bus protocol
    - Orchestrates: CU (code), CC (git), GH (GitHub), Jules (reasoning)

    Workflow:
    1. Receive experiment directive from bus
    2. Validate capacity (Jules 300/day limit)
    3. Create feature branch
    4. Delegate implementation to specialized agents
    5. Collect measurements (n≥300)
    6. Run H₀M statistical validation
    7. Apply KIO verdict (KEEP/INTEGRATE/OMIT)
    8. Merge or revert based on statistical evidence
    """

    def __init__(
        self,
        registry_path: Optional[Path] = None,
        bus_path: Optional[Path] = None,
        jules_daily_limit: int = 300
    ):
        """Initialize scientific coordinator

        Args:
            registry_path: Path to experiment registry
            bus_path: Path to message bus
            jules_daily_limit: Daily Jules task limit (default 300)
        """
        self.agent_id = "scientific_coordinator"
        self.model = "claude-3-5-sonnet-20241022"

        # Initialize Anthropic client
        self.client = Anthropic()

        # Initialize experiment registry
        self.registry = create_registry(registry_path)

        # Bus protocol path
        if bus_path is None:
            project_root = Path(__file__).parent.parent.parent
            bus_path = project_root / "DevAge" / "bus" / "message_bus.jsonl"
        self.bus_path = bus_path

        # Capacity tracking
        self.jules_daily_limit = jules_daily_limit

        logger.info(f"Initialized {self.agent_id} with registry at {self.registry.registry_path}")

    def post_to_bus(self, message: Dict):
        """Post message to bus protocol v3

        Args:
            message: Bus message (must conform to v3 schema)
        """
        # Validate required fields
        required = ["correlation_id", "from", "to", "type", "ts"]
        missing = [f for f in required if f not in message]
        if missing:
            raise ValueError(f"Missing required bus fields: {missing}")

        # Append to bus
        with open(self.bus_path, "a") as f:
            f.write(json.dumps(message) + "\n")

        logger.info(f"Posted to bus: {message['correlation_id']} ({message['type']})")

    def check_jules_capacity(self, n_tasks: int) -> Tuple[bool, str]:
        """Check if Jules capacity allows experiment

        Args:
            n_tasks: Number of Jules tasks required

        Returns:
            (can_proceed, reason)
        """
        used_today = self.registry.get_jules_usage_today()
        available = self.jules_daily_limit - used_today

        if n_tasks > available:
            return False, f"Insufficient Jules capacity: {n_tasks} requested > {available} available ({used_today}/{self.jules_daily_limit} used today)"

        # Warn if >80% capacity
        if (used_today + n_tasks) > (self.jules_daily_limit * 0.8):
            percent = ((used_today + n_tasks) / self.jules_daily_limit) * 100
            logger.warning(f"Jules capacity at {percent:.0f}%: {used_today + n_tasks}/{self.jules_daily_limit}")

        return True, f"Jules capacity OK: {used_today + n_tasks}/{self.jules_daily_limit} after experiment"

    def generate_idempotency_key(self, correlation_id: str, summary: str) -> str:
        """Generate idempotency key for bus messages

        Pattern: CF's idempotency key (KEEP verdict)
        Format: {actor}-{kind}-{hash}

        Args:
            correlation_id: Correlation ID
            summary: Message summary

        Returns:
            Idempotency key
        """
        content = f"{correlation_id}{summary}"
        hash_suffix = hashlib.sha256(content.encode()).hexdigest()[:8]
        return f"{self.agent_id}-experiment-{hash_suffix}"

    async def propose_experiment(
        self,
        hypothesis_id: str,
        title: str,
        description: str,
        hypothesis: str,
        null_hypothesis: str,
        alternative_hypothesis: str,
        jules_tasks_estimate: int = 50
    ) -> str:
        """Propose new experiment

        Args:
            hypothesis_id: Hypothesis ID (e.g., "H1")
            title: Experiment title
            description: Experiment description
            hypothesis: Hypothesis statement
            null_hypothesis: H₀ statement
            alternative_hypothesis: H₁ statement
            jules_tasks_estimate: Estimated Jules tasks

        Returns:
            experiment_id
        """
        # Check Jules capacity
        can_proceed, capacity_msg = self.check_jules_capacity(jules_tasks_estimate)
        if not can_proceed:
            raise ValueError(f"Cannot propose experiment: {capacity_msg}")

        # Generate experiment ID
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        experiment_id = f"{hypothesis_id}-E-{timestamp}"

        # Generate correlation ID
        correlation_id = f"exp-{hypothesis_id.lower()}-{int(time.time())}"

        # Create statistical design
        stat_design = StatisticalDesign(
            null_hypothesis=null_hypothesis,
            alternative_hypothesis=alternative_hypothesis,
            alpha=0.01,
            power=0.80,
            effect_size_min=0.20,
            n_required=300
        )

        # Create experiment metadata
        experiment = ExperimentMetadata(
            experiment_id=experiment_id,
            hypothesis_id=hypothesis_id,
            correlation_id=correlation_id,
            title=title,
            description=description,
            hypothesis=hypothesis,
            statistical_design=stat_design,
            status=ExperimentStatus.PROPOSED,
            jules_tasks_used=jules_tasks_estimate
        )

        # Register experiment
        self.registry.register(experiment)

        # Post to bus
        self.post_to_bus({
            "correlation_id": correlation_id,
            "from": self.agent_id,
            "to": ["CU", "CC", "GH"],
            "type": "COORDINATION",
            "action": "EXPERIMENT_PROPOSED",
            "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "body": {
                "experiment_id": experiment_id,
                "hypothesis_id": hypothesis_id,
                "title": title,
                "statistical_design": {
                    "n_required": stat_design.n_required,
                    "alpha": stat_design.alpha,
                    "power": stat_design.power
                },
                "jules_estimate": jules_tasks_estimate,
                "capacity_status": capacity_msg
            },
            "idempotency_key": experiment.generate_idempotency_key()
        })

        logger.info(f"Proposed experiment: {experiment_id}")
        return experiment_id

    async def run_experiment(
        self,
        experiment_id: str,
        implementation_directive: str,
        target_agents: List[str] = None
    ) -> Tuple[bool, str]:
        """Run experiment by delegating to specialized agents

        Args:
            experiment_id: Experiment ID
            implementation_directive: Directive for implementation agents
            target_agents: Agents to delegate to (default: ["CU", "CC"])

        Returns:
            (success, message)
        """
        # Get experiment
        experiment = self.registry.get(experiment_id)
        if not experiment:
            return False, f"Experiment {experiment_id} not found"

        if experiment.status != ExperimentStatus.PROPOSED:
            return False, f"Experiment {experiment_id} not in PROPOSED status (current: {experiment.status})"

        # Default target agents
        if target_agents is None:
            target_agents = ["CU", "CC"]

        # Update status
        self.registry.update(
            experiment_id,
            status=ExperimentStatus.RUNNING,
            started_at=datetime.now(timezone.utc)
        )

        # Create feature branch name
        branch_name = f"experiment/{experiment.hypothesis_id.lower()}-{experiment_id.split('-')[-1]}"
        self.registry.update(experiment_id, branch_name=branch_name)

        # Post directive to bus
        self.post_to_bus({
            "correlation_id": experiment.correlation_id,
            "from": self.agent_id,
            "to": target_agents,
            "type": "DIRECTIVE",
            "action": "EXPERIMENT_IMPLEMENT",
            "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "body": {
                "experiment_id": experiment_id,
                "hypothesis_id": experiment.hypothesis_id,
                "branch_name": branch_name,
                "directive": implementation_directive,
                "statistical_requirements": {
                    "n_required": experiment.statistical_design.n_required,
                    "measurements_needed": "Collect baseline and treatment samples for statistical comparison"
                }
            },
            "idempotency_key": experiment.generate_idempotency_key()
        })

        logger.info(f"Started experiment: {experiment_id} on branch {branch_name}")
        return True, f"Experiment {experiment_id} running on {branch_name}"

    async def evaluate_experiment(
        self,
        experiment_id: str,
        baseline_samples: List[float],
        treatment_samples: List[float],
        regression_checks: List[RegressionCheck],
        nnp_components: Dict[str, float]
    ) -> Tuple[ExperimentVerdict, str]:
        """Evaluate experiment with H₀M statistical validation

        Args:
            experiment_id: Experiment ID
            baseline_samples: Baseline measurements (must be ≥150)
            treatment_samples: Treatment measurements (must be ≥150)
            regression_checks: List of regression checks
            nnp_components: NNP score components (value, feasibility, alignment, risk)

        Returns:
            (verdict, reason)
        """
        # Get experiment
        experiment = self.registry.get(experiment_id)
        if not experiment:
            return ExperimentVerdict.OMIT, f"Experiment {experiment_id} not found"

        if experiment.status != ExperimentStatus.RUNNING:
            return ExperimentVerdict.OMIT, f"Experiment {experiment_id} not in RUNNING status"

        # Create H₀M validator
        validator = H0MValidator(
            experiment_id=experiment_id,
            alpha=experiment.statistical_design.alpha,
            power=experiment.statistical_design.power,
            min_effect_size=experiment.statistical_design.effect_size_min
        )

        # Add hypothesis test
        validator.add_hypothesis_test(baseline_samples, treatment_samples)

        # Add fail-fast gates (regression checks)
        for check in regression_checks:
            validator.add_fail_fast_gate(
                metric_name=check.metric_name,
                baseline_value=check.baseline_value,
                treatment_value=check.treatment_value,
                direction=check.direction,
                tolerance=check.tolerance
            )

        # Run validation
        result, reason = validator.validate()

        # Handle validation result
        if result != ValidationResult.PASS:
            # Update experiment
            self.registry.update(
                experiment_id,
                status=ExperimentStatus.FAILED,
                completed_at=datetime.now(timezone.utc),
                verdict=ExperimentVerdict.OMIT,
                failure_reason=reason
            )

            # Post to bus
            self.post_to_bus({
                "correlation_id": experiment.correlation_id,
                "from": self.agent_id,
                "to": ["CU", "CC", "GH"],
                "type": "COORDINATION",
                "action": "EXPERIMENT_FAILED",
                "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "body": {
                    "experiment_id": experiment_id,
                    "verdict": "OMIT",
                    "reason": reason,
                    "validation_result": result.value
                },
                "idempotency_key": experiment.generate_idempotency_key()
            })

            logger.warning(f"Experiment {experiment_id} failed: {reason}")
            return ExperimentVerdict.OMIT, reason

        # Calculate NNP score
        nnp_score = experiment.calculate_nnp_score(
            value=nnp_components.get("value", 0.5),
            feasibility=nnp_components.get("feasibility", 0.5),
            alignment=nnp_components.get("alignment", 0.5),
            risk=nnp_components.get("risk", 2.0)
        )

        # Update statistical measurements
        experiment.statistical_design.baseline_mean = float(sum(baseline_samples) / len(baseline_samples))
        experiment.statistical_design.treatment_mean = float(sum(treatment_samples) / len(treatment_samples))
        experiment.statistical_design.n_baseline = len(baseline_samples)
        experiment.statistical_design.n_treatment = len(treatment_samples)

        # Final validation
        can_keep, validation_msg = experiment.validate()

        if can_keep:
            verdict = ExperimentVerdict.KEEP
            status = ExperimentStatus.COMPLETED
        else:
            verdict = experiment.verdict  # INTEGRATE or OMIT based on NNP
            status = ExperimentStatus.COMPLETED

        # Update experiment
        self.registry.update(
            experiment_id,
            status=status,
            completed_at=datetime.now(timezone.utc),
            verdict=verdict,
            regression_checks=regression_checks
        )

        # Post to bus
        self.post_to_bus({
            "correlation_id": experiment.correlation_id,
            "from": self.agent_id,
            "to": ["CU", "CC", "GH"],
            "type": "COORDINATION",
            "action": "EXPERIMENT_COMPLETED",
            "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "body": {
                "experiment_id": experiment_id,
                "verdict": verdict.value,
                "nnp_score": nnp_score,
                "validation_message": validation_msg,
                "statistical_summary": {
                    "n_total": len(baseline_samples) + len(treatment_samples),
                    "baseline_mean": experiment.statistical_design.baseline_mean,
                    "treatment_mean": experiment.statistical_design.treatment_mean,
                    "p_value": experiment.statistical_design.calculate_p_value(),
                    "effect_size": experiment.statistical_design.calculate_effect_size()
                }
            },
            "idempotency_key": experiment.generate_idempotency_key()
        })

        logger.info(f"Experiment {experiment_id} completed: {verdict.value} (NNP={nnp_score:.3f})")
        return verdict, validation_msg

    def list_active_experiments(self) -> List[ExperimentMetadata]:
        """List active experiments (RUNNING status)

        Returns:
            List of active experiments
        """
        return self.registry.list_by_status(ExperimentStatus.RUNNING)

    def get_capacity_report(self) -> Dict:
        """Get Jules capacity report

        Returns:
            Capacity report
        """
        used_today = self.registry.get_jules_usage_today()
        available = self.jules_daily_limit - used_today
        percent_used = (used_today / self.jules_daily_limit) * 100

        return {
            "date": datetime.now(timezone.utc).date().isoformat(),
            "daily_limit": self.jules_daily_limit,
            "used": used_today,
            "available": available,
            "percent_used": percent_used,
            "status": "critical" if percent_used > 90 else "warning" if percent_used > 80 else "ok"
        }


# Factory function
def create_coordinator(
    registry_path: Optional[Path] = None,
    bus_path: Optional[Path] = None
) -> ScientificCoordinator:
    """Create scientific coordinator instance

    Args:
        registry_path: Optional registry path
        bus_path: Optional bus path

    Returns:
        ScientificCoordinator
    """
    return ScientificCoordinator(
        registry_path=registry_path,
        bus_path=bus_path
    )
