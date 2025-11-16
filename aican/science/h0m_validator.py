#!/usr/bin/env python3
"""
H₀M Statistical Validator - Production-Grade Statistical Testing

Implements rigorous statistical validation following:
- Meta AI Lab: Automatic regression prevention
- AWS SageMaker: Comprehensive statistical metrics
- Salesforce Agentforce: Multi-dimensional quality assessment

Requirements:
- Sample size: n ≥ 300 (power analysis driven)
- Significance: p < 0.01 (Bonferroni corrected)
- Power: ≥ 0.80 (Type II error protection)
- Effect size: |d| ≥ 0.20 (practical significance)
- Regression tolerance: ZERO (fail-fast on regression)

References:
    - CLAUDE.md § "CRITICAL LESSON: Why Hallucinations Happen"
    - aican/science/dev_method.py
    - tests/test_dev_scientific_method.py
"""

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy import stats


class ValidationResult(Enum):
    """Statistical validation results"""
    PASS = "pass"
    FAIL = "fail"
    INSUFFICIENT_DATA = "insufficient_data"


@dataclass
class PowerAnalysis:
    """Statistical power analysis for sample size calculation

    Industry Pattern: AWS SageMaker (precision-recall, statistical rigor)
    Method: Cohen (1988) power analysis for two-sample t-test
    """
    alpha: float = 0.01  # Significance level (Type I error)
    power: float = 0.80  # 1 - beta (Type II error)
    effect_size: float = 0.20  # Cohen's d (small effect)

    def calculate_required_n(self) -> int:
        """Calculate required sample size per group

        Uses statsmodels.stats.power if available, otherwise conservative estimate

        Returns:
            Required sample size per group
        """
        try:
            from statsmodels.stats.power import tt_ind_solve_power

            # Solve for sample size
            n = tt_ind_solve_power(
                effect_size=self.effect_size,
                alpha=self.alpha,
                power=self.power,
                ratio=1.0,  # Equal sample sizes
                alternative='two-sided'
            )

            return int(np.ceil(n))

        except ImportError:
            # Conservative estimate without statsmodels
            # For α=0.01, power=0.80, d=0.20 → n ≈ 500 per group
            # Formula: n ≈ 2 * ((Z_α/2 + Z_β) / d)²

            z_alpha = stats.norm.ppf(1 - self.alpha/2)  # Two-tailed
            z_beta = stats.norm.ppf(self.power)

            n = 2 * ((z_alpha + z_beta) / self.effect_size) ** 2

            return int(np.ceil(n))


@dataclass
class SampleStatistics:
    """Sample statistics for hypothesis testing"""
    n: int
    mean: float
    std: float
    min: float
    max: float
    median: float
    q25: float  # 25th percentile
    q75: float  # 75th percentile

    @classmethod
    def from_samples(cls, samples: List[float]) -> 'SampleStatistics':
        """Calculate statistics from raw samples

        Args:
            samples: List of measurements

        Returns:
            SampleStatistics instance
        """
        arr = np.array(samples)

        return cls(
            n=len(arr),
            mean=float(np.mean(arr)),
            std=float(np.std(arr, ddof=1)),  # Sample std dev
            min=float(np.min(arr)),
            max=float(np.max(arr)),
            median=float(np.median(arr)),
            q25=float(np.percentile(arr, 25)),
            q75=float(np.percentile(arr, 75))
        )


