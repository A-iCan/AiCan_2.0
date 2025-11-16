"""
AiCan Dev Scientific Method - H0M + KIO Framework

This module implements the scientific method for AI development:
1. H0M: Hypothesis-Outcome-Measurement
2. KIO: Keep/Integrate/Omit decisions
3. NNP: Net New Positive scoring

Design Principles:
- Evidence-based decisions (not status files)
- Measurable outcomes (n ≥ 30 for statistical claims)
- Clear thresholds (KEEP ≥0.70, INTEGRATE 0.40-0.69, OMIT <0.40)
- Idempotent registry updates
"""

from dataclasses import dataclass, asdict
from enum import Enum
from typing import Any, Dict, Optional, List, Literal
import json
import os
from pathlib import Path


class Decision(str, Enum):
    """KIO decision outcomes."""
    KEEP = "KEEP"
    INTEGRATE = "INTEGRATE"
    OMIT = "OMIT"


@dataclass
class MetricsSnapshot:
    """Before/after metrics for an experiment."""
    before: Dict[str, Any]
    after: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MetricsSnapshot':
        """Create from dictionary."""
        return cls(
            before=data.get("before", {}),
            after=data.get("after", {})
        )


@dataclass
class ExperimentResult:
    """
    Complete experiment record following H0M pattern.

    Required Fields:
        experiment_id: Unique identifier (e.g., "H1-E1")
        hypothesis: Statement to test
        owner: Agent responsible (e.g., "CG")
        scope: Area of impact (e.g., "DevAge/DevApp/bus")

    Measurement Fields:
        metrics: Before/after measurements
        n: Number of trials (≥30 for statistical claims)
        p_value: Statistical significance (≤0.05 for acceptance)

    Decision Fields:
        risk: Risk level (low/medium/high)
        decision: KIO outcome (KEEP/INTEGRATE/OMIT)
        result: Hypothesis outcome (accepted/rejected/inconclusive)
        notes: Additional context
    """
    experiment_id: str
    hypothesis: str
    owner: str
    scope: str
    metrics: MetricsSnapshot
    n: int
    risk: Literal["low", "medium", "high"]
    decision: Decision
    result: Literal["accepted", "rejected", "inconclusive"]
    notes: str
    p_value: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        data = asdict(self)
        # Convert Decision enum to string
        data["decision"] = self.decision.value if isinstance(self.decision, Decision) else self.decision
        # Handle MetricsSnapshot
        if isinstance(self.metrics, MetricsSnapshot):
            data["metrics"] = self.metrics.to_dict()
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ExperimentResult':
        """Create from dictionary."""
        # Convert decision string to enum
        if "decision" in data and isinstance(data["decision"], str):
            data["decision"] = Decision(data["decision"])
        # Convert metrics dict to MetricsSnapshot
        if "metrics" in data and isinstance(data["metrics"], dict):
            data["metrics"] = MetricsSnapshot.from_dict(data["metrics"])
        return cls(**data)


def compute_decision(
    utility: float,
    implementation: float,
    maintainability: float,
    standards: float,
    risk: float,
) -> Decision:
    """
    Compute KIO decision using NNP (Net New Positive) scoring.

    NNP Formula: (U + I + M + S) / 4 (arithmetic mean)
    Where:
        U = Utility (0-1)
        I = Implementation quality (0-1)
        M = Maintainability (0-1)
        S = Standards compliance (0-1)

    Thresholds:
        KEEP: NNP ≥ 0.70 AND risk ≤ 0.5
        INTEGRATE: NNP ≥ 0.40
        OMIT: NNP < 0.40

    Args:
        utility: Value delivered (0.0-1.0)
        implementation: Implementation quality (0.0-1.0)
        maintainability: Long-term maintainability (0.0-1.0)
        standards: Standards compliance (0.0-1.0)
        risk: Risk level (0.0-1.0, where 0=no risk, 1=critical risk)

    Returns:
        Decision: KEEP, INTEGRATE, or OMIT

    Example:
        >>> compute_decision(0.9, 0.8, 0.9, 1.0, 0.2)
        <Decision.KEEP: 'KEEP'>
    """
    # Validate inputs
    for value, name in [(utility, "utility"), (implementation, "implementation"),
                        (maintainability, "maintainability"), (standards, "standards"),
                        (risk, "risk")]:
        if not 0.0 <= value <= 1.0:
            raise ValueError(f"{name} must be between 0.0 and 1.0, got {value}")

    # Calculate NNP as arithmetic mean
    nnp = (utility + implementation + maintainability + standards) / 4.0

    # Apply thresholds with risk consideration
    if nnp >= 0.70 and risk <= 0.5:
        return Decision.KEEP
    elif nnp >= 0.40:
        return Decision.INTEGRATE
    else:
        return Decision.OMIT


