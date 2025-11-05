"""
AiCan Dev Scientific Method Framework

Rapid experimentation with AI-speed iteration and zero-regression guardrails.

Example:
    from scientific_method.framework import IterationOrchestrator

    orchestrator = IterationOrchestrator(
        max_iterations=10,
        hypotheses_per_iteration=50,
        simulations_per_hypothesis=10000
    )

    results = orchestrator.run_all()
"""

from .framework import (
    HypothesisType,
    Hypothesis,
    TestResult,
    HypothesisGenerator,
    MonteCarloSimulator,
    StatisticalValidator,
    BayesianOptimizer,
    FeatureImportance,
    MultiArmedBandit,
    EdgeCasePredictor,
    EdgeCasePrediction,
    IterationOrchestrator,
)

__all__ = [
    "HypothesisType",
    "Hypothesis",
    "TestResult",
    "HypothesisGenerator",
    "MonteCarloSimulator",
    "StatisticalValidator",
    "BayesianOptimizer",
    "FeatureImportance",
    "MultiArmedBandit",
    "EdgeCasePredictor",
    "EdgeCasePrediction",
    "IterationOrchestrator",
]

__version__ = "1.0.0"
__author__ = "AiCan Development"
__description__ = "Scientific Method Framework for rapid strategy optimization"
