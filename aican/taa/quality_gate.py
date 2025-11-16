"""
TAA Quality Gate System - Production MLOps Implementation

Based on 2025 industry best practices from:
- Google Cloud MLOps (Continuous Delivery & Automation)
- AWS MLOps (Multi-Account Strategy & Validation Gates)
- Salesforce SF Eval (AI Model Performance Framework)
- OpenAI Evals (LLM Benchmarking)
- PyTest-ML 2.0 (AI-Specific Testing)

Implements F²S² Principles:
- Fast: P95 latency ≤ 5s
- Safe: Zero-tolerance for failures in critical metrics
- Simple: Single Responsibility, minimal coupling
- Scalable: Stateless, horizontal scaling
"""

import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class MetricType(str, Enum):
    """Quality metric types aligned with MLOps best practices."""

    # Performance Metrics (Google MLOps)
    LATENCY = "latency"  # P95 latency in milliseconds
    THROUGHPUT = "throughput"  # Requests per second

    # Quality Metrics (AWS MLOps)
    ACCURACY = "accuracy"  # Model/System accuracy percentage
    DELIVERY_RATE = "delivery_rate"  # Success rate percentage
    ERROR_RATE = "error_rate"  # Failure rate percentage

    # LLM-Specific Metrics (OpenAI Evals + Salesforce SF Eval)
    COHERENCE = "coherence"  # LLM output coherence score
    HALLUCINATION_RATE = "hallucination_rate"  # False claim percentage
    RELEVANCE = "relevance"  # Response relevance score

    # Business Metrics
    NNP_SCORE = "nnp_score"  # Net Negative Prevention score


class GateDecision(str, Enum):
    """Quality gate decisions following NNP framework."""

    PASSED = "PASSED"  # NNP >= 0.70 - KEEP and deploy
    INTEGRATE = "INTEGRATE"  # NNP 0.40-0.69 - Iterate and improve
    BLOCKED = "BLOCKED"  # NNP < 0.40 - OMIT and reject
    ERROR = "ERROR"  # System error during validation


@dataclass
class QualityThreshold:
    """
    Quality threshold configuration.

    Based on AWS MLOps best practices for quality gates.
    """

    metric_type: MetricType
    min_value: Optional[float] = None  # Minimum acceptable value
    max_value: Optional[float] = None  # Maximum acceptable value
    critical: bool = False  # Critical metric (blocks deployment if failed)

    def evaluate(self, value: float) -> bool:
        """Evaluate if value meets threshold."""
        if self.min_value is not None and value < self.min_value:
            return False
        if self.max_value is not None and value > self.max_value:
            return False
        return True


@dataclass
class QualityMetric:
    """Individual quality metric measurement."""

    metric_type: MetricType
    value: float
    threshold: QualityThreshold
    passed: bool = field(init=False)
    measured_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self):
        """Evaluate metric against threshold."""
        self.passed = self.threshold.evaluate(self.value)


@dataclass
class GateReport:
    """
    Comprehensive quality gate report.

    Follows Google MLOps reporting standards.
    """

    decision: GateDecision
    metrics: List[QualityMetric]
    nnp_score: float
    critical_failures: List[str]
    execution_time_ms: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """Convert report to dictionary for serialization."""
        return {
            "decision": self.decision.value,
            "nnp_score": self.nnp_score,
            "critical_failures": self.critical_failures,
            "execution_time_ms": self.execution_time_ms,
            "timestamp": self.timestamp.isoformat(),
            "metrics": [
                {
                    "type": m.metric_type.value,
                    "value": m.value,
                    "passed": m.passed,
                    "critical": m.threshold.critical,
                }
                for m in self.metrics
            ],
            "metadata": self.metadata,
        }


