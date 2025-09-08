"""
Risk Scoring and Review UI System for AiCan 2.0

Implements intelligent risk assessment with:
- Risk scoring based on retries, test flakiness, change impact
- Auto-merge vs manual gate decisions
- Review UI with diffs, risk scores, test summaries
- One-click approve/request changes workflow
"""

import asyncio
import hashlib
import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

# Import validation system
try:
    from aican.orchestrator.event_driven import Event, EventBus, EventType
    from aican.validation.ci_gates import GateReport, GateStatus, TestResult, TestStatus
except ImportError:
    # Fallback for testing
    pass


class RiskLevel(str, Enum):
    """Risk levels for changes and reviews."""

    VERY_LOW = "very_low"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ReviewDecision(str, Enum):
    """Review decisions."""

    APPROVE = "approve"
    REQUEST_CHANGES = "request_changes"
    NEEDS_REVIEW = "needs_review"
    AUTO_APPROVED = "auto_approved"
    BLOCKED = "blocked"


class ChangeType(str, Enum):
    """Types of changes for impact assessment."""

    FEATURE = "feature"
    BUGFIX = "bugfix"
    REFACTOR = "refactor"
    DEPENDENCY = "dependency"
    CONFIGURATION = "configuration"
    DOCUMENTATION = "documentation"
    TEST = "test"


@dataclass
class ChangeImpact:
    """Analysis of change impact."""

    files_changed: int
    lines_added: int
    lines_removed: int
    files_added: int
    files_deleted: int
    change_type: ChangeType
    affected_components: List[str] = field(default_factory=list)
    dependency_changes: List[str] = field(default_factory=list)
    api_changes: bool = False
    database_changes: bool = False
    config_changes: bool = False


@dataclass
class TestFlakiness:
    """Test flakiness metrics."""

    test_id: str
    total_runs: int
    failed_runs: int
    flakiness_rate: float
    recent_failures: int
    trend: str  # "improving", "stable", "degrading"

    @property
    def is_flaky(self) -> bool:
        """Check if test is considered flaky."""
        return self.flakiness_rate > 0.1  # >10% failure rate


@dataclass
class RiskFactors:
    """Risk factors for scoring."""

    retry_count: int = 0
    test_failures: int = 0
    flaky_tests: int = 0
    change_impact_score: float = 0.0
    complexity_score: float = 0.0
    author_experience: float = 1.0  # 0-1 scale
    review_history: float = 1.0  # 0-1 scale
    time_pressure: float = 0.0  # 0-1 scale

    # Additional context
    is_hotfix: bool = False
    affects_critical_path: bool = False
    has_rollback_plan: bool = True
    automated_tests_coverage: float = 0.8


@dataclass
class RiskScore:
    """Complete risk assessment."""

    overall_score: float  # 0-100
    risk_level: RiskLevel
    confidence: float  # 0-1
    factors: RiskFactors
    explanation: str
    recommendations: List[str] = field(default_factory=list)
    auto_merge_eligible: bool = False


@dataclass
class ReviewItem:
    """Item under review (PR, commit, etc.)."""

    id: str
    title: str
    description: str
    author: str
    created_at: datetime
    updated_at: datetime

    # Technical details
    change_impact: ChangeImpact
    gate_report: Optional[GateReport] = None
    risk_score: Optional[RiskScore] = None

    # Review state
    review_decision: ReviewDecision = ReviewDecision.NEEDS_REVIEW
    reviewer: Optional[str] = None
    review_comments: List[str] = field(default_factory=list)
    review_timestamp: Optional[datetime] = None


