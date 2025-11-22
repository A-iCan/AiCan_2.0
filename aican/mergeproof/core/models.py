"""
Data models for MergeProof core evaluation.

Using dataclasses for simplicity. Can be migrated to Pydantic later if needed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class TestCaseResult:
    name: str
    status: str  # "passed" | "failed" | "skipped" | "xfail" | etc.
    duration_seconds: float
    flaky: bool = False
    file: Optional[str] = None
    nodeid: Optional[str] = None


@dataclass
class CiRunInput:
    """
    Normalized CI run payload that MergeProof core expects.

    This is intentionally minimal for v0 SaaS. CU can extend as needed,
    but all new fields must be backwards compatible.
    """

    repo: str
    commit_sha: str
    branch: str
    provider: str  # e.g. "github-actions"
    workflow_name: str
    run_id: str

    tests: List[TestCaseResult] = field(default_factory=list)
    metrics: Dict[str, float] = field(default_factory=dict)
    # e.g. {
    #   "total_tests": 120.0,
    #   "failed_tests": 3.0,
    #   "flake_rate": 0.05,
    #   "avg_duration_seconds": 1.2,
    # }


@dataclass
class CiRunAnalysis:
    """
    Result of MergeProof analysis for a single CI run.
    """

    repo: str
    commit_sha: str
    branch: str
    provider: str
    workflow_name: str
    run_id: str

    failing_tests: List[TestCaseResult]
    flaky_tests: List[TestCaseResult]
    summary_metrics: Dict[str, float]

    risk_score: float  # 0.0 (no risk) → 1.0 (high risk)
    # optional free-form recommendations, safe to show to humans
    recommendations: List[str] = field(default_factory=list)


@dataclass
class GateDecision:
    """
    MergeProof gate decision – the artifact CI and SaaS care about.
    """

    allow: bool
    reason: str
    risk_score: float
    summary_metrics: Dict[str, float]
    recommendations: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return {
            "allow": self.allow,
            "reason": self.reason,
            "risk_score": self.risk_score,
            "summary_metrics": self.summary_metrics,
            "recommendations": self.recommendations,
        }
