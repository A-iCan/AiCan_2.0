"""Experimentation framework for AiCan Dev Scientific Method.

Supports rapid hypothesis testing with guardrails and zero regression.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class HypothesisPhase(Enum):
    """Phase of hypothesis in the AiDSM lifecycle."""
    GENERATION = "generation"  # Generate hypotheses
    TESTING = "testing"  # Test hypotheses
    VALIDATION = "validation"  # Validate results
    SYNTHESIS = "synthesis"  # Synthesize learnings
    PRODUCTIONIZATION = "productionization"  # Deploy if validated
    REVIEW = "review"  # Post-deployment review


@dataclass
class Hypothesis:
    """Single hypothesis in experimentation framework."""
    hypothesis_id: str
    description: str
    phase: HypothesisPhase = HypothesisPhase.GENERATION
    metrics: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ExperimentResult:
    """Result of running a hypothesis experiment."""
    hypothesis_id: str
    success: bool
    nnp_score: float  # Net New Positive score
    findings: str
    next_action: str
    timestamp: datetime = field(default_factory=datetime.utcnow)


class ExperimentationEngine:
    """Engine for running rapid hypothesis tests with guardrails."""

    def __init__(self):
        """Initialize experimentation engine."""
        self.hypotheses: Dict[str, Hypothesis] = {}
        self.results: Dict[str, ExperimentResult] = {}

    def create_hypothesis(
        self,
        hypothesis_id: str,
        description: str,
        metrics: Optional[List[str]] = None
    ) -> Hypothesis:
        """Create new hypothesis for testing.

        Args:
            hypothesis_id: Unique hypothesis identifier
            description: Hypothesis description
            metrics: Metrics to measure

        Returns:
            Created hypothesis
        """
        hypothesis = Hypothesis(
            hypothesis_id=hypothesis_id,
            description=description,
            metrics=metrics or []
        )
        self.hypotheses[hypothesis_id] = hypothesis
        return hypothesis

    def record_result(
        self,
        hypothesis_id: str,
        success: bool,
        nnp_score: float,
        findings: str,
        next_action: str
    ) -> ExperimentResult:
        """Record result of hypothesis test.

        Args:
            hypothesis_id: Hypothesis ID
            success: Whether hypothesis was supported
            nnp_score: Net New Positive score (0-1)
            findings: Key findings
            next_action: Recommended next action

        Returns:
            Recorded result
        """
        result = ExperimentResult(
            hypothesis_id=hypothesis_id,
            success=success,
            nnp_score=nnp_score,
            findings=findings,
            next_action=next_action
        )
        self.results[hypothesis_id] = result
        return result

    def get_hypothesis(self, hypothesis_id: str) -> Optional[Hypothesis]:
        """Get hypothesis by ID.

        Args:
            hypothesis_id: Hypothesis ID

        Returns:
            Hypothesis or None if not found
        """
        return self.hypotheses.get(hypothesis_id)

    def get_result(self, hypothesis_id: str) -> Optional[ExperimentResult]:
        """Get result of hypothesis test.

        Args:
            hypothesis_id: Hypothesis ID

        Returns:
            ExperimentResult or None if not found
        """
        return self.results.get(hypothesis_id)