class RiskAnalyzer:
    """Analyzes risk factors for changes and decisions."""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.flakiness_history: Dict[str, TestFlakiness] = {}

        # Risk scoring weights
        self.weights = {
            "retry_impact": 0.15,
            "test_failure_impact": 0.20,
            "flakiness_impact": 0.15,
            "change_impact": 0.25,
            "complexity_impact": 0.10,
            "experience_impact": 0.10,
            "context_impact": 0.05,
        }

    def analyze_change_impact(self, diff_data: Dict[str, Any]) -> ChangeImpact:
        """Analyze the impact of code changes."""

        files_changed = diff_data.get("files_changed", 0)
        lines_added = diff_data.get("lines_added", 0)
        lines_removed = diff_data.get("lines_removed", 0)
        files_added = diff_data.get("files_added", 0)
        files_deleted = diff_data.get("files_deleted", 0)

        # Detect change type based on file patterns
        changed_files = diff_data.get("file_list", [])
        change_type = self._detect_change_type(changed_files)

        # Analyze affected components
        affected_components = self._analyze_affected_components(changed_files)

        # Check for API/DB/config changes
        api_changes = any(
            "api" in f.lower() or "endpoint" in f.lower() for f in changed_files
        )
        database_changes = any(
            "migration" in f.lower() or "schema" in f.lower() for f in changed_files
        )
        config_changes = any(
            f.endswith((".yml", ".yaml", ".json", ".toml", ".ini"))
            for f in changed_files
        )

        return ChangeImpact(
            files_changed=files_changed,
            lines_added=lines_added,
            lines_removed=lines_removed,
            files_added=files_added,
            files_deleted=files_deleted,
            change_type=change_type,
            affected_components=affected_components,
            api_changes=api_changes,
            database_changes=database_changes,
            config_changes=config_changes,
        )

    def update_test_flakiness(self, test_results: List[TestResult]) -> None:
        """Update test flakiness metrics based on recent results."""

        for result in test_results:
            if result.test_id not in self.flakiness_history:
                self.flakiness_history[result.test_id] = TestFlakiness(
                    test_id=result.test_id,
                    total_runs=0,
                    failed_runs=0,
                    flakiness_rate=0.0,
                    recent_failures=0,
                    trend="stable",
                )

            flakiness = self.flakiness_history[result.test_id]
            flakiness.total_runs += 1

            if result.status == TestStatus.FAILED:
                flakiness.failed_runs += 1
                flakiness.recent_failures += 1

            # Update flakiness rate
            flakiness.flakiness_rate = flakiness.failed_runs / flakiness.total_runs

            # Update trend (simplified)
            if flakiness.flakiness_rate > 0.2:
                flakiness.trend = "degrading"
            elif flakiness.flakiness_rate < 0.05:
                flakiness.trend = "improving"
            else:
                flakiness.trend = "stable"

    def calculate_risk_score(
        self,
        change_impact: ChangeImpact,
        gate_report: Optional[GateReport] = None,
        context: Dict[str, Any] = None,
    ) -> RiskScore:
        """Calculate comprehensive risk score."""

        context = context or {}

        # Build risk factors
        factors = RiskFactors(
            retry_count=gate_report.retry_attempts if gate_report else 0,
            test_failures=gate_report.failed_tests if gate_report else 0,
            flaky_tests=self._count_flaky_tests(gate_report),
            change_impact_score=self._calculate_change_impact_score(change_impact),
            complexity_score=self._calculate_complexity_score(change_impact),
            author_experience=context.get("author_experience", 0.7),
            review_history=context.get("review_history", 0.8),
            time_pressure=context.get("time_pressure", 0.0),
            is_hotfix=context.get("is_hotfix", False),
            affects_critical_path=self._affects_critical_path(change_impact),
            has_rollback_plan=context.get("has_rollback_plan", True),
            automated_tests_coverage=context.get("test_coverage", 0.8),
        )

        # Calculate component scores
        retry_score = min(100, factors.retry_count * 20)  # 20 points per retry
        failure_score = min(100, factors.test_failures * 10)  # 10 points per failure
        flakiness_score = min(100, factors.flaky_tests * 25)  # 25 points per flaky test
        change_score = factors.change_impact_score * 100
        complexity_score = factors.complexity_score * 100
        experience_score = (1 - factors.author_experience) * 100

        # Apply weights
        weighted_score = (
            self.weights["retry_impact"] * retry_score
            + self.weights["test_failure_impact"] * failure_score
            + self.weights["flakiness_impact"] * flakiness_score
            + self.weights["change_impact"] * change_score
            + self.weights["complexity_impact"] * complexity_score
            + self.weights["experience_impact"] * experience_score
        )

        # Apply context modifiers
        if factors.is_hotfix:
            weighted_score += 20  # Hotfixes are inherently riskier

        if factors.affects_critical_path:
            weighted_score += 15

        if not factors.has_rollback_plan:
            weighted_score += 25

        if factors.time_pressure > 0.7:
            weighted_score += 10

        # Determine risk level
        overall_score = min(100, weighted_score)
        risk_level = self._score_to_risk_level(overall_score)

        # Generate explanation
        explanation = self._generate_risk_explanation(factors, overall_score)

        # Generate recommendations
        recommendations = self._generate_recommendations(factors, risk_level)

        # Determine auto-merge eligibility
        auto_merge_eligible = self._is_auto_merge_eligible(
            overall_score, factors, gate_report
        )

        return RiskScore(
            overall_score=overall_score,
            risk_level=risk_level,
            confidence=0.85,  # Simplified confidence score
            factors=factors,
            explanation=explanation,
            recommendations=recommendations,
            auto_merge_eligible=auto_merge_eligible,
        )

    def _detect_change_type(self, files: List[str]) -> ChangeType:
        """Detect change type from modified files."""

        # Count file types
        test_files = len(
            [f for f in files if "test" in f.lower() or f.endswith("_test.py")]
        )
        doc_files = len(
            [
                f
                for f in files
                if any(f.endswith(ext) for ext in [".md", ".rst", ".txt"])
            ]
        )
        config_files = len(
            [
                f
                for f in files
                if any(f.endswith(ext) for ext in [".yml", ".yaml", ".json", ".toml"])
            ]
        )

        total_files = len(files)

        # Classify based on file distribution
        if doc_files / max(1, total_files) > 0.8:
            return ChangeType.DOCUMENTATION
        elif test_files / max(1, total_files) > 0.8:
            return ChangeType.TEST
        elif config_files / max(1, total_files) > 0.5:
            return ChangeType.CONFIGURATION
        elif any("fix" in f.lower() or "bug" in f.lower() for f in files):
            return ChangeType.BUGFIX
        elif any("refactor" in f.lower() for f in files):
            return ChangeType.REFACTOR
        else:
            return ChangeType.FEATURE

    def _analyze_affected_components(self, files: List[str]) -> List[str]:
        """Analyze which components are affected by changes."""
        components = set()

        component_patterns = {
            "providers": ["provider", "llm", "openai"],
            "orchestrator": ["orchestrator", "workflow", "event"],
            "tools": ["tool", "sandbox", "executor"],
            "memory": ["memory", "vector", "retrieval"],
            "validation": ["validation", "ci", "gate", "test"],
            "api": ["api", "endpoint", "route"],
            "ui": ["ui", "frontend", "react", "vue"],
            "database": ["db", "database", "migration", "schema"],
        }

        for file_path in files:
            file_lower = file_path.lower()
            for component, patterns in component_patterns.items():
                if any(pattern in file_lower for pattern in patterns):
                    components.add(component)

        return list(components)

    def _calculate_change_impact_score(self, impact: ChangeImpact) -> float:
        """Calculate change impact score (0-1)."""

        # Base score from file/line changes
        file_score = min(1.0, impact.files_changed / 20)  # Normalize to 20 files
        line_score = min(
            1.0, (impact.lines_added + impact.lines_removed) / 500
        )  # Normalize to 500 lines

        base_score = (file_score + line_score) / 2

        # Modifiers
        if impact.api_changes:
            base_score += 0.2
        if impact.database_changes:
            base_score += 0.3
        if impact.config_changes:
            base_score += 0.1
        if impact.files_deleted > 0:
            base_score += 0.15

        return min(1.0, base_score)

    def _calculate_complexity_score(self, impact: ChangeImpact) -> float:
        """Calculate complexity score (0-1)."""

        # Component complexity
        component_score = (
            len(impact.affected_components) / 8
        )  # Normalize to 8 components

        # Change type complexity
        type_complexity = {
            ChangeType.DOCUMENTATION: 0.1,
            ChangeType.TEST: 0.2,
            ChangeType.CONFIGURATION: 0.3,
            ChangeType.BUGFIX: 0.4,
            ChangeType.REFACTOR: 0.6,
            ChangeType.DEPENDENCY: 0.7,
            ChangeType.FEATURE: 0.8,
        }

        change_score = type_complexity.get(impact.change_type, 0.5)

        return min(1.0, (component_score + change_score) / 2)

    def _affects_critical_path(self, impact: ChangeImpact) -> bool:
        """Check if changes affect critical system paths."""
        critical_components = {"providers", "orchestrator", "api", "database"}
        return any(comp in critical_components for comp in impact.affected_components)

    def _count_flaky_tests(self, gate_report: Optional[GateReport]) -> int:
        """Count flaky tests in gate report."""
        if not gate_report:
            return 0

        flaky_count = 0
        for result in gate_report.test_results:
            if result.test_id in self.flakiness_history:
                if self.flakiness_history[result.test_id].is_flaky:
                    flaky_count += 1

        return flaky_count

    def _score_to_risk_level(self, score: float) -> RiskLevel:
        """Convert numeric score to risk level."""
        if score < 10:
            return RiskLevel.VERY_LOW
        elif score < 25:
            return RiskLevel.LOW
        elif score < 50:
            return RiskLevel.MEDIUM
        elif score < 75:
            return RiskLevel.HIGH
        else:
            return RiskLevel.CRITICAL

    def _generate_risk_explanation(self, factors: RiskFactors, score: float) -> str:
        """Generate human-readable risk explanation."""
        explanations = []

        if factors.retry_count > 0:
            explanations.append(f"Required {factors.retry_count} retries")

        if factors.test_failures > 0:
            explanations.append(f"{factors.test_failures} test failures")

        if factors.flaky_tests > 0:
            explanations.append(f"{factors.flaky_tests} flaky tests detected")

        if factors.change_impact_score > 0.5:
            explanations.append("High change impact")

        if factors.affects_critical_path:
            explanations.append("Affects critical system components")

        if factors.is_hotfix:
            explanations.append("Hotfix deployment")

        if not explanations:
            explanations.append("Standard change with minimal risk factors")

        return f"Risk score {score:.1f}: " + ", ".join(explanations)

    def _generate_recommendations(
        self, factors: RiskFactors, risk_level: RiskLevel
    ) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []

        if factors.test_failures > 0:
            recommendations.append("Review and fix failing tests before merge")

        if factors.flaky_tests > 0:
            recommendations.append("Investigate and stabilize flaky tests")

        if factors.change_impact_score > 0.7:
            recommendations.append("Consider breaking change into smaller increments")

        if factors.affects_critical_path and not factors.has_rollback_plan:
            recommendations.append("Develop rollback plan for critical path changes")

        if risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            recommendations.append("Require senior developer review")
            recommendations.append("Deploy to staging environment first")

        if factors.automated_tests_coverage < 0.6:
            recommendations.append("Increase test coverage before deployment")

        return recommendations

    def _is_auto_merge_eligible(
        self, score: float, factors: RiskFactors, gate_report: Optional[GateReport]
    ) -> bool:
        """Determine if change is eligible for auto-merge."""

        # Basic eligibility criteria
        if score > 30:  # High risk score
            return False

        if factors.test_failures > 0:  # Any test failures
            return False

        if factors.affects_critical_path:  # Critical path changes
            return False

        if factors.is_hotfix:  # Hotfixes need review
            return False

        if gate_report and gate_report.gate_status != GateStatus.OPEN:
            return False

        # Positive criteria
        if (
            factors.automated_tests_coverage >= 0.8
            and factors.author_experience >= 0.6
            and score < 20
        ):
            return True

        return False


