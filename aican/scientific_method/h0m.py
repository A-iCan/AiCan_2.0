"""
H0M (Hypothesis-Outcome-Measurement) Framework

Production-grade implementation for hypothesis-driven development with statistical validation.

Based on:
- Google Vizier patterns (black-box optimization)
- AWS SageMaker experiment tracking
- Thoughtworks HDD best practices
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any
from uuid import uuid4
import numpy as np
from scipy import stats


class HypothesisStatus(Enum):
    """Status of a hypothesis in its lifecycle"""
    PENDING = "pending"  # Created, not yet tested
    ACTIVE = "active"  # Currently being tested
    SUPPORTED = "supported"  # Statistical evidence supports hypothesis
    REFUTED = "refuted"  # Statistical evidence refutes hypothesis
    INCONCLUSIVE = "inconclusive"  # Insufficient evidence
    ARCHIVED = "archived"  # Deprecated or superseded


@dataclass
class Hypothesis:
    """
    A testable hypothesis following the scientific method.

    Structure: "If X (change), then Y (outcome)"

    Example:
        "If we implement response caching (X), then P95 latency will decrease by ≥30% (Y)"
    """
    statement: str  # "If X, then Y"
    success_criteria: Dict[str, Any]  # Measurable signals
    baseline_metrics: Dict[str, float]  # Current state before experiment
    hypothesis_id: str = field(default_factory=lambda: f"hyp_{uuid4().hex[:16]}")
    status: HypothesisStatus = HypothesisStatus.PENDING
    created_at: datetime = field(default_factory=datetime.utcnow)
    created_by: str = "system"
    confidence_level: float = 0.95  # Default: p < 0.05
    min_samples: int = 30  # Minimum sample size for statistical validity
    parent_hypothesis_id: Optional[str] = None  # For lineage tracking
    metadata: Dict[str, Any] = field(default_factory=dict)
    version: int = 1

    def __post_init__(self):
        """Validate hypothesis on creation"""
        if not self.statement:
            raise ValueError("Hypothesis statement cannot be empty")
        if not self.success_criteria:
            raise ValueError("Success criteria must be defined")
        if not self.baseline_metrics:
            raise ValueError("Baseline metrics must be defined")
        if not (0.5 <= self.confidence_level < 1.0):
            raise ValueError("Confidence level must be between 0.5 and 1.0")
        if self.min_samples < 2:
            raise ValueError("Minimum samples must be at least 2")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for persistence"""
        return {
            "hypothesis_id": self.hypothesis_id,
            "version": self.version,
            "statement": self.statement,
            "success_criteria": self.success_criteria,
            "baseline_metrics": self.baseline_metrics,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "created_by": self.created_by,
            "confidence_level": self.confidence_level,
            "min_samples": self.min_samples,
            "parent_hypothesis_id": self.parent_hypothesis_id,
            "metadata": self.metadata,
        }


@dataclass
class Measurement:
    """
    A collection of measurements for a specific metric during an experiment.
    """
    metric_name: str
    samples: List[float]
    variant: str  # 'A' (baseline) or 'B' (treatment)
    hypothesis_id: str
    collected_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate measurements"""
        if not self.samples:
            raise ValueError("Samples cannot be empty")
        if not all(isinstance(x, (int, float)) for x in self.samples):
            raise ValueError("All samples must be numeric")
        if self.variant not in ['A', 'B']:
            raise ValueError("Variant must be 'A' (baseline) or 'B' (treatment)")

    @property
    def sample_size(self) -> int:
        """Number of samples collected"""
        return len(self.samples)

    @property
    def mean(self) -> float:
        """Mean of samples"""
        return float(np.mean(self.samples))

    @property
    def std(self) -> float:
        """Standard deviation of samples"""
        return float(np.std(self.samples, ddof=1))

    @property
    def median(self) -> float:
        """Median of samples"""
        return float(np.median(self.samples))

    def is_normal(self, alpha: float = 0.05) -> Tuple[bool, float]:
        """
        Test if samples follow normal distribution using Shapiro-Wilk test.

        Returns:
            (is_normal, p_value)
        """
        if len(self.samples) < 3:
            return False, 0.0  # Cannot test normality with < 3 samples

        stat, p_value = stats.shapiro(self.samples)
        is_normal = p_value > alpha
        return is_normal, p_value


@dataclass
class StatisticalResult:
    """
    Result of statistical analysis comparing baseline vs treatment.
    """
    hypothesis_id: str
    metric_name: str
    is_significant: bool  # p < alpha
    p_value: float
    effect_size: float  # Cohen's d or similar
    confidence_interval: Tuple[float, float]  # 95% CI for difference
    baseline_mean: float
    treatment_mean: float
    sample_size_a: int
    sample_size_b: int
    test_used: str  # "t-test", "mann-whitney", etc.
    guardrails_passed: bool
    recommendation: str  # "PROMOTE", "HOLD", "ROLLBACK"
    analysis_timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def improvement_percentage(self) -> float:
        """Calculate percentage improvement from baseline"""
        if self.baseline_mean == 0:
            return 0.0
        return ((self.treatment_mean - self.baseline_mean) / abs(self.baseline_mean)) * 100

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for persistence"""
        return {
            "hypothesis_id": self.hypothesis_id,
            "metric_name": self.metric_name,
            "is_significant": self.is_significant,
            "p_value": self.p_value,
            "effect_size": self.effect_size,
            "confidence_interval": list(self.confidence_interval),
            "baseline_mean": self.baseline_mean,
            "treatment_mean": self.treatment_mean,
            "sample_size_a": self.sample_size_a,
            "sample_size_b": self.sample_size_b,
            "test_used": self.test_used,
            "guardrails_passed": self.guardrails_passed,
            "recommendation": self.recommendation,
            "improvement_percentage": self.improvement_percentage(),
            "analysis_timestamp": self.analysis_timestamp.isoformat(),
            "metadata": self.metadata,
        }


