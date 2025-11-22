"""
Delta computation utilities for MergeProof.

Separated from eval.py for clarity, though currently just re-exports the delta logic.
"""

from aican.mergeproof.core.models import CiMetrics, DeltaAnalysis
from aican.mergeproof.core.eval import _compute_delta_analysis


def compute_delta(baseline: CiMetrics, current: CiMetrics) -> DeltaAnalysis:
    """
    Compute delta analysis between baseline and current metrics.

    This is a convenience wrapper around the internal delta computation logic.

    Args:
        baseline: Baseline metrics to compare against
        current: Current metrics to analyze

    Returns:
        Delta analysis with change detection and regression flags
    """
    return _compute_delta_analysis(baseline, current)