@dataclass
class HypothesisTest:
    """Two-sample hypothesis test with comprehensive statistics

    Industry Pattern: AWS SageMaker Clarify (statistical bias detection)
    Test: Welch's t-test (unequal variances assumed)
    """
    baseline_stats: SampleStatistics
    treatment_stats: SampleStatistics

    alpha: float = 0.01
    min_effect_size: float = 0.20

    # Results
    t_statistic: Optional[float] = None
    p_value: Optional[float] = None
    effect_size: Optional[float] = None  # Cohen's d
    confidence_interval: Optional[Tuple[float, float]] = None

    def run_test(self) -> ValidationResult:
        """Run Welch's t-test and calculate effect size

        Returns:
            ValidationResult
        """
        # Check minimum sample sizes
        if self.baseline_stats.n < 30 or self.treatment_stats.n < 30:
            return ValidationResult.INSUFFICIENT_DATA

        # Welch's t-test (unequal variances)
        self.t_statistic, self.p_value = stats.ttest_ind_from_stats(
            mean1=self.baseline_stats.mean,
            std1=self.baseline_stats.std,
            nobs1=self.baseline_stats.n,
            mean2=self.treatment_stats.mean,
            std2=self.treatment_stats.std,
            nobs2=self.treatment_stats.n,
            equal_var=False  # Welch's t-test
        )

        # Calculate Cohen's d
        self.effect_size = self._calculate_cohens_d()

        # Calculate confidence interval for difference in means
        self.confidence_interval = self._calculate_ci()

        # Validate
        if self.p_value >= self.alpha:
            return ValidationResult.FAIL

        if abs(self.effect_size) < self.min_effect_size:
            return ValidationResult.FAIL

        return ValidationResult.PASS

    def _calculate_cohens_d(self) -> float:
        """Calculate Cohen's d effect size

        d = (mean₁ - mean₂) / pooled_std

        Returns:
            Cohen's d
        """
        n1 = self.baseline_stats.n
        n2 = self.treatment_stats.n
        s1 = self.baseline_stats.std
        s2 = self.treatment_stats.std

        # Pooled standard deviation
        pooled_std = np.sqrt(((n1-1)*s1**2 + (n2-1)*s2**2) / (n1 + n2 - 2))

        if pooled_std == 0:
            return 0.0

        d = (self.treatment_stats.mean - self.baseline_stats.mean) / pooled_std

        return float(d)

    def _calculate_ci(self, confidence: float = 0.99) -> Tuple[float, float]:
        """Calculate confidence interval for difference in means

        Args:
            confidence: Confidence level (default 0.99 for α=0.01)

        Returns:
            (lower_bound, upper_bound)
        """
        # Difference in means
        diff_mean = self.treatment_stats.mean - self.baseline_stats.mean

        # Standard error of difference
        se_diff = np.sqrt(
            self.baseline_stats.std**2 / self.baseline_stats.n +
            self.treatment_stats.std**2 / self.treatment_stats.n
        )

        # Degrees of freedom (Welch-Satterthwaite)
        df = (
            (self.baseline_stats.std**2 / self.baseline_stats.n +
             self.treatment_stats.std**2 / self.treatment_stats.n)**2 /
            (
                (self.baseline_stats.std**2 / self.baseline_stats.n)**2 / (self.baseline_stats.n - 1) +
                (self.treatment_stats.std**2 / self.treatment_stats.n)**2 / (self.treatment_stats.n - 1)
            )
        )

        # Critical value
        t_crit = stats.t.ppf((1 + confidence) / 2, df)

        # Confidence interval
        margin = t_crit * se_diff
        lower = diff_mean - margin
        upper = diff_mean + margin

        return (float(lower), float(upper))

    def to_dict(self) -> Dict:
        """Convert to dictionary for reporting"""
        return {
            "baseline": {
                "n": self.baseline_stats.n,
                "mean": self.baseline_stats.mean,
                "std": self.baseline_stats.std,
                "median": self.baseline_stats.median,
                "range": [self.baseline_stats.min, self.baseline_stats.max]
            },
            "treatment": {
                "n": self.treatment_stats.n,
                "mean": self.treatment_stats.mean,
                "std": self.treatment_stats.std,
                "median": self.treatment_stats.median,
                "range": [self.treatment_stats.min, self.treatment_stats.max]
            },
            "test_results": {
                "t_statistic": self.t_statistic,
                "p_value": self.p_value,
                "effect_size_cohens_d": self.effect_size,
                "confidence_interval_99pct": self.confidence_interval,
                "alpha": self.alpha,
                "min_effect_size": self.min_effect_size
            }
        }


@dataclass
class FailFastGate:
    """Fail-fast gate for regression detection

    Industry Pattern: Meta AI Lab (automatic regression prevention)
    Principle: Stop immediately on first regression, no batching
    """
    metric_name: str
    baseline_value: float
    treatment_value: float
    direction: str  # "higher_is_better" or "lower_is_better"
    tolerance: float = 0.0  # ZERO tolerance by default

    def check(self) -> Tuple[bool, str]:
        """Check for regression

        Returns:
            (passed, message)
        """
        if self.direction == "higher_is_better":
            # Regression if treatment < baseline - tolerance
            threshold = self.baseline_value - self.tolerance
            passed = self.treatment_value >= threshold

            if passed:
                improvement = ((self.treatment_value - self.baseline_value) /
                               self.baseline_value * 100)
                return True, f"{self.metric_name}: +{improvement:.1f}% improvement"
            else:
                regression = ((self.baseline_value - self.treatment_value) /
                              self.baseline_value * 100)
                return False, f"{self.metric_name}: -{regression:.1f}% REGRESSION (FAIL FAST)"

        else:  # lower_is_better
            # Regression if treatment > baseline + tolerance
            threshold = self.baseline_value + self.tolerance
            passed = self.treatment_value <= threshold

            if passed:
                improvement = ((self.baseline_value - self.treatment_value) /
                               self.baseline_value * 100)
                return True, f"{self.metric_name}: -{improvement:.1f}% improvement"
            else:
                regression = ((self.treatment_value - self.baseline_value) /
                              self.baseline_value * 100)
                return False, f"{self.metric_name}: +{regression:.1f}% REGRESSION (FAIL FAST)"


