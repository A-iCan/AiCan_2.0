"""
MergeProof Core: Pure evaluation logic.

Stateless functions that take structured CI run data and return analysis/gating decisions.
No network calls, no disk IO beyond logging.
"""

from .models import CiRunInput, CiRunAnalysis, GateDecision, TestCaseResult
from .eval import evaluate_ci_run
from .gate import decide_gate

__all__ = [
    "CiRunInput",
    "CiRunAnalysis",
    "GateDecision",
    "TestCaseResult",
    "evaluate_ci_run",
    "decide_gate",
]
