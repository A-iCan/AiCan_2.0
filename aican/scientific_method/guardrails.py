"""
Regression Prevention Guardrails

Multi-layer guardrails system to ensure zero regression during experimentation.

Layers:
1. Pre-execution validation
2. During-execution monitoring
3. Statistical validation
4. Deployment gates
5. Post-deployment verification
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4
import numpy as np

from .h0m import Measurement, StatisticalResult


class GuardrailType(Enum):
    """Type of guardrail check"""
    PRE_EXECUTION = "pre_execution"
    RUNTIME_MONITORING = "runtime_monitoring"
    STATISTICAL = "statistical"
    DEPLOYMENT_GATE = "deployment_gate"
    POST_DEPLOYMENT = "post_deployment"


class GuardrailSeverity(Enum):
    """Severity of guardrail violation"""
    INFO = "info"  # Informational, no action needed
    WARNING = "warning"  # Warning, log but continue
    ERROR = "error"  # Error, stop execution
    CRITICAL = "critical"  # Critical, rollback immediately


@dataclass
class GuardrailConfig:
    """Configuration for a guardrail check"""
    name: str
    type: GuardrailType
    threshold: float
    comparison: str  # "<=", ">=", "<", ">", "=="
    severity: GuardrailSeverity
    enabled: bool = True
    description: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate configuration"""
        valid_comparisons = ["<=", ">=", "<", ">", "==", "!="]
        if self.comparison not in valid_comparisons:
            raise ValueError(
                f"Invalid comparison '{self.comparison}'. "
                f"Must be one of {valid_comparisons}"
            )


@dataclass
class GuardrailResult:
    """Result from a guardrail check"""
    guardrail_name: str
    passed: bool
    actual_value: float
    threshold: float
    severity: GuardrailSeverity
    message: str
    result_id: str = field(default_factory=lambda: f"guard_{uuid4().hex[:12]}")
    checked_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for persistence"""
        return {
            "result_id": self.result_id,
            "guardrail_name": self.guardrail_name,
            "passed": self.passed,
            "actual_value": self.actual_value,
            "threshold": self.threshold,
            "severity": self.severity.value,
            "message": self.message,
            "checked_at": self.checked_at.isoformat(),
            "metadata": self.metadata,
        }


@dataclass
class BaselineMetric:
    """Baseline metric for comparison"""
    component_name: str
    metric_name: str
    p50: float  # Median
    p95: float  # 95th percentile
    p99: float  # 99th percentile
    mean: float
    std: float
    sample_size: int
    calculated_at: datetime
    valid_until: datetime
    baseline_id: str = field(default_factory=lambda: f"baseline_{uuid4().hex[:12]}")
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_valid(self) -> bool:
        """Check if baseline is still valid"""
        return datetime.utcnow() < self.valid_until

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for persistence"""
        return {
            "baseline_id": self.baseline_id,
            "component_name": self.component_name,
            "metric_name": self.metric_name,
            "p50": self.p50,
            "p95": self.p95,
            "p99": self.p99,
            "mean": self.mean,
            "std": self.std,
            "sample_size": self.sample_size,
            "calculated_at": self.calculated_at.isoformat(),
            "valid_until": self.valid_until.isoformat(),
            "is_valid": self.is_valid(),
            "metadata": self.metadata,
        }