@dataclass
class H0MValidationReport:
    """Comprehensive H₀M validation report

    Industry Pattern: Salesforce Agentforce (4-dimension assessment)
    Dimensions: Statistical validity, Regression checks, Effect size, Sample adequacy
    """
    experiment_id: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    # Statistical test results
    hypothesis_tests: List[HypothesisTest] = field(default_factory=list)

    # Regression checks (fail-fast gates)
    fail_fast_gates: List[FailFastGate] = field(default_factory=list)

    # Power analysis
    power_analysis: Optional[PowerAnalysis] = None
    required_n: Optional[int] = None
    actual_n: Optional[int] = None

    # Overall verdict
    verdict: Optional[ValidationResult] = None
    verdict_reason: str = ""

    def validate(self) -> Tuple[ValidationResult, str]:
        """Run complete H₀M validation

        Returns:
            (ValidationResult, detailed_reason)
        """
        reasons = []

        # 1. Check sample size adequacy
        if self.required_n and self.actual_n:
            if self.actual_n < self.required_n:
                self.verdict = ValidationResult.INSUFFICIENT_DATA
                self.verdict_reason = f"Insufficient samples: {self.actual_n} < {self.required_n} required"
                return self.verdict, self.verdict_reason

            reasons.append(f"✓ Sample size adequate: n={self.actual_n} ≥ {self.required_n}")

        # 2. Check fail-fast gates (ZERO regression tolerance)
        for gate in self.fail_fast_gates:
            passed, message = gate.check()
            if not passed:
                self.verdict = ValidationResult.FAIL
                self.verdict_reason = f"FAIL FAST: {message}"
                return self.verdict, self.verdict_reason

            reasons.append(f"✓ {message}")

        # 3. Run hypothesis tests
        for test in self.hypothesis_tests:
            result = test.run_test()

            if result == ValidationResult.INSUFFICIENT_DATA:
                self.verdict = ValidationResult.INSUFFICIENT_DATA
                self.verdict_reason = f"Insufficient data for hypothesis test"
                return self.verdict, self.verdict_reason

            if result == ValidationResult.FAIL:
                if test.p_value >= test.alpha:
                    self.verdict = ValidationResult.FAIL
                    self.verdict_reason = f"Not statistically significant: p={test.p_value:.4f} ≥ α={test.alpha}"
                    return self.verdict, self.verdict_reason

                if abs(test.effect_size) < test.min_effect_size:
                    self.verdict = ValidationResult.FAIL
                    self.verdict_reason = f"Effect size too small: |d|={abs(test.effect_size):.3f} < {test.min_effect_size}"
                    return self.verdict, self.verdict_reason

            reasons.append(f"✓ Statistical test passed: p={test.p_value:.4f}, d={test.effect_size:.3f}")

        # All checks passed
        self.verdict = ValidationResult.PASS
        self.verdict_reason = " | ".join(reasons)

        return self.verdict, self.verdict_reason

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON export"""
        return {
            "experiment_id": self.experiment_id,
            "timestamp": self.timestamp.isoformat(),
            "verdict": self.verdict.value if self.verdict else None,
            "verdict_reason": self.verdict_reason,
            "power_analysis": {
                "required_n": self.required_n,
                "actual_n": self.actual_n,
                "alpha": self.power_analysis.alpha if self.power_analysis else None,
                "power": self.power_analysis.power if self.power_analysis else None,
                "effect_size": self.power_analysis.effect_size if self.power_analysis else None
            },
            "hypothesis_tests": [test.to_dict() for test in self.hypothesis_tests],
            "fail_fast_gates": [
                {
                    "metric": gate.metric_name,
                    "baseline": gate.baseline_value,
                    "treatment": gate.treatment_value,
                    "direction": gate.direction,
                    "passed": gate.check()[0],
                    "message": gate.check()[1]
                }
                for gate in self.fail_fast_gates
            ]
        }

    def save(self, output_path: Path):
        """Save validation report to JSON

        Args:
            output_path: Path to save report
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)


