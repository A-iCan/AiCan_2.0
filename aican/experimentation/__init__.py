"""
AiCan Experimentation Framework

Implements the [A]iCan Dev Scientific Method:
- H0M: Hypothesis-Outcome-Measurement
- KIO: Keep/Integrate/Omit decisions
- NNP: Net New Positive scoring
"""

from .scientific_method import (
    Decision,
    MetricsSnapshot,
    ExperimentResult,
    compute_decision,
    record_experiment_result,
    load_experiment_registry,
)

__all__ = [
    "Decision",
    "MetricsSnapshot",
    "ExperimentResult",
    "compute_decision",
    "record_experiment_result",
    "load_experiment_registry",
]
