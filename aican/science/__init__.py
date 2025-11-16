"""
AiCan Dev Scientific Method Framework

Enables AI-speed experimentation with zero-regression guardrails.
Think neural network training: generate hypotheses, test rapidly, keep what works, prune what doesn't.

Core Components:
- KASD: Know → Assess → Strategize → Delegate workflow
- H0M: Hypothesis → Outcome → Measurement validation (p < 0.05)
- KIO: Keep / Integrate / Omit decisions based on NNP scores
- Guardrails: Automatic regression detection and rollback

Usage:
    >>> from aican.science import ScientificMethod, Experiment
    >>>
    >>> method = ScientificMethod()
    >>> experiment = Experiment(
    ...     hypothesis="CG research blueprints reduce P2 by 30%",
    ...     primary_metrics=["time_to_insight"],
    ...     guardrail_metrics=["bus_health", "user_satisfaction"]
    ... )
    >>> method.run_experiment(experiment)
"""

from aican.science.framework import ScientificMethod, KASDWorkflow
from aican.science.experiments import Experiment, ExperimentStatus, ExperimentManager
from aican.science.guardrails import GuardrailSystem, GuardrailViolation
from aican.science.measurements import H0MMeasurement, StatisticalValidator
from aican.science.decisions import KIODecision, NNPCalculator, DecisionEngine

__all__ = [
    "ScientificMethod",
    "KASDWorkflow",
    "Experiment",
    "ExperimentStatus",
    "ExperimentManager",
    "GuardrailSystem",
    "GuardrailViolation",
    "H0MMeasurement",
    "StatisticalValidator",
    "KIODecision",
    "NNPCalculator",
    "DecisionEngine",
]

__version__ = "1.0.0"