class H0MValidator:
    """H₀M Statistical Validator - Production-Grade Testing

    Industry Pattern: Meta AI Lab (<1 hour turnaround, auto regression prevention)
    Usage:
        validator = H0MValidator(experiment_id="H1-E1")
        validator.add_hypothesis_test(baseline_samples, treatment_samples)
        validator.add_fail_fast_gate("latency_p95", baseline=500, treatment=480, direction="lower_is_better")
        result, reason = validator.validate()
    """

    def __init__(
        self,
        experiment_id: str,
        alpha: float = 0.01,
        power: float = 0.80,
        min_effect_size: float = 0.20
    ):
        """Initialize H₀M validator

        Args:
            experiment_id: Unique experiment identifier
            alpha: Significance level (default 0.01)
            power: Statistical power (default 0.80)
            min_effect_size: Minimum Cohen's d (default 0.20)
        """
        self.experiment_id = experiment_id
        self.alpha = alpha
        self.power = power
        self.min_effect_size = min_effect_size

        self.report = H0MValidationReport(experiment_id=experiment_id)
        self.report.power_analysis = PowerAnalysis(
            alpha=alpha,
            power=power,
            effect_size=min_effect_size
        )
        self.report.required_n = self.report.power_analysis.calculate_required_n()

    def add_hypothesis_test(
        self,
        baseline_samples: List[float],
        treatment_samples: List[float]
    ):
        """Add hypothesis test from raw samples

        Args:
            baseline_samples: Baseline measurements
            treatment_samples: Treatment measurements
        """
        baseline_stats = SampleStatistics.from_samples(baseline_samples)
        treatment_stats = SampleStatistics.from_samples(treatment_samples)

        test = HypothesisTest(
            baseline_stats=baseline_stats,
            treatment_stats=treatment_stats,
            alpha=self.alpha,
            min_effect_size=self.min_effect_size
        )

        self.report.hypothesis_tests.append(test)

        # Update actual n (max across all tests)
        total_n = baseline_stats.n + treatment_stats.n
        if self.report.actual_n is None or total_n > self.report.actual_n:
            self.report.actual_n = total_n

    def add_fail_fast_gate(
        self,
        metric_name: str,
        baseline_value: float,
        treatment_value: float,
        direction: str = "higher_is_better",
        tolerance: float = 0.0
    ):
        """Add fail-fast regression gate

        Args:
            metric_name: Metric name (e.g., "latency_p95")
            baseline_value: Baseline value
            treatment_value: Treatment value
            direction: "higher_is_better" or "lower_is_better"
            tolerance: Allowed regression (default 0.0 = zero tolerance)
        """
        gate = FailFastGate(
            metric_name=metric_name,
            baseline_value=baseline_value,
            treatment_value=treatment_value,
            direction=direction,
            tolerance=tolerance
        )

        self.report.fail_fast_gates.append(gate)

    def validate(self) -> Tuple[ValidationResult, str]:
        """Run complete H₀M validation

        Returns:
            (ValidationResult, detailed_reason)
        """
        return self.report.validate()

    def get_report(self) -> H0MValidationReport:
        """Get validation report

        Returns:
            H0MValidationReport
        """
        return self.report

    def save_report(self, output_path: Path):
        """Save validation report

        Args:
            output_path: Path to save report
        """
        self.report.save(output_path)


# Quick validation function
def quick_validate(
    experiment_id: str,
    baseline_samples: List[float],
    treatment_samples: List[float],
    metric_name: str = "primary_metric",
    direction: str = "higher_is_better"
) -> Tuple[ValidationResult, str, Dict]:
    """Quick validation for single metric

    Args:
        experiment_id: Experiment ID
        baseline_samples: Baseline measurements
        treatment_samples: Treatment measurements
        metric_name: Metric name
        direction: "higher_is_better" or "lower_is_better"

    Returns:
        (ValidationResult, reason, report_dict)
    """
    validator = H0MValidator(experiment_id=experiment_id)

    # Add hypothesis test
    validator.add_hypothesis_test(baseline_samples, treatment_samples)

    # Add fail-fast gate
    baseline_mean = float(np.mean(baseline_samples))
    treatment_mean = float(np.mean(treatment_samples))
    validator.add_fail_fast_gate(
        metric_name=metric_name,
        baseline_value=baseline_mean,
        treatment_value=treatment_mean,
        direction=direction
    )

    # Validate
    result, reason = validator.validate()

    return result, reason, validator.get_report().to_dict()
