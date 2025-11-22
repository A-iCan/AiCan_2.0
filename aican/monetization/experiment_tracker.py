"""Experiment tracking and management module.

Tracks experiments, hypothesis testing, and measurements following H0M framework.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class ExperimentType(Enum):
    """Type of experiment being conducted."""
    A_B_TEST = "a_b_test"
    MULTIVARIATE = "multivariate"
    SEQUENTIAL = "sequential"
    OBSERVATIONAL = "observational"
    QUASI_EXPERIMENTAL = "quasi_experimental"


class ExperimentStatus(Enum):
    """Status of an experiment."""
    PLANNING = "planning"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class HypothesisStatus(Enum):
    """Status of a hypothesis."""
    PENDING = "pending"
    TESTING = "testing"
    VALIDATED = "validated"
    REJECTED = "rejected"


@dataclass
class Hypothesis:
    """Represents a hypothesis in H0M framework."""
    hypothesis_id: str
    statement: str
    expected_outcome: str
    success_criteria: List[str]
    status: HypothesisStatus = HypothesisStatus.PENDING
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Measurement:
    """Single measurement in an experiment."""
    timestamp: datetime
    metric_name: str
    value: float
    unit: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExperimentResult:
    """Result of an experiment."""
    hypothesis_id: str
    measurements: List[Measurement] = field(default_factory=list)
    baseline_value: Optional[float] = None
    achieved_value: Optional[float] = None
    improvement_percent: Optional[float] = None
    statistical_significance: Optional[bool] = None
    p_value: Optional[float] = None
    notes: str = ""


class ExperimentTracker:
    """Tracks experiments and measurements."""

    def __init__(self):
        """Initialize experiment tracker."""
        self.experiments: Dict[str, Dict[str, Any]] = {}
        self.hypotheses: Dict[str, Hypothesis] = {}
        self.results: Dict[str, ExperimentResult] = {}

    def create_hypothesis(
        self,
        hypothesis_id: str,
        statement: str,
        expected_outcome: str,
        success_criteria: List[str]
    ) -> Hypothesis:
        """Create a new hypothesis.

        Args:
            hypothesis_id: Unique identifier
            statement: Hypothesis statement
            expected_outcome: Expected outcome
            success_criteria: Success criteria list

        Returns:
            Created hypothesis
        """
        hypothesis = Hypothesis(
            hypothesis_id=hypothesis_id,
            statement=statement,
            expected_outcome=expected_outcome,
            success_criteria=success_criteria
        )
        self.hypotheses[hypothesis_id] = hypothesis
        return hypothesis

    def start_experiment(
        self,
        experiment_id: str,
        hypothesis_id: str,
        description: str = ""
    ) -> Dict[str, Any]:
        """Start a new experiment.

        Args:
            experiment_id: Unique experiment identifier
            hypothesis_id: Associated hypothesis ID
            description: Experiment description

        Returns:
            Experiment metadata
        """
        self.experiments[experiment_id] = {
            "id": experiment_id,
            "hypothesis_id": hypothesis_id,
            "description": description,
            "status": ExperimentStatus.ACTIVE.value,
            "created_at": datetime.utcnow().isoformat(),
            "measurements": []
        }

        # Update hypothesis status
        if hypothesis_id in self.hypotheses:
            self.hypotheses[hypothesis_id].status = HypothesisStatus.TESTING

        return self.experiments[experiment_id]

    def record_measurement(
        self,
        experiment_id: str,
        metric_name: str,
        value: float,
        unit: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Measurement:
        """Record a measurement for an experiment.

        Args:
            experiment_id: Experiment identifier
            metric_name: Name of metric
            value: Measured value
            unit: Unit of measurement
            metadata: Additional metadata

        Returns:
            Recorded measurement
        """
        measurement = Measurement(
            timestamp=datetime.utcnow(),
            metric_name=metric_name,
            value=value,
            unit=unit,
            metadata=metadata or {}
        )

        if experiment_id in self.experiments:
            self.experiments[experiment_id]["measurements"].append({
                "timestamp": measurement.timestamp.isoformat(),
                "metric_name": metric_name,
                "value": value,
                "unit": unit,
                "metadata": metadata or {}
            })

        return measurement

    def complete_experiment(
        self,
        experiment_id: str,
        result: ExperimentResult
    ) -> Dict[str, Any]:
        """Complete an experiment and store results.

        Args:
            experiment_id: Experiment identifier
            result: Experiment result

        Returns:
            Stored result
        """
        if experiment_id in self.experiments:
            self.experiments[experiment_id]["status"] = ExperimentStatus.COMPLETED.value

        self.results[experiment_id] = result

        # Update hypothesis if validated
        if result.hypothesis_id in self.hypotheses:
            if result.statistical_significance:
                self.hypotheses[result.hypothesis_id].status = HypothesisStatus.VALIDATED
            else:
                self.hypotheses[result.hypothesis_id].status = HypothesisStatus.REJECTED

        return {
            "experiment_id": experiment_id,
            "hypothesis_id": result.hypothesis_id,
            "status": "completed",
            "improvement_percent": result.improvement_percent,
            "p_value": result.p_value
        }

    def get_experiment(self, experiment_id: str) -> Optional[Dict[str, Any]]:
        """Get experiment details.

        Args:
            experiment_id: Experiment identifier

        Returns:
            Experiment details or None
        """
        return self.experiments.get(experiment_id)

    def get_result(self, experiment_id: str) -> Optional[ExperimentResult]:
        """Get experiment result.

        Args:
            experiment_id: Experiment identifier

        Returns:
            Experiment result or None
        """
        return self.results.get(experiment_id)

    def list_experiments(self) -> List[Dict[str, Any]]:
        """List all experiments.

        Returns:
            List of experiment summaries
        """
        return list(self.experiments.values())

    def list_hypotheses(self) -> List[Hypothesis]:
        """List all hypotheses.

        Returns:
            List of hypotheses
        """
        return list(self.hypotheses.values())
