"""
Data models for MergeProof core evaluation.

Using dataclasses for simplicity. Can be migrated to Pydantic later if needed.
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from datetime import datetime


@dataclass
class CiMetrics:
    """Metrics from a CI run."""

    # Test execution metrics
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    skipped_tests: int = 0
    flaky_tests: int = 0

    # Timing metrics
    total_duration_seconds: Optional[float] = None
    average_test_duration_seconds: Optional[float] = None

    # Quality metrics
    test_coverage_percent: Optional[float] = None
    code_quality_score: Optional[float] = None

    # Additional metadata
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class CiRunInput:
    """Input data for a CI run evaluation."""

    # Repository identification
    repo_name: str
    repo_url: Optional[str] = None
    branch: Optional[str] = None
    commit_sha: Optional[str] = None

    # CI run identification
    workflow_name: Optional[str] = None
    run_id: Optional[str] = None
    run_url: Optional[str] = None

    # Metrics from this run
    current_metrics: CiMetrics = None

    # Baseline metrics (optional, for delta computation)
    baseline_metrics: Optional[CiMetrics] = None

    # Timestamp
    timestamp: Optional[datetime] = None

    # Additional context
    context: Dict[str, Any] = None

    def __post_init__(self):
        if self.current_metrics is None:
            self.current_metrics = CiMetrics()
        if self.context is None:
            self.context = {}
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


@dataclass
class DeltaAnalysis:
    """Analysis of changes between baseline and current metrics."""

    # Test count changes
    tests_added: int = 0
    tests_removed: int = 0
    tests_net_change: int = 0

    # Pass rate changes
    pass_rate_delta: Optional[float] = None

    # Duration changes
    duration_delta_seconds: Optional[float] = None
    duration_delta_percent: Optional[float] = None

    # Coverage changes
    coverage_delta_percent: Optional[float] = None

    # Flakiness changes
    flakiness_delta: Optional[float] = None

    # Regressions detected
    has_regressions: bool = False
    regression_details: List[str] = None

    def __post_init__(self):
        if self.regression_details is None:
            self.regression_details = []


@dataclass
class Recommendation:
    """Recommendation from MergeProof analysis."""

    type: str  # e.g., "optimization", "warning", "blocker"
    message: str
    priority: str = "medium"  # "low", "medium", "high", "critical"
    action: Optional[str] = None


@dataclass
class CiRunAnalysis:
    """Complete analysis of a CI run."""

    # Input summary
    repo_name: str
    commit_sha: Optional[str] = None

    # Current metrics summary
    current_metrics: CiMetrics = None

    # Delta analysis (if baseline provided)
    delta: Optional[DeltaAnalysis] = None

    # Derived signals
    signals: Dict[str, Any] = None

    # Recommendations
    recommendations: List[Recommendation] = None

    # Timestamp
    timestamp: datetime = None

    def __post_init__(self):
        if self.current_metrics is None:
            self.current_metrics = CiMetrics()
        if self.signals is None:
            self.signals = {}
        if self.recommendations is None:
            self.recommendations = []
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


@dataclass
class GateDecision:
    """Gating decision from MergeProof."""

    allow: bool
    reason: str
    confidence: float = 1.0  # 0.0 to 1.0

    # Blocking issues (if allow=False)
    blockers: List[str] = None

    # Warnings (even if allow=True)
    warnings: List[str] = None

    def __post_init__(self):
        if self.blockers is None:
            self.blockers = []
        if self.warnings is None:
            self.warnings = []

