"""
[A]iCan Dev Scientific Method Framework

A minimal but powerful framework for hypothesis-driven development with guardrails.

Core modules:
- hypothesis: Data structures for hypotheses, metrics, and experiment results
- registry: Global hypothesis registry (H61/H62/H63, etc.)
- logger: Structured JSONL logging for experiment runs
- runner: Experiment execution with guardrail evaluation
"""

from .hypothesis import Hypothesis, MetricSpec, ExperimentResult, evaluate_guardrail
from .registry import register_hypothesis, get_hypothesis
from .logger import DevScienceLogger, get_default_logger
from .runner import run_experiment

__all__ = [
    "Hypothesis",
    "MetricSpec",
    "ExperimentResult",
    "evaluate_guardrail",
    "register_hypothesis",
    "get_hypothesis",
    "DevScienceLogger",
    "get_default_logger",
    "run_experiment",
]
