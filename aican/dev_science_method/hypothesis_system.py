"""
Hypothesis System - H0M Framework Integration

Implements the H0M (Hypothesis-Outcome-Measurement) framework for scientific
experimentation with testable hypotheses and measurable success criteria.

States:
1. DRAFT - Initial hypothesis creation
2. PROPOSED - Ready for review
3. APPROVED - Team approved hypothesis
4. TESTING - Experiment in progress
5. VALIDATED - Results meet success criteria
6. INTEGRATED - Deployed to production
7. ARCHIVED - Deprecated hypothesis
"""

from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid


class HypothesisState(str, Enum):
    """Hypothesis lifecycle states"""
    DRAFT = "draft"
    PROPOSED = "proposed"
    APPROVED = "approved"
    TESTING = "testing"
    VALIDATED = "validated"
    INTEGRATED = "integrated"
    ARCHIVED = "archived"


@dataclass
class HypothesisMetric:
    """Single metric within a hypothesis"""
    name: str
    baseline_value: float
    target_value: float
    unit: str = ""
    success_threshold: float = 0.95  # 95% of target
    lower_is_better: bool = True

    def is_successful(self, measured_value: float) -> bool:
        """Check if measured value meets success criteria"""
        if self.lower_is_better:
            # Target is lower than baseline (e.g., latency)
            target_range = self.baseline_value * (1 - self.success_threshold)
            return measured_value <= (self.baseline_value - target_range)
        else:
            # Target is higher than baseline (e.g., throughput)
            target_range = self.baseline_value * (1 - self.success_threshold)
            return measured_value >= (self.baseline_value + target_range)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize metric"""
        return {
            "name": self.name,
            "baseline": self.baseline_value,
            "target": self.target_value,
            "unit": self.unit,
            "success_threshold": self.success_threshold,
            "lower_is_better": self.lower_is_better
        }


@dataclass
class HypothesisResult:
    """Results from hypothesis testing"""
    hypothesis_id: str
    state: HypothesisState
    metric_results: Dict[str, float] = field(default_factory=dict)
    passed: bool = False
    timestamp: datetime = field(default_factory=datetime.now)
    notes: str = ""
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize result"""
        return {
            "hypothesis_id": self.hypothesis_id,
            "state": self.state.value,
            "metrics": self.metric_results,
            "passed": self.passed,
            "timestamp": self.timestamp.isoformat(),
            "notes": self.notes,
            "error": self.error
        }


