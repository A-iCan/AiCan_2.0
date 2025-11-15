"""
Core ADSM (AiCan Dev Scientific Method) Framework

Implements hypothesis-driven experimentation with:
1. Rapid iteration (AI-speed)
2. Statistical validation
3. Zero-regression guardrails
4. Neural network parallel testing (NNP)

Based on best practices from:
- Google's Exp-Platform (A/B testing at scale)
- Meta's AI experimentation (Ax + BoTorch)
- AWS's feature flags and gradual deployments
- Microsoft's hypothesis-driven development
- Netflix's controlled experiments
"""

import asyncio
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Union

from .config import ADSM_CONFIG
from .guardrails import GuardrailFramework, GuardrailResult
from .metrics import MetricsCollector, Metric, MetricType
from .statistical_validation import StatisticalValidator, ValidationResult


class ExperimentStatus(str, Enum):
    """Experiment lifecycle status."""

    PENDING = "PENDING"  # Not started
    RUNNING = "RUNNING"  # In progress
    COMPLETED = "COMPLETED"  # Finished successfully
    FAILED = "FAILED"  # Encountered errors
    BLOCKED = "BLOCKED"  # Blocked by guardrails
    CANCELLED = "CANCELLED"  # Manually cancelled


@dataclass
class Hypothesis:
    """
    Scientific hypothesis for an experiment.

    Follows the format:
    "If [CHANGE], then [OUTCOME], because [MECHANISM]"

    Examples:
    - "If we switch from GPT-4 to Claude Sonnet, then latency will decrease by 20%,
       because Claude has faster inference time"
    - "If we add Redis caching, then API response time will improve by 50%,
       because we avoid repeated database queries"
    """

    change: str  # What we're changing
    expected_outcome: str  # What we expect to happen
    mechanism: str  # Why we expect it to happen
    target_metric: str  # Primary metric to measure
    target_delta: float  # Expected change (e.g., 0.20 for 20% improvement)
    direction: str = "increase"  # increase | decrease

    def to_statement(self) -> str:
        """Convert to natural language hypothesis statement."""
        return f"If {self.change}, then {self.expected_outcome}, because {self.mechanism}"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "change": self.change,
            "expected_outcome": self.expected_outcome,
            "mechanism": self.mechanism,
            "target_metric": self.target_metric,
            "target_delta": self.target_delta,
            "direction": self.direction,
            "statement": self.to_statement(),
        }


