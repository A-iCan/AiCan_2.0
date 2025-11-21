"""
AiCan Scientific Method Core Module

This package provides the foundational primitives for hypothesis-driven development
with zero regression guarantees. It enables rapid experimentation while maintaining
strict quality gates.

Industry patterns applied:
- Meta Gatekeeper: Feature flags + metrics-driven decisions
- AWS SageMaker: Experiment tracking with versioning
- Salesforce Agentforce: Guardrails as operational boundaries
- Azure MLOps: Statistical validation (n ≥ 30, p < 0.05)
"""

from aican.science.dev_method import (
    Hypothesis,
    MetricSpec,
    MetricObservation,
    ExperimentResult,
    evaluate_experiment,
)

__all__ = [
    "Hypothesis",
    "MetricSpec",
    "MetricObservation",
    "ExperimentResult",
    "evaluate_experiment",
]