def load_experiment_registry(registry_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Load the experiment registry from JSON file.

    Args:
        registry_path: Path to registry.json (default: experiments/registry.json)

    Returns:
        Dictionary with schema and experiments list

    Raises:
        FileNotFoundError: If registry file doesn't exist
        json.JSONDecodeError: If registry is invalid JSON
    """
    if registry_path is None:
        # Default to experiments/registry.json relative to project root
        project_root = Path(__file__).parent.parent.parent
        registry_path = str(project_root / "experiments" / "registry.json")

    if not os.path.exists(registry_path):
        raise FileNotFoundError(f"Registry not found: {registry_path}")

    with open(registry_path, "r") as f:
        registry = json.load(f)

    # Validate schema
    if registry.get("schema") != "aican.experiments.v1":
        raise ValueError(f"Invalid registry schema: {registry.get('schema')}")

    return registry


def record_experiment_result(
    result: ExperimentResult,
    registry_path: Optional[str] = None
) -> None:
    """
    Record or update an experiment result in the registry.

    This function is idempotent: if an experiment with the same ID exists,
    it will be updated; otherwise, a new experiment will be added.

    Args:
        result: ExperimentResult to record
        registry_path: Path to registry.json (default: experiments/registry.json)

    Raises:
        FileNotFoundError: If registry file doesn't exist
        ValueError: If registry schema is invalid

    Example:
        >>> result = ExperimentResult(
        ...     experiment_id="H1-E1",
        ...     hypothesis="CG orchestrator handles DIRECTIVE→STATUS",
        ...     owner="CG",
        ...     scope="DevAge/DevApp/bus",
        ...     metrics=MetricsSnapshot(
        ...         before={"cg_directive_latency_ms": None},
        ...         after={"cg_directive_latency_ms": 350}
        ...     ),
        ...     n=30,
        ...     p_value=0.03,
        ...     risk="low",
        ...     decision=Decision.KEEP,
        ...     result="accepted",
        ...     notes="0 regressions in automated tests"
        ... )
        >>> record_experiment_result(result)
    """
    if registry_path is None:
        project_root = Path(__file__).parent.parent.parent
        registry_path = str(project_root / "experiments" / "registry.json")

    # Load existing registry
    registry = load_experiment_registry(registry_path)

    # Convert result to dict
    result_dict = result.to_dict()

    # Find and update or append
    experiments: List[Dict[str, Any]] = registry.get("experiments", [])
    updated = False

    for i, exp in enumerate(experiments):
        if exp.get("id") == result.experiment_id or exp.get("experiment_id") == result.experiment_id:
            # Update existing experiment (idempotent)
            experiments[i] = result_dict
            updated = True
            break

    if not updated:
        # Add new experiment
        experiments.append(result_dict)

    registry["experiments"] = experiments

    # Write back to file
    with open(registry_path, "w") as f:
        json.dump(registry, f, indent=2)


# Example usage
if __name__ == "__main__":
    # Example: Compute decision for a high-quality, low-risk feature
    decision = compute_decision(
        utility=0.9,
        implementation=0.85,
        maintainability=0.9,
        standards=1.0,
        risk=0.2
    )
    print(f"Decision: {decision.value}")

    # Example: Record an experiment
    result = ExperimentResult(
        experiment_id="H1-E1",
        hypothesis="H1: CG orchestrator can process DIRECTIVE → STATUS with 0 regression",
        owner="CG",
        scope="DevAge/DevApp/bus",
        metrics=MetricsSnapshot(
            before={
                "cg_directive_latency_ms": None,
                "cg_status_errors": None
            },
            after={
                "cg_directive_latency_ms": 350,
                "cg_status_errors": 0
            }
        ),
        n=30,
        p_value=0.03,
        risk="low",
        decision=Decision.KEEP,
        result="accepted",
        notes="Automated tests and dry-run dispatches only; no regressions."
    )

    print("\nExperiment Result:")
    print(json.dumps(result.to_dict(), indent=2))
