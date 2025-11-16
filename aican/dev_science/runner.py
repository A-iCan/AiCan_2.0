"""
[A]iCan Dev Scientific Method – Experiment runner.

This module ties together:
- hypothesis registry
- guardrail evaluation
- logging

Usage:
    from aican.dev_science.runner import run_experiment

    def my_experiment():
        # ... run agent / workflow ...
        return ExperimentResult(
            hypothesis_id="H61",
            metrics={"weekly_cost_usd": 32.5},
            passed_guardrail=True,
        )

    result = run_experiment("H61", my_experiment)

This pattern allows rapid experimentation with guardrails and logs,
without changing the agents themselves initially.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from .hypothesis import ExperimentResult, evaluate_guardrail
from .registry import get_hypothesis
from .logger import DevScienceLogger, get_default_logger


def run_experiment(
    hypothesis_id: str,
    experiment_fn: Callable[..., ExperimentResult],
    logger: Optional[DevScienceLogger] = None,
    **experiment_kwargs: Any,
) -> ExperimentResult:
    """
    Run an experiment for a registered hypothesis with guardrail evaluation and logging.

    - hypothesis_id: e.g. "H61", "H62", "H63"
    - experiment_fn: callable returning ExperimentResult
    - logger: optional DevScienceLogger override (useful in tests)
    - experiment_kwargs: forwarded to experiment_fn
    """
    hypothesis = get_hypothesis(hypothesis_id)
    result = experiment_fn(**experiment_kwargs)

    # Ensure hypothesis/result IDs match
    if result.hypothesis_id != hypothesis.id:
        raise ValueError(
            f"ExperimentResult.hypothesis_id={result.hypothesis_id!r} "
            f"does not match requested hypothesis_id={hypothesis.id!r}"
        )

    # Evaluate guardrail if not already evaluated
    if result.passed_guardrail is False:
        # Already failed – leave as is
        pass
    else:
        # We recompute guardrail based on metrics to keep logic centralized
        result.passed_guardrail = evaluate_guardrail(hypothesis, result)

    # Log outcome
    _logger = logger or get_default_logger()
    _logger.log_experiment(hypothesis, result, extra={})

    return result