class ReviewUISystem:
    """Review UI system for decision making."""

    def __init__(self, risk_analyzer: RiskAnalyzer):
        self.risk_analyzer = risk_analyzer
        self.logger = logging.getLogger(__name__)

        # Review state
        self.pending_reviews: Dict[str, ReviewItem] = {}
        self.completed_reviews: List[ReviewItem] = []

        # UI configuration
        self.ui_config = {
            "auto_merge_enabled": True,
            "require_review_threshold": 30,  # Risk score threshold
            "approval_timeout": timedelta(hours=24),
            "escalation_enabled": True,
        }

    def submit_for_review(
        self,
        item_id: str,
        title: str,
        description: str,
        author: str,
        diff_data: Dict[str, Any],
        gate_report: Optional[GateReport] = None,
        context: Dict[str, Any] = None,
    ) -> ReviewItem:
        """Submit an item for review."""

        # Analyze change impact
        change_impact = self.risk_analyzer.analyze_change_impact(diff_data)

        # Calculate risk score
        risk_score = self.risk_analyzer.calculate_risk_score(
            change_impact, gate_report, context
        )

        # Create review item
        review_item = ReviewItem(
            id=item_id,
            title=title,
            description=description,
            author=author,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            change_impact=change_impact,
            gate_report=gate_report,
            risk_score=risk_score,
        )

        # Determine initial decision
        if risk_score.auto_merge_eligible and self.ui_config["auto_merge_enabled"]:
            review_item.review_decision = ReviewDecision.AUTO_APPROVED
            review_item.reviewer = "system"
            review_item.review_timestamp = datetime.now()
            review_item.review_comments = ["Auto-approved based on low risk score"]
            self.completed_reviews.append(review_item)
        else:
            review_item.review_decision = ReviewDecision.NEEDS_REVIEW
            self.pending_reviews[item_id] = review_item

        self.logger.info(
            f"Submitted for review: {title} (Risk: {risk_score.risk_level})"
        )
        return review_item

    def make_review_decision(
        self,
        item_id: str,
        decision: ReviewDecision,
        reviewer: str,
        comments: List[str] = None,
    ) -> bool:
        """Make a review decision."""

        if item_id not in self.pending_reviews:
            return False

        review_item = self.pending_reviews[item_id]
        review_item.review_decision = decision
        review_item.reviewer = reviewer
        review_item.review_timestamp = datetime.now()
        review_item.review_comments = comments or []
        review_item.updated_at = datetime.now()

        # Move to completed reviews
        del self.pending_reviews[item_id]
        self.completed_reviews.append(review_item)

        self.logger.info(f"Review decision: {decision} for {review_item.title}")
        return True

    def get_review_dashboard_data(self) -> Dict[str, Any]:
        """Get data for review dashboard."""

        # Pending reviews by risk level
        pending_by_risk = {}
        for risk_level in RiskLevel:
            pending_by_risk[risk_level.value] = [
                item
                for item in self.pending_reviews.values()
                if item.risk_score and item.risk_score.risk_level == risk_level
            ]

        # Recent decisions
        recent_decisions = sorted(
            self.completed_reviews[-20:],  # Last 20
            key=lambda x: x.review_timestamp or datetime.min,
            reverse=True,
        )

        # Summary statistics
        total_pending = len(self.pending_reviews)
        high_risk_pending = len(
            [
                item
                for item in self.pending_reviews.values()
                if item.risk_score
                and item.risk_score.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
            ]
        )

        auto_approved_today = len(
            [
                item
                for item in self.completed_reviews
                if (
                    item.review_decision == ReviewDecision.AUTO_APPROVED
                    and item.review_timestamp
                    and item.review_timestamp.date() == datetime.now().date()
                )
            ]
        )

        return {
            "pending_reviews": {
                "total": total_pending,
                "high_risk": high_risk_pending,
                "by_risk_level": pending_by_risk,
            },
            "recent_decisions": [
                {
                    "id": item.id,
                    "title": item.title,
                    "decision": item.review_decision.value,
                    "risk_level": (
                        item.risk_score.risk_level.value
                        if item.risk_score
                        else "unknown"
                    ),
                    "reviewer": item.reviewer,
                    "timestamp": (
                        item.review_timestamp.isoformat()
                        if item.review_timestamp
                        else None
                    ),
                }
                for item in recent_decisions
            ],
            "summary": {
                "total_pending": total_pending,
                "high_risk_pending": high_risk_pending,
                "auto_approved_today": auto_approved_today,
                "avg_risk_score": self._calculate_avg_risk_score(),
            },
        }

    def get_review_item_details(self, item_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information for a review item."""

        # Check pending reviews
        item = self.pending_reviews.get(item_id)
        if not item:
            # Check completed reviews
            item = next((r for r in self.completed_reviews if r.id == item_id), None)

        if not item:
            return None

        return {
            "id": item.id,
            "title": item.title,
            "description": item.description,
            "author": item.author,
            "created_at": item.created_at.isoformat(),
            "updated_at": item.updated_at.isoformat(),
            "change_impact": {
                "files_changed": item.change_impact.files_changed,
                "lines_added": item.change_impact.lines_added,
                "lines_removed": item.change_impact.lines_removed,
                "change_type": item.change_impact.change_type.value,
                "affected_components": item.change_impact.affected_components,
                "api_changes": item.change_impact.api_changes,
                "database_changes": item.change_impact.database_changes,
            },
            "risk_assessment": (
                {
                    "overall_score": item.risk_score.overall_score,
                    "risk_level": item.risk_score.risk_level.value,
                    "explanation": item.risk_score.explanation,
                    "recommendations": item.risk_score.recommendations,
                    "auto_merge_eligible": item.risk_score.auto_merge_eligible,
                }
                if item.risk_score
                else None
            ),
            "test_results": (
                {
                    "gate_status": item.gate_report.gate_status.value,
                    "total_tests": item.gate_report.total_tests,
                    "passed_tests": item.gate_report.passed_tests,
                    "failed_tests": item.gate_report.failed_tests,
                    "execution_time": item.gate_report.execution_time,
                    "retry_attempts": item.gate_report.retry_attempts,
                }
                if item.gate_report
                else None
            ),
            "review_status": {
                "decision": item.review_decision.value,
                "reviewer": item.reviewer,
                "timestamp": (
                    item.review_timestamp.isoformat() if item.review_timestamp else None
                ),
                "comments": item.review_comments,
            },
        }

    def _calculate_avg_risk_score(self) -> float:
        """Calculate average risk score for pending reviews."""
        scores = [
            item.risk_score.overall_score
            for item in self.pending_reviews.values()
            if item.risk_score
        ]
        return sum(scores) / len(scores) if scores else 0.0


# Factory functions
def create_risk_analyzer() -> RiskAnalyzer:
    """Create a risk analyzer instance."""
    return RiskAnalyzer()


def create_review_ui_system(
    risk_analyzer: Optional[RiskAnalyzer] = None,
) -> ReviewUISystem:
    """Create a review UI system."""
    analyzer = risk_analyzer or create_risk_analyzer()
    return ReviewUISystem(analyzer)


# Example usage
async def example_risk_scoring():
    """Example of risk scoring and review system."""

    # Create systems
    risk_analyzer = create_risk_analyzer()
    review_ui = create_review_ui_system(risk_analyzer)

    # Simulate a change submission
    diff_data = {
        "files_changed": 5,
        "lines_added": 150,
        "lines_removed": 80,
        "files_added": 1,
        "files_deleted": 0,
        "file_list": [
            "providers/base.py",
            "aican/orchestrator/event_driven.py",
            "tests/test_providers.py",
            "README.md",
            "config/settings.yml",
        ],
    }

    # Simulate test results
    from aican.validation.ci_gates import GateReport, GateStatus, TestResult, TestStatus

    test_results = [
        TestResult("test_1", TestStatus.PASSED, 1.2, "Test passed"),
        TestResult("test_2", TestStatus.FAILED, 2.5, "", "Assertion error"),
        TestResult("test_3", TestStatus.PASSED, 0.8, "Test passed"),
    ]

    gate_report = GateReport(
        milestone_id="feature_v1",
        gate_status=GateStatus.BLOCKED,
        test_results=test_results,
        total_tests=3,
        passed_tests=2,
        failed_tests=1,
        execution_time=4.5,
        retry_attempts=1,
    )

    # Submit for review
    review_item = review_ui.submit_for_review(
        item_id="pr_123",
        title="Enhance provider registry with intelligent routing",
        description="Adds long-context model support and cost-tiered routing",
        author="developer_1",
        diff_data=diff_data,
        gate_report=gate_report,
        context={
            "author_experience": 0.8,
            "is_hotfix": False,
            "has_rollback_plan": True,
        },
    )

    print(f"Review Submitted:")
    print(f"  Title: {review_item.title}")
    print(f"  Risk Level: {review_item.risk_score.risk_level}")
    print(f"  Risk Score: {review_item.risk_score.overall_score:.1f}")
    print(f"  Auto-merge Eligible: {review_item.risk_score.auto_merge_eligible}")
    print(f"  Decision: {review_item.review_decision}")
    print(f"  Explanation: {review_item.risk_score.explanation}")

    if review_item.risk_score.recommendations:
        print("  Recommendations:")
        for rec in review_item.risk_score.recommendations:
            print(f"    - {rec}")

    # Get dashboard data
    dashboard = review_ui.get_review_dashboard_data()
    print(f"\nDashboard Summary:")
    print(f"  Total pending: {dashboard['summary']['total_pending']}")
    print(f"  High risk pending: {dashboard['summary']['high_risk_pending']}")
    print(f"  Auto-approved today: {dashboard['summary']['auto_approved_today']}")

    # Manual review decision (if needed)
    if review_item.review_decision == ReviewDecision.NEEDS_REVIEW:
        review_ui.make_review_decision(
            "pr_123",
            ReviewDecision.REQUEST_CHANGES,
            "senior_reviewer",
            [
                "Please fix the failing test before merge",
                "Consider adding more test coverage",
            ],
        )
        print(f"\nManual review completed: REQUEST_CHANGES")


if __name__ == "__main__":
    asyncio.run(example_risk_scoring())
