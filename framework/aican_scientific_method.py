#!/usr/bin/env python3
"""
DEPRECATED: Use aican.science.scientific_method instead.

This file is kept only for backward compatibility and will be removed in a future version.

Migration Guide:
    Old import:
        from framework.aican_scientific_method import ExperimentationHarness

    New import:
        from aican.science.scientific_method import ScientificMethod

    API Changes:
        - ExperimentationHarness → ScientificMethod
        - create_hypothesis() → create_experiment()
        - measure_outcome() → evaluate_experiment()
        - Use simplified helpers: evaluate_experiment_simple(), record_experiment_simple()

Deprecated: 2025-11-17
Removal planned: 2026-01-01
"""

import warnings

warnings.warn(
    "framework.aican_scientific_method is deprecated. "
    "Use aican.science.scientific_method instead. "
    "See module docstring for migration guide.",
    DeprecationWarning,
    stacklevel=2
)

# Re-export canonical implementation for backward compatibility
from aican.science.scientific_method import (
    # Main classes
    ScientificMethod,
    KIODecision,
    MetricSpec,
    ExperimentResult,
    Hypothesis,
    Experiment,

    # Simplified API
    evaluate_experiment_simple,
    record_experiment_simple,
)

# Legacy alias for backward compatibility
ExperimentationHarness = ScientificMethod


__all__ = [
    "ScientificMethod",
    "ExperimentationHarness",  # Legacy alias
    "KIODecision",
    "MetricSpec",
    "ExperimentResult",
    "Hypothesis",
    "Experiment",
    "evaluate_experiment_simple",
    "record_experiment_simple",
]