class RegressionPreventionSystem:
    """
    Multi-layer guardrails system for regression prevention.

    Default Guardrails:
    - Error rate ≤ 5%
    - P95 latency ≤ baseline × 1.2 (20% tolerance)
    - Success rate ≥ 95%
    - No critical failures
    - Memory usage within bounds
    """

    # Default thresholds
    DEFAULT_MAX_ERROR_RATE = 0.05  # 5%
    DEFAULT_MIN_SUCCESS_RATE = 0.95  # 95%
    DEFAULT_LATENCY_TOLERANCE = 1.2  # 20% above baseline
    DEFAULT_MAD_THRESHOLD = 3.5  # Median Absolute Deviation for outliers

    def __init__(
        self,
        max_error_rate: float = DEFAULT_MAX_ERROR_RATE,
        min_success_rate: float = DEFAULT_MIN_SUCCESS_RATE,
        latency_tolerance: float = DEFAULT_LATENCY_TOLERANCE
    ):
        """
        Initialize regression prevention system.

        Args:
            max_error_rate: Maximum allowed error rate (default: 0.05)
            min_success_rate: Minimum required success rate (default: 0.95)
            latency_tolerance: Latency tolerance multiplier (default: 1.2)
        """
        self.max_error_rate = max_error_rate
        self.min_success_rate = min_success_rate
        self.latency_tolerance = latency_tolerance
        self.guardrails: List[GuardrailConfig] = []
        self._initialize_default_guardrails()

    def _initialize_default_guardrails(self):
        """Initialize default guardrail configurations"""
        # Error rate guardrail
        self.guardrails.append(GuardrailConfig(
            name="max_error_rate",
            type=GuardrailType.RUNTIME_MONITORING,
            threshold=self.max_error_rate,
            comparison="<=",
            severity=GuardrailSeverity.ERROR,
            description=f"Error rate must be ≤ {self.max_error_rate:.1%}"
        ))

        # Success rate guardrail
        self.guardrails.append(GuardrailConfig(
            name="min_success_rate",
            type=GuardrailType.RUNTIME_MONITORING,
            threshold=self.min_success_rate,
            comparison=">=",
            severity=GuardrailSeverity.ERROR,
            description=f"Success rate must be ≥ {self.min_success_rate:.1%}"
        ))

        # Statistical significance guardrail
        self.guardrails.append(GuardrailConfig(
            name="min_sample_size",
            type=GuardrailType.PRE_EXECUTION,
            threshold=30.0,
            comparison=">=",
            severity=GuardrailSeverity.ERROR,
            description="Sample size must be ≥ 30 for statistical validity"
        ))

    def add_guardrail(self, guardrail: GuardrailConfig):
        """Add a custom guardrail"""
        self.guardrails.append(guardrail)

    def remove_guardrail(self, name: str) -> bool:
        """
        Remove a guardrail by name.

        Returns:
            True if removed, False if not found
        """
        original_length = len(self.guardrails)
        self.guardrails = [g for g in self.guardrails if g.name != name]
        return len(self.guardrails) < original_length

    def check_guardrail(
        self,
        guardrail: GuardrailConfig,
        actual_value: float
    ) -> GuardrailResult:
        """
        Check a single guardrail.

        Args:
            guardrail: GuardrailConfig to check
            actual_value: Actual measured value

        Returns:
            GuardrailResult
        """
        # Perform comparison
        passed = self._compare(actual_value, guardrail.threshold, guardrail.comparison)

        # Generate message
        if passed:
            message = (
                f"✅ {guardrail.name}: {actual_value:.4f} {guardrail.comparison} "
                f"{guardrail.threshold:.4f}"
            )
        else:
            message = (
                f"❌ {guardrail.name}: {actual_value:.4f} violates "
                f"{guardrail.comparison} {guardrail.threshold:.4f}"
            )

        return GuardrailResult(
            guardrail_name=guardrail.name,
            passed=passed,
            actual_value=actual_value,
            threshold=guardrail.threshold,
            severity=guardrail.severity,
            message=message,
            metadata={"comparison": guardrail.comparison}
        )

    def _compare(self, value: float, threshold: float, comparison: str) -> bool:
        """Perform comparison operation"""
        if comparison == "<=":
            return value <= threshold
        elif comparison == ">=":
            return value >= threshold
        elif comparison == "<":
            return value < threshold
        elif comparison == ">":
            return value > threshold
        elif comparison == "==":
            return abs(value - threshold) < 1e-9
        elif comparison == "!=":
            return abs(value - threshold) >= 1e-9
        else:
            raise ValueError(f"Unknown comparison: {comparison}")

    def validate_measurements(
        self,
        measurement: Measurement,
        baseline: Optional[BaselineMetric] = None
    ) -> List[GuardrailResult]:
        """
        Validate measurements against guardrails.

        Args:
            measurement: Measurement to validate
            baseline: Optional baseline for comparison

        Returns:
            List of GuardrailResult objects
        """
        results = []

        # Check sample size
        sample_size_guardrail = next(
            (g for g in self.guardrails if g.name == "min_sample_size"),
            None
        )
        if sample_size_guardrail and sample_size_guardrail.enabled:
            result = self.check_guardrail(
                sample_size_guardrail,
                float(measurement.sample_size)
            )
            results.append(result)

        # Check for outliers (MAD-based)
        outlier_result = self._check_outliers(measurement)
        results.append(outlier_result)

        # If baseline provided, check latency tolerance
        if baseline is not None:
            latency_result = self._check_latency_tolerance(measurement, baseline)
            if latency_result:
                results.append(latency_result)

        return results

    def _check_outliers(self, measurement: Measurement) -> GuardrailResult:
        """
        Check for outliers using Median Absolute Deviation (MAD).

        Returns:
            GuardrailResult for outlier check
        """
        median = np.median(measurement.samples)
        mad = np.median(np.abs(np.array(measurement.samples) - median))

        # Count outliers (> 3.5 MAD)
        if mad == 0:
            outlier_count = 0
        else:
            outliers = [
                x for x in measurement.samples
                if abs(x - median) > self.DEFAULT_MAD_THRESHOLD * mad
            ]
            outlier_count = len(outliers)

        outlier_rate = outlier_count / len(measurement.samples)

        # Outlier rate should be < 5%
        threshold = 0.05
        passed = outlier_rate <= threshold

        return GuardrailResult(
            guardrail_name="outlier_rate",
            passed=passed,
            actual_value=outlier_rate,
            threshold=threshold,
            severity=GuardrailSeverity.WARNING,
            message=(
                f"{'✅' if passed else '⚠️'} Outlier rate: {outlier_rate:.2%} "
                f"({outlier_count}/{len(measurement.samples)} samples)"
            ),
            metadata={
                "outlier_count": outlier_count,
                "total_samples": len(measurement.samples),
                "mad": float(mad)
            }
        )

    def _check_latency_tolerance(
        self,
        measurement: Measurement,
        baseline: BaselineMetric
    ) -> Optional[GuardrailResult]:
        """
        Check if latency is within tolerance of baseline.

        Returns:
            GuardrailResult if check performed, None otherwise
        """
        # Only check if metric name contains "latency" or "time"
        metric_lower = measurement.metric_name.lower()
        if "latency" not in metric_lower and "time" not in metric_lower:
            return None

        p95_actual = np.percentile(measurement.samples, 95)
        p95_baseline = baseline.p95
        threshold = p95_baseline * self.latency_tolerance

        passed = p95_actual <= threshold

        return GuardrailResult(
            guardrail_name="latency_tolerance",
            passed=passed,
            actual_value=p95_actual,
            threshold=threshold,
            severity=GuardrailSeverity.ERROR,
            message=(
                f"{'✅' if passed else '❌'} P95 latency: {p95_actual:.4f}s "
                f"{'≤' if passed else '>'} {threshold:.4f}s "
                f"(baseline: {p95_baseline:.4f}s)"
            ),
            metadata={
                "baseline_p95": p95_baseline,
                "tolerance_multiplier": self.latency_tolerance
            }
        )

    def validate_statistical_result(
        self,
        statistical_result: StatisticalResult
    ) -> List[GuardrailResult]:
        """
        Validate statistical results against guardrails.

        Args:
            statistical_result: StatisticalResult to validate

        Returns:
            List of GuardrailResult objects
        """
        results = []

        # Check minimum sample sizes
        for variant, sample_size in [("A", statistical_result.sample_size_a),
                                      ("B", statistical_result.sample_size_b)]:
            sample_guardrail = GuardrailConfig(
                name=f"min_sample_size_variant_{variant}",
                type=GuardrailType.STATISTICAL,
                threshold=30.0,
                comparison=">=",
                severity=GuardrailSeverity.ERROR,
                description=f"Variant {variant} must have ≥ 30 samples"
            )
            result = self.check_guardrail(sample_guardrail, float(sample_size))
            results.append(result)

        # Check for regression (negative effect size with significance)
        if statistical_result.is_significant and statistical_result.effect_size < 0:
            results.append(GuardrailResult(
                guardrail_name="no_regression",
                passed=False,
                actual_value=statistical_result.effect_size,
                threshold=0.0,
                severity=GuardrailSeverity.CRITICAL,
                message=(
                    f"❌ REGRESSION DETECTED: Effect size {statistical_result.effect_size:.3f} "
                    f"(p = {statistical_result.p_value:.4f})"
                ),
                metadata={
                    "p_value": statistical_result.p_value,
                    "baseline_mean": statistical_result.baseline_mean,
                    "treatment_mean": statistical_result.treatment_mean
                }
            ))
        else:
            results.append(GuardrailResult(
                guardrail_name="no_regression",
                passed=True,
                actual_value=statistical_result.effect_size,
                threshold=0.0,
                severity=GuardrailSeverity.INFO,
                message=f"✅ No regression detected (effect size: {statistical_result.effect_size:.3f})",
                metadata={"p_value": statistical_result.p_value}
            ))

        return results

    def calculate_baseline(
        self,
        component_name: str,
        metric_name: str,
        historical_samples: List[float],
        validity_days: int = 30
    ) -> BaselineMetric:
        """
        Calculate baseline from historical data.

        Args:
            component_name: Name of component
            metric_name: Name of metric
            historical_samples: Historical sample data
            validity_days: Number of days baseline is valid (default: 30)

        Returns:
            BaselineMetric object
        """
        if len(historical_samples) < 30:
            raise ValueError(
                f"Insufficient historical data: {len(historical_samples)} samples "
                "(minimum 30 required)"
            )

        # Remove outliers using MAD
        cleaned_samples = self._remove_outliers(historical_samples)

        if len(cleaned_samples) < 30:
            raise ValueError(
                f"After outlier removal, only {len(cleaned_samples)} samples remain "
                "(minimum 30 required)"
            )

        # Calculate statistics
        p50 = float(np.percentile(cleaned_samples, 50))
        p95 = float(np.percentile(cleaned_samples, 95))
        p99 = float(np.percentile(cleaned_samples, 99))
        mean = float(np.mean(cleaned_samples))
        std = float(np.std(cleaned_samples, ddof=1))

        calculated_at = datetime.utcnow()
        valid_until = calculated_at + timedelta(days=validity_days)

        return BaselineMetric(
            component_name=component_name,
            metric_name=metric_name,
            p50=p50,
            p95=p95,
            p99=p99,
            mean=mean,
            std=std,
            sample_size=len(cleaned_samples),
            calculated_at=calculated_at,
            valid_until=valid_until,
            metadata={
                "original_sample_size": len(historical_samples),
                "outliers_removed": len(historical_samples) - len(cleaned_samples)
            }
        )

    def _remove_outliers(
        self,
        samples: List[float],
        mad_threshold: float = DEFAULT_MAD_THRESHOLD
    ) -> List[float]:
        """
        Remove outliers using Median Absolute Deviation (MAD).

        Args:
            samples: Input samples
            mad_threshold: MAD threshold (default: 3.5)

        Returns:
            Cleaned samples with outliers removed
        """
        median = np.median(samples)
        mad = np.median(np.abs(np.array(samples) - median))

        if mad == 0:
            return samples

        cleaned = [
            x for x in samples
            if abs(x - median) <= mad_threshold * mad
        ]

        return cleaned

    def all_guardrails_passed(self, results: List[GuardrailResult]) -> bool:
        """
        Check if all guardrails passed.

        Args:
            results: List of GuardrailResult objects

        Returns:
            True if all passed, False otherwise
        """
        return all(r.passed for r in results)

    def get_critical_failures(self, results: List[GuardrailResult]) -> List[GuardrailResult]:
        """
        Get guardrail results that are critical failures.

        Args:
            results: List of GuardrailResult objects

        Returns:
            List of critical failures
        """
        return [
            r for r in results
            if not r.passed and r.severity == GuardrailSeverity.CRITICAL
        ]

    def format_guardrail_report(self, results: List[GuardrailResult]) -> str:
        """
        Format guardrail results as human-readable report.

        Args:
            results: List of GuardrailResult objects

        Returns:
            Formatted string report
        """
        all_passed = self.all_guardrails_passed(results)
        critical_failures = self.get_critical_failures(results)

        report = f"""
Guardrail Validation Report
===========================

Overall Status: {'✅ PASSED' if all_passed else '❌ FAILED'}
Total Checks: {len(results)}
Passed: {sum(1 for r in results if r.passed)}
Failed: {sum(1 for r in results if not r.passed)}
Critical Failures: {len(critical_failures)}

Detailed Results:
-----------------
"""
        for result in results:
            report += f"{result.message}\n"

        if critical_failures:
            report += "\n⚠️  CRITICAL FAILURES - IMMEDIATE ROLLBACK REQUIRED:\n"
            for failure in critical_failures:
                report += f"  - {failure.message}\n"

        return report.strip()
