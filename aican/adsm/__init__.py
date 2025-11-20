"""
AiCan Dev Scientific Method (ADSM) Framework

Rapid, AI-speed experimentation with zero regression through
hypothesis-driven development and statistical validation.

Inspired by:
- Google Kubeflow (reproducible ML pipelines)
- AWS SageMaker (deployment guardrails)
- Meta/Statsig (statistical rigor in experimentation)

Usage:
    from aican.adsm.evals.harness import run_all_experiments
    result = run_all_experiments()

CLI:
    python -m aican.adsm.run
"""

__version__ = "1.0.0"
__author__ = "AiCan Platform Team"

from aican.adsm.statistical_evaluator import (
    StatisticalEvaluator,
    MetricResult,
    EvaluationArtifact
)

from aican.adsm.evals.harness import (
    ExperimentResult,
    run_all_experiments,
    run_single_experiment
)

__all__ = [
    "StatisticalEvaluator",
    "MetricResult",
    "EvaluationArtifact",
    "ExperimentResult",
    "run_all_experiments",
    "run_single_experiment"
]