class QualityGate:
    """
    Production-grade quality gate system for AI/ML deployments.

    Architecture based on:
    - Google MLOps Level 2 (Full CI/CD Automation)
    - AWS 4-Account Strategy (Experimentation, Dev, Test, Prod)
    - Salesforce SF Eval (Layered AI Performance Validation)
    - OpenAI Evals (Benchmark-Driven Quality Assurance)
    """

    def __init__(
        self,
        thresholds: Optional[List[QualityThreshold]] = None,
        enable_auto_remediation: bool = False,
    ):
        """
        Initialize quality gate.

        Args:
            thresholds: List of quality thresholds to enforce
            enable_auto_remediation: Enable automatic remediation (AWS best practice)
        """
        self.thresholds = thresholds or self._default_thresholds()
        self.enable_auto_remediation = enable_auto_remediation
        self._threshold_map = {t.metric_type: t for t in self.thresholds}

    @staticmethod
    def _default_thresholds() -> List[QualityThreshold]:
        """
        Default thresholds following industry best practices.

        Based on:
        - Google MLOps: P95 latency ≤ 5s
        - AWS MLOps: 95% minimum quality threshold
        - F²S² Principles: Fast, Safe, Simple, Scalable
        """
        return [
            # Performance Thresholds (Google MLOps)
            QualityThreshold(
                metric_type=MetricType.LATENCY,
                max_value=5000.0,  # 5 seconds (5000ms)
                critical=True,
            ),

            # Quality Thresholds (AWS MLOps)
            QualityThreshold(
                metric_type=MetricType.DELIVERY_RATE,
                min_value=95.0,  # 95% minimum success rate
                critical=True,
            ),
            QualityThreshold(
                metric_type=MetricType.ACCURACY,
                min_value=95.0,  # 95% minimum accuracy
                critical=True,
            ),
            QualityThreshold(
                metric_type=MetricType.ERROR_RATE,
                max_value=5.0,  # 5% maximum error rate
                critical=True,
            ),

            # LLM Thresholds (OpenAI Evals + Salesforce SF Eval)
            QualityThreshold(
                metric_type=MetricType.HALLUCINATION_RATE,
                max_value=5.0,  # 5% maximum hallucination rate
                critical=True,
            ),
            QualityThreshold(
                metric_type=MetricType.COHERENCE,
                min_value=0.80,  # 80% minimum coherence
                critical=False,
            ),
            QualityThreshold(
                metric_type=MetricType.RELEVANCE,
                min_value=0.80,  # 80% minimum relevance
                critical=False,
            ),

            # NNP Score Threshold
            QualityThreshold(
                metric_type=MetricType.NNP_SCORE,
                min_value=0.70,  # NNP >= 0.70 to KEEP
                critical=True,
            ),
        ]

    def evaluate(self, measurements: Dict[str, float]) -> GateReport:
        """
        Evaluate measurements against quality thresholds.

        Args:
            measurements: Dictionary of metric_type -> value

        Returns:
            GateReport with decision and detailed metrics

        Example:
            >>> gate = QualityGate()
            >>> report = gate.evaluate({
            ...     "latency": 1200.0,
            ...     "delivery_rate": 96.5,
            ...     "accuracy": 97.0,
            ...     "hallucination_rate": 2.0,
            ... })
            >>> assert report.decision == GateDecision.PASSED
        """
        start_time = time.time()

        try:
            # Create quality metrics
            metrics: List[QualityMetric] = []
            critical_failures: List[str] = []

            for metric_type_str, value in measurements.items():
                # Convert string to enum
                try:
                    metric_type = MetricType(metric_type_str)
                except ValueError:
                    # Skip unknown metrics
                    continue

                # Get threshold
                threshold = self._threshold_map.get(metric_type)
                if not threshold:
                    # No threshold defined, skip
                    continue

                # Create metric
                metric = QualityMetric(
                    metric_type=metric_type,
                    value=value,
                    threshold=threshold,
                )
                metrics.append(metric)

                # Track critical failures
                if not metric.passed and threshold.critical:
                    critical_failures.append(
                        f"{metric_type.value}: {value} "
                        f"(threshold: min={threshold.min_value}, max={threshold.max_value})"
                    )

            # Calculate NNP score
            nnp_score = self._calculate_nnp_score(metrics)

            # Determine decision
            decision = self._make_decision(nnp_score, critical_failures)

            # Calculate execution time
            execution_time_ms = (time.time() - start_time) * 1000

            # Create report
            report = GateReport(
                decision=decision,
                metrics=metrics,
                nnp_score=nnp_score,
                critical_failures=critical_failures,
                execution_time_ms=execution_time_ms,
                metadata={
                    "total_metrics": len(metrics),
                    "passed_metrics": len([m for m in metrics if m.passed]),
                    "failed_metrics": len([m for m in metrics if not m.passed]),
                    "auto_remediation_enabled": self.enable_auto_remediation,
                },
            )

            return report

        except Exception as e:
            # Error handling following AWS MLOps best practices
            execution_time_ms = (time.time() - start_time) * 1000
            return GateReport(
                decision=GateDecision.ERROR,
                metrics=[],
                nnp_score=0.0,
                critical_failures=[f"System error: {str(e)}"],
                execution_time_ms=execution_time_ms,
                metadata={"error": str(e)},
            )

    def _calculate_nnp_score(self, metrics: List[QualityMetric]) -> float:
        """
        Calculate Net Negative Prevention (NNP) score.

        Formula:
            NNP = (passed_critical_metrics / total_critical_metrics) * 0.7 +
                  (passed_non_critical_metrics / total_non_critical_metrics) * 0.3

        Weights critical metrics 70%, non-critical 30%.
        """
        if not metrics:
            return 0.0

        critical_metrics = [m for m in metrics if m.threshold.critical]
        non_critical_metrics = [m for m in metrics if not m.threshold.critical]

        # Critical score (70% weight)
        if critical_metrics:
            critical_passed = len([m for m in critical_metrics if m.passed])
            critical_score = (critical_passed / len(critical_metrics)) * 0.7
        else:
            critical_score = 0.0

        # Non-critical score (30% weight)
        if non_critical_metrics:
            non_critical_passed = len([m for m in non_critical_metrics if m.passed])
            non_critical_score = (non_critical_passed / len(non_critical_metrics)) * 0.3
        else:
            non_critical_score = 0.0

        return critical_score + non_critical_score

    def _make_decision(self, nnp_score: float, critical_failures: List[str]) -> GateDecision:
        """
        Make gate decision based on NNP score and critical failures.

        Decision Logic:
        - Any critical failures -> BLOCKED
        - NNP >= 0.70 -> PASSED
        - NNP 0.40-0.69 -> INTEGRATE
        - NNP < 0.40 -> BLOCKED
        """
        # Critical failures always block
        if critical_failures:
            return GateDecision.BLOCKED

        # NNP-based decision
        if nnp_score >= 0.70:
            return GateDecision.PASSED
        elif nnp_score >= 0.40:
            return GateDecision.INTEGRATE
        else:
            return GateDecision.BLOCKED


