"""
MergeProof Core: Pure evaluation logic.

Stateless functions that take structured CI run data and return analysis/gating decisions.
No network calls, no disk IO beyond logging.
"""

from aican.mergeproof.core.models import (
    CiRunInput,
    CiRunAnalysis,
    GateDecision,
    CiMetrics,
)
from aican.mergeproof.core.eval import evaluate_ci_run
from aican.mergeproof.core.delta import compute_delta
from aican.mergeproof.core.gate import make_gate_decision

__all__ = [
    "CiRunInput",
    "CiRunAnalysis",
    "GateDecision",
    "CiMetrics",
    "evaluate_ci_run",
    "compute_delta",
    "make_gate_decision",
]