@dataclass
class ExperimentResult:
    """
    Result of an experiment execution.

    Contains:
    - Metrics collected during experiment
    - Statistical validation results
    - Guardrail check results
    - Decision (accept/reject/needs_more_data)
    """

    experiment_id: str
    status: ExperimentStatus
    hypothesis: Hypothesis
    metrics: Dict[str, Any]
    statistical_validation: Optional[ValidationResult]
    guardrail_results: List[GuardrailResult]
    decision: str  # accept | reject | needs_more_data
    confidence: float  # 0.0 to 1.0
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    notes: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary for logging."""
        return {
            "experiment_id": self.experiment_id,
            "status": self.status.value if isinstance(self.status, ExperimentStatus) else self.status,
            "hypothesis": self.hypothesis.to_dict(),
            "metrics": self.metrics,
            "statistical_validation": (
                self.statistical_validation.to_dict()
                if self.statistical_validation
                else None
            ),
            "guardrail_results": [gr.to_dict() for gr in self.guardrail_results],
            "decision": self.decision,
            "confidence": self.confidence,
            "timestamp": self.timestamp,
            "notes": self.notes,
        }

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), separators=(",", ":"))


class Experiment:
    """
    Base class for hypothesis-driven experiments.

    Usage:
    ```python
    experiment = Experiment(
        experiment_id="exp-001",
        hypothesis=Hypothesis(
            change="Switch LLM from GPT-4 to Claude Sonnet",
            expected_outcome="Latency decreases by 20%",
            mechanism="Claude has faster inference",
            target_metric="p95_latency_ms",
            target_delta=0.20,
            direction="decrease"
        )
    )

    # Add guardrails
    experiment.add_guardrail(lambda: check_no_errors())

    # Add control and treatment functions
    result = await experiment.run(
        control_fn=run_with_gpt4,
        treatment_fn=run_with_claude,
        n_samples=100
    )

    if result.decision == "accept":
        print("Hypothesis validated! Deploy treatment.")
    ```
    """

    def __init__(
        self,
        experiment_id: str,
        hypothesis: Hypothesis,
        config: Optional["ADSMConfig"] = None,
    ):
        """
        Initialize experiment.

        Args:
            experiment_id: Unique identifier for experiment
            hypothesis: Scientific hypothesis to test
            config: Optional configuration (uses global if not provided)
        """
        self.experiment_id = experiment_id
        self.hypothesis = hypothesis
        self.config = config or ADSM_CONFIG

        self.status = ExperimentStatus.PENDING
        self.guardrail_framework = GuardrailFramework(config=self.config)
        self.statistical_validator = StatisticalValidator(config=self.config)
        self.metrics_collector = MetricsCollector(config=self.config)

        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None

    def add_guardrail(self, check_fn: Callable[[], bool], name: str = ""):
        """
        Add a guardrail check.

        Args:
            check_fn: Function that returns True if guardrail passes
            name: Optional name for the guardrail
        """
        self.guardrail_framework.add_guardrail(check_fn, name or f"guardrail_{len(self.guardrail_framework.guardrails)}")

    async def run(
        self,
        control_fn: Callable[[], Any],
        treatment_fn: Callable[[], Any],
        n_samples: int = 30,
    ) -> ExperimentResult:
        """
        Run the experiment with control and treatment.

        Follows the pattern:
        1. PREFLIGHT: Run guardrails
        2. COLLECT: Run control and treatment, collect metrics
        3. VALIDATE: Statistical validation
        4. DECIDE: Accept/reject/needs_more_data

        Args:
            control_fn: Function for control (baseline)
            treatment_fn: Function for treatment (new approach)
            n_samples: Number of samples to collect (default 30 for CLT)

        Returns:
            ExperimentResult with decision
        """
        self.status = ExperimentStatus.RUNNING
        self.start_time = datetime.now(timezone.utc)

        try:
            # PHASE 1: PREFLIGHT - Run guardrails
            guardrail_results = await self.guardrail_framework.run_all()
            if not all(gr.passed for gr in guardrail_results):
                self.status = ExperimentStatus.BLOCKED
                return ExperimentResult(
                    experiment_id=self.experiment_id,
                    status=self.status,
                    hypothesis=self.hypothesis,
                    metrics={},
                    statistical_validation=None,
                    guardrail_results=guardrail_results,
                    decision="reject",
                    confidence=1.0,
                    notes="Blocked by guardrails",
                )

            # PHASE 2: COLLECT - Run control and treatment
            control_metrics = []
            treatment_metrics = []

            for i in range(n_samples):
                # Run control
                control_start = datetime.now(timezone.utc)
                control_result = await asyncio.to_thread(control_fn)
                control_duration = (datetime.now(timezone.utc) - control_start).total_seconds()

                control_metric_value = self._extract_metric(
                    control_result, self.hypothesis.target_metric
                )
                control_metrics.append(control_metric_value)

                # Record metric
                self.metrics_collector.record(
                    Metric(
                        name=f"{self.hypothesis.target_metric}_control",
                        value=control_metric_value,
                        metric_type=MetricType.GAUGE,
                        timestamp=datetime.now(timezone.utc).isoformat(),
                        tags={
                            "experiment_id": self.experiment_id,
                            "variant": "control",
                            "sample_index": i,
                        },
                    )
                )

                # Run treatment
                treatment_start = datetime.now(timezone.utc)
                treatment_result = await asyncio.to_thread(treatment_fn)
                treatment_duration = (datetime.now(timezone.utc) - treatment_start).total_seconds()

                treatment_metric_value = self._extract_metric(
                    treatment_result, self.hypothesis.target_metric
                )
                treatment_metrics.append(treatment_metric_value)

                # Record metric
                self.metrics_collector.record(
                    Metric(
                        name=f"{self.hypothesis.target_metric}_treatment",
                        value=treatment_metric_value,
                        metric_type=MetricType.GAUGE,
                        timestamp=datetime.now(timezone.utc).isoformat(),
                        tags={
                            "experiment_id": self.experiment_id,
                            "variant": "treatment",
                            "sample_index": i,
                        },
                    )
                )

            # PHASE 3: VALIDATE - Statistical validation
            validation_result = await self.statistical_validator.validate(
                control_samples=control_metrics,
                treatment_samples=treatment_metrics,
                expected_direction=self.hypothesis.direction,
                minimum_effect_size=self.hypothesis.target_delta,
            )

            # PHASE 4: DECIDE
            decision, confidence = self._make_decision(validation_result)

            self.status = ExperimentStatus.COMPLETED
            self.end_time = datetime.now(timezone.utc)

            result = ExperimentResult(
                experiment_id=self.experiment_id,
                status=self.status,
                hypothesis=self.hypothesis,
                metrics={
                    "control_mean": validation_result.control_mean,
                    "treatment_mean": validation_result.treatment_mean,
                    "effect_size": validation_result.effect_size,
                    "p_value": validation_result.p_value,
                    "n_samples": n_samples,
                },
                statistical_validation=validation_result,
                guardrail_results=guardrail_results,
                decision=decision,
                confidence=confidence,
            )

            # Log result
            await self._log_result(result)

            return result

        except Exception as e:
            self.status = ExperimentStatus.FAILED
            self.end_time = datetime.now(timezone.utc)

            return ExperimentResult(
                experiment_id=self.experiment_id,
                status=self.status,
                hypothesis=self.hypothesis,
                metrics={},
                statistical_validation=None,
                guardrail_results=[],
                decision="reject",
                confidence=0.0,
                notes=f"Experiment failed: {str(e)}",
            )

    def _extract_metric(self, result: Any, metric_name: str) -> float:
        """Extract metric value from result."""
        if isinstance(result, dict) and metric_name in result:
            return float(result[metric_name])
        elif hasattr(result, metric_name):
            return float(getattr(result, metric_name))
        elif isinstance(result, (int, float)):
            return float(result)
        else:
            raise ValueError(
                f"Cannot extract metric '{metric_name}' from result of type {type(result)}"
            )

    def _make_decision(
        self, validation: ValidationResult
    ) -> tuple[str, float]:
        """
        Make decision based on validation result.

        Decision logic (following industry best practices):
        1. If p_value < 0.05 AND effect_size >= target_delta: ACCEPT
        2. If p_value < 0.05 AND effect_size < target_delta: NEEDS_MORE_DATA
        3. If p_value >= 0.05: REJECT

        Returns:
            (decision, confidence) tuple
        """
        if validation.is_significant:
            if abs(validation.effect_size) >= abs(self.hypothesis.target_delta):
                # Statistically significant AND meets target
                return ("accept", 1.0 - validation.p_value)
            else:
                # Statistically significant BUT doesn't meet target
                return ("needs_more_data", 0.5)
        else:
            # Not statistically significant
            return ("reject", validation.p_value)

    async def _log_result(self, result: ExperimentResult):
        """Log experiment result to JSONL file."""
        log_path = self.config.experiment_log_path
        log_path.parent.mkdir(parents=True, exist_ok=True)

        with open(log_path, "a") as f:
            f.write(result.to_json() + "\n")
