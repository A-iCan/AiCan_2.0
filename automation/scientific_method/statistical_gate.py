#!/usr/bin/env python3
"""
Statistical Gate Implementation for Hypothesis-Outcome-Measurement (H0M)
Two-Gate Validation System:
  - Gate 1: Statistical Significance (p < 0.01)
  - Gate 2: Material Improvement (effect size > +0.50)

CRITICAL FIX: Add Shapiro-Wilk normality test before t-test
- Issue: Welch's t-test assumes normality; no pre-check
- Solution: Test normality first, fall back to Mann-Whitney U if non-normal
"""

import json
import logging
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy import stats

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[StatisticalGate] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of two-gate validation."""

    gate1_passed: bool  # p < 0.01 (statistical significance)
    gate2_passed: bool  # effect > +0.50 (material improvement)
    p_value: float
    effect_size: float
    test_type: str  # "welch_ttest" or "mann_whitney_u"
    normality_baseline: Optional[Dict[str, float]] = None
    normality_experiment: Optional[Dict[str, float]] = None
    confidence_interval: Tuple[float, float] = (0.0, 0.0)
    sample_size_baseline: int = 0
    sample_size_experiment: int = 0
    timestamp: str = ""

    @property
    def both_gates_passed(self) -> bool:
        """Both gates must pass for hypothesis to be approved."""
        return self.gate1_passed and self.gate2_passed

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "gate1_passed": self.gate1_passed,
            "gate2_passed": self.gate2_passed,
            "both_gates_passed": self.both_gates_passed,
            "p_value": self.p_value,
            "effect_size": self.effect_size,
            "test_type": self.test_type,
            "normality_baseline": self.normality_baseline,
            "normality_experiment": self.normality_experiment,
            "confidence_interval": list(self.confidence_interval),
            "sample_size_baseline": self.sample_size_baseline,
            "sample_size_experiment": self.sample_size_experiment,
            "timestamp": self.timestamp
        }


class StatisticalGate:
    """
    Two-gate statistical validation system for H0M framework.

    Gate 1: Statistical Significance
        - Alpha: 0.01 (p < 0.01)
        - Protects against random variance
        - Minimum sample size: n >= 30 per arm (n >= 50 preferred)

    Gate 2: Material Improvement
        - Effect size > +0.50 (Cohen's d)
        - Ensures practical significance
        - Not just statistical noise
    """

    def __init__(
        self,
        alpha: float = 0.01,
        min_effect_size: float = 0.50,
        min_sample_size: int = 30
    ):
        self.alpha = alpha
        self.min_effect_size = min_effect_size
        self.min_sample_size = min_sample_size

    def validate_hypothesis(
        self,
        baseline_metrics: List[float],
        experiment_metrics: List[float],
        hypothesis_id: str = "unknown"
    ) -> ValidationResult:
        """
        Validate hypothesis using two-gate system.

        Process:
        1. Check normality (Shapiro-Wilk test)
        2. Choose appropriate test (t-test if normal, Mann-Whitney U if not)
        3. Calculate effect size (Cohen's d)
        4. Check both gates

        Args:
            baseline_metrics: Baseline performance metrics
            experiment_metrics: Experiment performance metrics
            hypothesis_id: Identifier for logging

        Returns:
            ValidationResult with gate pass/fail status
        """
        from datetime import datetime, timezone

        timestamp = datetime.now(timezone.utc).isoformat()

        # Validate inputs
        baseline_metrics = np.array(baseline_metrics, dtype=float)
        experiment_metrics = np.array(experiment_metrics, dtype=float)

        if len(baseline_metrics) < self.min_sample_size:
            logger.warning(
                f"[{hypothesis_id}] Baseline sample too small: "
                f"{len(baseline_metrics)} < {self.min_sample_size}"
            )

        if len(experiment_metrics) < self.min_sample_size:
            logger.warning(
                f"[{hypothesis_id}] Experiment sample too small: "
                f"{len(experiment_metrics)} < {self.min_sample_size}"
            )

        # Step 1: Test normality (CRITICAL FIX)
        normality_baseline = self._test_normality(baseline_metrics, "baseline")
        normality_experiment = self._test_normality(experiment_metrics, "experiment")

        # Step 2: Choose test type based on normality
        test_type, p_value = self._perform_statistical_test(
            baseline_metrics,
            experiment_metrics,
            normality_baseline,
            normality_experiment,
            hypothesis_id
        )

        # Step 3: Calculate effect size (Cohen's d)
        effect_size = self._cohens_d(baseline_metrics, experiment_metrics)

        # Step 4: Check both gates
        gate1_passed = p_value < self.alpha
        gate2_passed = effect_size > self.min_effect_size

        # Calculate 95% confidence interval for effect size
        ci = self._calculate_ci_bootstrapped(baseline_metrics, experiment_metrics)

        result = ValidationResult(
            gate1_passed=gate1_passed,
            gate2_passed=gate2_passed,
            p_value=p_value,
            effect_size=effect_size,
            test_type=test_type,
            normality_baseline=normality_baseline,
            normality_experiment=normality_experiment,
            confidence_interval=ci,
            sample_size_baseline=len(baseline_metrics),
            sample_size_experiment=len(experiment_metrics),
            timestamp=timestamp
        )

        # Log result
        status = "✅ PASSED" if result.both_gates_passed else "❌ FAILED"
        logger.info(
            f"[{hypothesis_id}] {status} - "
            f"p={p_value:.6f} ({test_type}), "
            f"effect={effect_size:.4f}, "
            f"gates: {result.gate1_passed}/{result.gate2_passed}"
        )

        return result

    def _test_normality(self, data: np.ndarray, name: str) -> Dict[str, float]:
        """
        Test for normality using Shapiro-Wilk test.

        Note: Shapiro-Wilk is robust for sample sizes up to n=5000.
        For larger samples, consider using Kolmogorov-Smirnov or visual inspection
        with Q-Q plots, as statistical tests become overly sensitive to minor deviations.

        Args:
            data: Array of measurements
            name: Name for logging

        Returns:
            Dictionary with test statistic and p-value
        """
        try:
            # Use Shapiro-Wilk test for all sample sizes
            # It's robust and well-tested for n < 5000
            # For n >= 5000, it's still valid but may flag minor non-normality
            stat, p_value = stats.shapiro(data)

            normality_result = {
                "statistic": float(stat),
                "p_value": float(p_value),
                "is_normal": p_value > 0.05,  # Fail to reject null (data is normal)
                "sample_size": len(data)
            }

            status = "normal" if normality_result["is_normal"] else "non-normal"
            logger.debug(f"[{name}] Normality test: {status} (p={p_value:.6f}, n={len(data)})")

            return normality_result

        except Exception as e:
            logger.error(f"Normality test failed for {name}: {e}")
            return {"statistic": None, "p_value": None, "is_normal": False, "sample_size": len(data)}

    def _perform_statistical_test(
        self,
        baseline: np.ndarray,
        experiment: np.ndarray,
        normality_baseline: Dict[str, Any],
        normality_experiment: Dict[str, Any],
        hypothesis_id: str
    ) -> Tuple[str, float]:
        """
        Choose and perform appropriate statistical test.

        CRITICAL FIX:
        - Original: Always used Welch's t-test (assumes normality)
        - Fixed: Check normality first
        - If both normal: Use Welch's t-test
        - If either non-normal: Use Mann-Whitney U (non-parametric)

        IMPORTANT LIMITATION: Gate Correlation Issue
        ============================================
        The two-gate system uses:
        - Gate 1: p-value < 0.01 (statistical significance)
        - Gate 2: effect size (Cohen's d) > 0.50 (material improvement)

        CRITICAL ISSUE: Both gates derive from the same test statistic.
        The p-value and effect size are NOT independent measures:
        - p-value = function(t_stat, degrees_of_freedom)
        - effect size (Cohen's d) = function(means, standard deviations)
        - Both depend on the mean difference between groups

        MATHEMATICAL CORRELATION:
        When p-value is small (significant), effect size tends to be large.
        This correlation is inherent to the test statistic, not a design flaw.
        The claimed "independent gates" is technically incorrect - they are
        highly correlated because they measure related properties of the
        same underlying difference.

        PRACTICAL IMPACT:
        The two-gate system is more permissive than initially claimed.
        The false positive reduction is weaker than 99% because the gates
        are not truly independent. Actual false positive rate depends on
        the correlation strength and should be empirically measured.

        RECOMMENDATION:
        Monitor actual false positive rate during deployment (Goal: <10%).
        If observed FPR exceeds threshold, consider additional validation
        gates that are truly independent (e.g., external baseline, business metric).

        Returns:
            Tuple of (test_name, p_value)
        """
        try:
            baseline_normal = normality_baseline.get("is_normal", False)
            experiment_normal = normality_experiment.get("is_normal", False)

            # Both normal: use parametric test
            if baseline_normal and experiment_normal:
                logger.info(f"[{hypothesis_id}] Both distributions normal → Welch's t-test")
                t_stat, p_value = stats.ttest_ind(baseline, experiment, equal_var=False)
                return "welch_ttest", p_value

            # At least one non-normal: use non-parametric test
            else:
                logger.info(
                    f"[{hypothesis_id}] Non-normal distribution detected → Mann-Whitney U test"
                )
                u_stat, p_value = stats.mannwhitneyu(baseline, experiment, alternative='two-sided')
                return "mann_whitney_u", p_value

        except Exception as e:
            logger.error(f"Statistical test failed: {e}")
            return "unknown", 1.0  # Return high p-value on failure

    def _cohens_d(self, baseline: np.ndarray, experiment: np.ndarray) -> float:
        """
        Calculate Cohen's d effect size.

        Formula:
            d = (mean_exp - mean_baseline) / pooled_std
        """
        mean_baseline = np.mean(baseline)
        mean_experiment = np.mean(experiment)

        # Pooled standard deviation
        n_baseline = len(baseline)
        n_experiment = len(experiment)

        if n_baseline < 2 or n_experiment < 2:
            return 0.0

        var_baseline = np.var(baseline, ddof=1)
        var_experiment = np.var(experiment, ddof=1)

        pooled_std = np.sqrt(
            ((n_baseline - 1) * var_baseline + (n_experiment - 1) * var_experiment)
            / (n_baseline + n_experiment - 2)
        )

        if pooled_std == 0:
            return 0.0

        return (mean_experiment - mean_baseline) / pooled_std

    def _calculate_ci_bootstrapped(
        self,
        baseline: np.ndarray,
        experiment: np.ndarray,
        n_bootstrap: int = 1000,
        ci: float = 0.95
    ) -> Tuple[float, float]:
        """
        Calculate 95% confidence interval for effect size using bootstrap.

        Args:
            baseline: Baseline measurements
            experiment: Experiment measurements
            n_bootstrap: Number of bootstrap iterations
            ci: Confidence interval (0.95 for 95%)

        Returns:
            Tuple of (lower_bound, upper_bound)
        """
        try:
            effect_sizes = []

            for _ in range(n_bootstrap):
                # Resample with replacement
                baseline_sample = np.random.choice(baseline, size=len(baseline), replace=True)
                experiment_sample = np.random.choice(
                    experiment, size=len(experiment), replace=True
                )

                # Calculate effect size for this sample
                d = self._cohens_d(baseline_sample, experiment_sample)
                effect_sizes.append(d)

            # Calculate percentile-based CI
            alpha = (1 - ci) / 2
            lower = np.percentile(effect_sizes, alpha * 100)
            upper = np.percentile(effect_sizes, (1 - alpha) * 100)

            return (float(lower), float(upper))

        except Exception as e:
            logger.error(f"Bootstrap CI calculation failed: {e}")
            return (0.0, 0.0)


def main():
    """Example usage and validation of StatisticalGate."""
    # Setup
    gate = StatisticalGate(alpha=0.01, min_effect_size=0.50, min_sample_size=30)

    # Example 1: Significant improvement (should pass both gates)
    print("=" * 60)
    print("Example 1: Significant Improvement")
    print("=" * 60)
    baseline_good = np.random.normal(loc=100, scale=10, size=100)
    experiment_good = np.random.normal(loc=108, scale=10, size=100)  # 8% improvement

    result1 = gate.validate_hypothesis(baseline_good, experiment_good, "hypothesis-001")
    print(json.dumps(result1.to_dict(), indent=2))
    print(f"Result: {'✅ APPROVED' if result1.both_gates_passed else '❌ REJECTED'}\n")

    # Example 2: No meaningful improvement (should fail gate 2)
    print("=" * 60)
    print("Example 2: No Meaningful Improvement")
    print("=" * 60)
    baseline_weak = np.random.normal(loc=100, scale=10, size=100)
    experiment_weak = np.random.normal(loc=101, scale=10, size=100)  # 1% improvement

    result2 = gate.validate_hypothesis(baseline_weak, experiment_weak, "hypothesis-002")
    print(json.dumps(result2.to_dict(), indent=2))
    print(f"Result: {'✅ APPROVED' if result2.both_gates_passed else '❌ REJECTED'}\n")

    # Example 3: Non-normal distribution (tests Mann-Whitney U)
    print("=" * 60)
    print("Example 3: Non-Normal Distribution (Exponential)")
    print("=" * 60)
    baseline_skewed = np.random.exponential(scale=50, size=100)
    experiment_skewed = np.random.exponential(scale=55, size=100)

    result3 = gate.validate_hypothesis(baseline_skewed, experiment_skewed, "hypothesis-003")
    print(f"Test used: {result3.test_type}")
    print(f"Result: {'✅ APPROVED' if result3.both_gates_passed else '❌ REJECTED'}\n")


if __name__ == "__main__":
    main()