class HypothesisSystem:
    """
    H0M Framework Implementation

    Hypothesis-Outcome-Measurement system for scientific experimentation.
    Each hypothesis:
    1. States a clear if-then relationship
    2. Defines measurable success criteria
    3. Tracks metrics through experiment
    4. Validates against baseline
    """

    def __init__(
        self,
        name: str,
        description: str = "",
        if_statement: str = "",  # e.g., "If we implement caching"
        then_statement: str = "",  # e.g., "then latency will decrease by 50%"
        success_metrics: Optional[List[HypothesisMetric]] = None,
        created_by: str = "system"
    ):
        """
        Initialize hypothesis

        Args:
            name: Short hypothesis name
            description: Detailed description
            if_statement: The "if" part of hypothesis
            then_statement: The "then" part of hypothesis
            success_metrics: List of metrics to measure
            created_by: Who created this hypothesis
        """
        self.id = str(uuid.uuid4())
        self.name = name
        self.description = description
        self.if_statement = if_statement
        self.then_statement = then_statement
        self.success_metrics = success_metrics or []
        self.created_by = created_by
        self.created_at = datetime.now()
        self.state = HypothesisState.DRAFT

        # Tracking
        self.approver: Optional[str] = None
        self.approved_at: Optional[datetime] = None
        self.tested_at: Optional[datetime] = None
        self.validation_notes: List[str] = []

    def add_metric(self, metric: HypothesisMetric) -> None:
        """Add a metric to track"""
        self.success_metrics.append(metric)

    def validate_hypothesis(self) -> tuple[bool, List[str]]:
        """
        Validate hypothesis is well-formed

        Returns:
            (is_valid, list_of_errors)
        """
        errors = []

        if not self.name or len(self.name) < 3:
            errors.append("Hypothesis name must be at least 3 characters")

        if not self.success_metrics:
            errors.append("At least one success metric must be defined")

        for metric in self.success_metrics:
            if metric.baseline_value == metric.target_value:
                errors.append(f"Metric '{metric.name}': baseline cannot equal target")

        return len(errors) == 0, errors

    def can_transition_to(self, new_state: HypothesisState) -> tuple[bool, str]:
        """
        Check if transition to new state is allowed

        Allowed transitions:
        - DRAFT → PROPOSED
        - PROPOSED → APPROVED or DRAFT
        - APPROVED → TESTING
        - TESTING → VALIDATED or APPROVED
        - VALIDATED → INTEGRATED
        - Any → ARCHIVED
        """
        allowed_transitions = {
            HypothesisState.DRAFT: [HypothesisState.PROPOSED, HypothesisState.ARCHIVED],
            HypothesisState.PROPOSED: [HypothesisState.APPROVED, HypothesisState.DRAFT, HypothesisState.ARCHIVED],
            HypothesisState.APPROVED: [HypothesisState.TESTING, HypothesisState.ARCHIVED],
            HypothesisState.TESTING: [HypothesisState.VALIDATED, HypothesisState.APPROVED, HypothesisState.ARCHIVED],
            HypothesisState.VALIDATED: [HypothesisState.INTEGRATED, HypothesisState.ARCHIVED],
            HypothesisState.INTEGRATED: [HypothesisState.ARCHIVED],
            HypothesisState.ARCHIVED: []
        }

        allowed = allowed_transitions.get(self.state, [])
        can_transition = new_state in allowed

        message = f"Can transition from {self.state.value} to {new_state.value}"
        if not can_transition:
            message = f"Cannot transition from {self.state.value} to {new_state.value}"

        return can_transition, message

    def transition_to(self, new_state: HypothesisState, actor: str = "system") -> bool:
        """
        Attempt state transition

        Returns:
            True if successful
        """
        can_transition, message = self.can_transition_to(new_state)

        if not can_transition:
            self.validation_notes.append(f"[{actor}] Transition blocked: {message}")
            return False

        self.state = new_state
        self.validation_notes.append(f"[{actor}] Transitioned to {new_state.value}")

        if new_state == HypothesisState.APPROVED:
            self.approver = actor
            self.approved_at = datetime.now()

        if new_state == HypothesisState.TESTING:
            self.tested_at = datetime.now()

        return True

    def propose(self) -> bool:
        """Transition from DRAFT to PROPOSED"""
        return self.transition_to(HypothesisState.PROPOSED)

    def approve(self, approver: str = "lead") -> bool:
        """Transition from PROPOSED to APPROVED"""
        result = self.transition_to(HypothesisState.APPROVED, approver)
        return result

    def start_testing(self) -> bool:
        """Transition to TESTING"""
        return self.transition_to(HypothesisState.TESTING)

    def record_validation(self, metric_results: Dict[str, float], notes: str = "") -> HypothesisResult:
        """
        Record test results and validate against success criteria

        Args:
            metric_results: Dict of metric_name -> measured_value
            notes: Optional notes about the experiment

        Returns:
            HypothesisResult object
        """
        result = HypothesisResult(
            hypothesis_id=self.id,
            state=self.state,
            metric_results=metric_results,
            notes=notes
        )

        # Check each metric against success criteria
        all_metrics_passed = True
        for metric in self.success_metrics:
            if metric.name in metric_results:
                measured = metric_results[metric.name]
                passed = metric.is_successful(measured)

                if not passed:
                    all_metrics_passed = False
                    result.notes += f"\n❌ {metric.name}: {measured}{metric.unit} (target: {metric.target_value}{metric.unit})"
                else:
                    result.notes += f"\n✅ {metric.name}: {measured}{metric.unit} (target: {metric.target_value}{metric.unit})"
            else:
                all_metrics_passed = False
                result.notes += f"\n⚠️ {metric.name}: not measured"

        result.passed = all_metrics_passed

        if result.passed:
            self.transition_to(HypothesisState.VALIDATED)
        else:
            self.validation_notes.append("Validation failed - metrics did not meet success criteria")

        return result

    def archive(self) -> bool:
        """Archive this hypothesis"""
        return self.transition_to(HypothesisState.ARCHIVED)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize hypothesis"""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "if_statement": self.if_statement,
            "then_statement": self.then_statement,
            "state": self.state.value,
            "metrics": [m.to_dict() for m in self.success_metrics],
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat(),
            "approver": self.approver,
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "tested_at": self.tested_at.isoformat() if self.tested_at else None,
            "validation_notes": self.validation_notes
        }