class H0MFramework:
    """
    Production-grade H0M (Hypothesis-Outcome-Measurement) framework.

    Provides rigorous statistical validation following the scientific method:
    1. Hypothesis formulation
    2. Experiment execution
    3. Measurement collection
    4. Statistical analysis
    5. Decision making
    """

    def __init__(self, min_samples: int = 30, confidence_level: float = 0.95):
        """
        Initialize H0M framework.

        Args:
            min_samples: Minimum samples required for statistical validity (default: 30)
            confidence_level: Confidence level for statistical tests (default: 0.95)
        """
        self.min_samples = min_samples
        self.confidence_level = confidence_level
        self.alpha = 1 - confidence_level

    def validate_measurements(
        self,
        measurement_a: Measurement,
        measurement_b: Measurement
    ) -> None:
        """
        Validate that measurements meet minimum requirements.

        Raises:
            ValueError: If measurements don't meet requirements
        """
        # Check sample sizes
        if measurement_a.sample_size < self.min_samples:
            raise ValueError(
                f"Baseline samples ({measurement_a.sample_size}) < "
                f"minimum required ({self.min_samples})"
            )
        if measurement_b.sample_size < self.min_samples:
            raise ValueError(
                f"Treatment samples ({measurement_b.sample_size}) < "
                f"minimum required ({self.min_samples})"
            )

        # Check hypothesis IDs match
        if measurement_a.hypothesis_id != measurement_b.hypothesis_id:
            raise ValueError(
                f"Hypothesis ID mismatch: {measurement_a.hypothesis_id} != "
                f"{measurement_b.hypothesis_id}"
            )

        # Check metric names match
        if measurement_a.metric_name != measurement_b.metric_name:
            raise ValueError(
                f"Metric name mismatch: {measurement_a.metric_name} != "
                f"{measurement_b.metric_name}"
            )

        # Check variants
        if measurement_a.variant != 'A':
            raise ValueError(f"First measurement must be variant 'A', got '{measurement_a.variant}'")
        if measurement_b.variant != 'B':
            raise ValueError(f"Second measurement must be variant 'B', got '{measurement_b.variant}'")

    def analyze(
        self,
        measurement_a: Measurement,
        measurement_b: Measurement,
        guardrail_checks: Optional[Dict[str, bool]] = None
    ) -> StatisticalResult:
        """
        Perform statistical analysis comparing baseline (A) vs treatment (B).

        Steps:
        1. Validate measurements
        2. Test for normality
        3. Choose appropriate statistical test
        4. Calculate p-value and effect size
        5. Compute confidence interval
        6. Make recommendation

        Args:
            measurement_a: Baseline (variant A) measurements
            measurement_b: Treatment (variant B) measurements
            guardrail_checks: Optional dict of guardrail validation results

        Returns:
            StatisticalResult with complete analysis
        """
        # Step 1: Validate
        self.validate_measurements(measurement_a, measurement_b)

        # Step 2: Test normality
        a_normal, a_p = measurement_a.is_normal(self.alpha)
        b_normal, b_p = measurement_b.is_normal(self.alpha)
        both_normal = a_normal and b_normal

        # Step 3: Choose statistical test
        if both_normal:
            # Parametric test: Independent t-test
            t_stat, p_value = stats.ttest_ind(
                measurement_a.samples,
                measurement_b.samples,
                equal_var=False  # Welch's t-test (doesn't assume equal variance)
            )
            test_used = "welch_t_test"
        else:
            # Non-parametric test: Mann-Whitney U
            u_stat, p_value = stats.mannwhitneyu(
                measurement_a.samples,
                measurement_b.samples,
                alternative='two-sided'
            )
            test_used = "mann_whitney_u"

        # Step 4: Calculate effect size (Cohen's d)
        pooled_std = np.sqrt(
            ((measurement_a.sample_size - 1) * measurement_a.std ** 2 +
             (measurement_b.sample_size - 1) * measurement_b.std ** 2) /
            (measurement_a.sample_size + measurement_b.sample_size - 2)
        )
        if pooled_std == 0:
            effect_size = 0.0
        else:
            effect_size = (measurement_b.mean - measurement_a.mean) / pooled_std

        # Step 5: Confidence interval (bootstrap method)
        ci = self._bootstrap_confidence_interval(
            measurement_a.samples,
            measurement_b.samples,
            confidence_level=self.confidence_level
        )

        # Step 6: Guardrail validation
        guardrails_passed = True
        if guardrail_checks is not None:
            guardrails_passed = all(guardrail_checks.values())

        # Step 7: Make recommendation
        is_significant = p_value < self.alpha
        if not guardrails_passed:
            recommendation = "ROLLBACK"
        elif is_significant and effect_size > 0:
            recommendation = "PROMOTE"
        elif is_significant and effect_size < 0:
            recommendation = "ROLLBACK"
        else:
            recommendation = "HOLD"

        return StatisticalResult(
            hypothesis_id=measurement_a.hypothesis_id,
            metric_name=measurement_a.metric_name,
            is_significant=is_significant,
            p_value=p_value,
            effect_size=effect_size,
            confidence_interval=ci,
            baseline_mean=measurement_a.mean,
            treatment_mean=measurement_b.mean,
            sample_size_a=measurement_a.sample_size,
            sample_size_b=measurement_b.sample_size,
            test_used=test_used,
            guardrails_passed=guardrails_passed,
            recommendation=recommendation,
            metadata={
                "a_normal": a_normal,
                "b_normal": b_normal,
                "a_normality_p": a_p,
                "b_normality_p": b_p,
            }
        )

    def _bootstrap_confidence_interval(
        self,
        samples_a: List[float],
        samples_b: List[float],
        confidence_level: float = 0.95,
        n_bootstrap: int = 10000
    ) -> Tuple[float, float]:
        """
        Calculate confidence interval for difference in means using bootstrap.

        Args:
            samples_a: Baseline samples
            samples_b: Treatment samples
            confidence_level: Confidence level (default: 0.95)
            n_bootstrap: Number of bootstrap samples (default: 10000)

        Returns:
            (lower_bound, upper_bound) of confidence interval
        """
        np.random.seed(42)  # For reproducibility
        differences = []

        for _ in range(n_bootstrap):
            # Resample with replacement
            boot_a = np.random.choice(samples_a, size=len(samples_a), replace=True)
            boot_b = np.random.choice(samples_b, size=len(samples_b), replace=True)
            # Calculate difference in means
            diff = np.mean(boot_b) - np.mean(boot_a)
            differences.append(diff)

        # Calculate percentiles
        alpha = 1 - confidence_level
        lower = np.percentile(differences, (alpha / 2) * 100)
        upper = np.percentile(differences, (1 - alpha / 2) * 100)

        return (float(lower), float(upper))

    def multi_metric_analysis(
        self,
        measurements: Dict[str, Tuple[Measurement, Measurement]],
        guardrail_checks: Optional[Dict[str, bool]] = None
    ) -> Dict[str, StatisticalResult]:
        """
        Analyze multiple metrics simultaneously.

        Args:
            measurements: Dict mapping metric_name to (measurement_a, measurement_b)
            guardrail_checks: Optional dict of guardrail validation results

        Returns:
            Dict mapping metric_name to StatisticalResult
        """
        results = {}
        for metric_name, (meas_a, meas_b) in measurements.items():
            results[metric_name] = self.analyze(meas_a, meas_b, guardrail_checks)
        return results

    def format_result_report(self, result: StatisticalResult) -> str:
        """
        Format statistical result as human-readable report.

        Args:
            result: StatisticalResult to format

        Returns:
            Formatted string report
        """
        improvement = result.improvement_percentage()
        direction = "improvement" if improvement > 0 else "regression"

        report = f"""
Statistical Analysis Report
==========================

Hypothesis ID: {result.hypothesis_id}
Metric: {result.metric_name}
Analysis Time: {result.analysis_timestamp.isoformat()}

Results:
--------
Test Used: {result.test_used}
Significance: {'YES' if result.is_significant else 'NO'} (p = {result.p_value:.4f})
Effect Size (Cohen's d): {result.effect_size:.3f}

Measurements:
-------------
Baseline (A):  {result.baseline_mean:.4f} (n = {result.sample_size_a})
Treatment (B): {result.treatment_mean:.4f} (n = {result.sample_size_b})
Difference:    {result.treatment_mean - result.baseline_mean:.4f} ({improvement:+.2f}%)
95% CI:        [{result.confidence_interval[0]:.4f}, {result.confidence_interval[1]:.4f}]

Guardrails: {'PASSED' if result.guardrails_passed else 'FAILED'}

Recommendation: {result.recommendation}
===============================
{'✅ PROMOTE to production' if result.recommendation == 'PROMOTE' else ''}
{'⚠️  HOLD - Inconclusive or no improvement' if result.recommendation == 'HOLD' else ''}
{'❌ ROLLBACK - Regression or guardrail failure' if result.recommendation == 'ROLLBACK' else ''}
"""
        return report.strip()