def create_quality_gate(
    custom_thresholds: Optional[List[QualityThreshold]] = None,
    enable_auto_remediation: bool = False,
) -> QualityGate:
    """
    Factory function to create a quality gate.

    Args:
        custom_thresholds: Optional custom thresholds (uses defaults if None)
        enable_auto_remediation: Enable automatic remediation

    Returns:
        Configured QualityGate instance

    Example:
        >>> gate = create_quality_gate()
        >>> report = gate.evaluate({"latency": 1500.0, "delivery_rate": 98.0})
        >>> print(report.decision)
        GateDecision.PASSED
    """
    return QualityGate(
        thresholds=custom_thresholds,
        enable_auto_remediation=enable_auto_remediation,
    )


# Example usage and validation
if __name__ == "__main__":
    # Example 1: PASSED scenario
    gate = create_quality_gate()

    report = gate.evaluate({
        "latency": 1200.0,  # < 5000ms ✓
        "delivery_rate": 96.5,  # >= 95% ✓
        "accuracy": 97.0,  # >= 95% ✓
        "error_rate": 2.0,  # < 5% ✓
        "hallucination_rate": 1.5,  # < 5% ✓
    })

    print("Example 1: PASSED Scenario")
    print(f"Decision: {report.decision}")
    print(f"NNP Score: {report.nnp_score:.2f}")
    print(f"Execution Time: {report.execution_time_ms:.2f}ms")
    print()

    # Example 2: BLOCKED scenario (latency violation)
    report2 = gate.evaluate({
        "latency": 6500.0,  # > 5000ms ✗
        "delivery_rate": 96.5,  # >= 95% ✓
    })

    print("Example 2: BLOCKED Scenario (Latency Violation)")
    print(f"Decision: {report2.decision}")
    print(f"NNP Score: {report2.nnp_score:.2f}")
    print(f"Critical Failures: {report2.critical_failures}")
    print()

    # Example 3: BLOCKED scenario (delivery rate violation)
    report3 = gate.evaluate({
        "latency": 1200.0,  # < 5000ms ✓
        "delivery_rate": 94.2,  # < 95% ✗
    })

    print("Example 3: BLOCKED Scenario (Delivery Rate Violation)")
    print(f"Decision: {report3.decision}")
    print(f"NNP Score: {report3.nnp_score:.2f}")
    print(f"Critical Failures: {report3.critical_failures}")
