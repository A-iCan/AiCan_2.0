"""
Statistical Validation Framework

Implements rigorous statistical testing for experiments following:
- Google's statistics for A/B testing
- Meta's Bayesian optimization approaches
- AWS's statistical guardrails
- Industry-standard hypothesis testing (t-tests, Mann-Whitney U, etc.)
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional

from scipy import stats as scipy_stats

from .config import ADSM_CONFIG


class StatisticalTest(str, Enum):
    """Supported statistical tests."""

    T_TEST = "t_test"  # Parametric: assumes normal distribution
    MANN_WHITNEY_U = "mann_whitney_u"  # Non-parametric: no distribution assumption
    WELCH_T_TEST = "welch_t_test"  # T-test without equal variance assumption
    BOOTSTRAP = "bootstrap"  # Resampling-based


@dataclass
class ValidationResult:
    """Result of statistical validation."""

    test_used: StatisticalTest
    control_mean: float
    treatment_mean: float
    control_std: float
    treatment_std: float
    effect_size: float  # (treatment - control) / control
    p_value: float  # Probability of observing this difference by chance
    is_significant: bool  # p_value < significance_level
    confidence_interval: tuple[float, float]  # 95% CI for effect size
    sample_size: int
    notes: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "test_used": self.test_used.value if isinstance(self.test_used, StatisticalTest) else self.test_used,
            "control_mean": self.control_mean,
            "treatment_mean": self.treatment_mean,
            "control_std": self.control_std,
            "treatment_std": self.treatment_std,
            "effect_size": self.effect_size,
            "p_value": self.p_value,
            "is_significant": self.is_significant,
            "confidence_interval": self.confidence_interval,
            "sample_size": self.sample_size,
            "notes": self.notes,
        }


class StatisticalValidator:
    """
    Statistical validator for A/B testing.

    Implements industry-standard statistical tests with appropriate defaults.

    Best practices:
    - Use t-test for normally distributed data (most metrics)
    - Use Mann-Whitney U for non-normal data (latency, counts)
    - Require n >= 30 for Central Limit Theorem
    - Use α = 0.05 (p < 0.05) as significance threshold
    - Report effect size, not just p-value
    """

    def __init__(self, config: Optional["ADSMConfig"] = None):
        """
        Initialize statistical validator.

        Args:
            config: Optional configuration (uses global if not provided)
        """
        self.config = config or ADSM_CONFIG

    async def validate(
        self,
        control_samples: List[float],
        treatment_samples: List[float],
        expected_direction: str = "increase",  # increase | decrease
        minimum_effect_size: float = 0.05,  # 5% minimum
        test_type: StatisticalTest = StatisticalTest.T_TEST,
    ) -> ValidationResult:
        """
        Validate experiment results using statistical testing.

        Args:
            control_samples: Metrics from control group
            treatment_samples: Metrics from treatment group
            expected_direction: Expected direction of change
            minimum_effect_size: Minimum effect size to consider meaningful
            test_type: Statistical test to use

        Returns:
            ValidationResult with test statistics
        """
        # Validate sample size
        n_control = len(control_samples)
        n_treatment = len(treatment_samples)

        if n_control < self.config.minimum_sample_size or n_treatment < self.config.minimum_sample_size:
            return ValidationResult(
                test_used=test_type,
                control_mean=0.0,
                treatment_mean=0.0,
                control_std=0.0,
                treatment_std=0.0,
                effect_size=0.0,
                p_value=1.0,
                is_significant=False,
                confidence_interval=(0.0, 0.0),
                sample_size=min(n_control, n_treatment),
                notes=f"Insufficient samples: n={min(n_control, n_treatment)}, minimum={self.config.minimum_sample_size}",
            )

        # Calculate descriptive statistics
        import numpy as np
        control_array = np.array(control_samples)
        treatment_array = np.array(treatment_samples)

        control_mean = float(np.mean(control_array))
        treatment_mean = float(np.mean(treatment_array))
        control_std = float(np.std(control_array, ddof=1))
        treatment_std = float(np.std(treatment_array, ddof=1))

        # Calculate effect size (relative change)
        if control_mean != 0:
            effect_size = (treatment_mean - control_mean) / abs(control_mean)
        else:
            effect_size = float("inf") if treatment_mean != 0 else 0.0

        # Run statistical test
        if test_type == StatisticalTest.T_TEST:
            statistic, p_value = scipy_stats.ttest_ind(treatment_array, control_array)
        elif test_type == StatisticalTest.WELCH_T_TEST:
            statistic, p_value = scipy_stats.ttest_ind(
                treatment_array, control_array, equal_var=False
            )
        elif test_type == StatisticalTest.MANN_WHITNEY_U:
            statistic, p_value = scipy_stats.mannwhitneyu(
                treatment_array, control_array, alternative="two-sided"
            )
        else:
            raise ValueError(f"Unsupported test type: {test_type}")

        # Check significance
        is_significant = p_value < self.config.significance_level

        # Calculate 95% confidence interval for effect size
        # Using bootstrap percentile method
        ci_lower, ci_upper = self._bootstrap_ci(
            control_array, treatment_array, n_bootstrap=1000
        )

        # Check if effect is in expected direction
        direction_correct = (
            (expected_direction == "increase" and treatment_mean > control_mean)
            or (expected_direction == "decrease" and treatment_mean < control_mean)
        )

        notes = []
        if not direction_correct:
            notes.append(f"Effect is in opposite direction (expected {expected_direction})")
        if abs(effect_size) < minimum_effect_size:
            notes.append(
                f"Effect size {effect_size:.4f} is below minimum {minimum_effect_size}"
            )

        return ValidationResult(
            test_used=test_type,
            control_mean=control_mean,
            treatment_mean=treatment_mean,
            control_std=control_std,
            treatment_std=treatment_std,
            effect_size=effect_size,
            p_value=float(p_value),
            is_significant=is_significant and direction_correct,
            confidence_interval=(float(ci_lower), float(ci_upper)),
            sample_size=min(n_control, n_treatment),
            notes="; ".join(notes) if notes else "Validation passed",
        )

    def _bootstrap_ci(
        self,
        control: "np.ndarray",
        treatment: "np.ndarray",
        n_bootstrap: int = 1000,
        confidence: float = 0.95,
    ) -> tuple[float, float]:
        """
        Calculate confidence interval using bootstrap resampling.

        Args:
            control: Control samples
            treatment: Treatment samples
            n_bootstrap: Number of bootstrap iterations
            confidence: Confidence level (default 0.95 for 95% CI)

        Returns:
            (lower_bound, upper_bound) tuple
        """
        import numpy as np

        bootstrap_effects = []

        for _ in range(n_bootstrap):
            # Resample with replacement
            control_resample = np.random.choice(control, size=len(control), replace=True)
            treatment_resample = np.random.choice(treatment, size=len(treatment), replace=True)

            # Calculate effect size
            control_mean = np.mean(control_resample)
            treatment_mean = np.mean(treatment_resample)

            if control_mean != 0:
                effect = (treatment_mean - control_mean) / abs(control_mean)
            else:
                effect = 0.0

            bootstrap_effects.append(effect)

        # Calculate percentiles for confidence interval
        alpha = 1.0 - confidence
        lower_percentile = (alpha / 2) * 100
        upper_percentile = (1.0 - alpha / 2) * 100

        ci_lower = np.percentile(bootstrap_effects, lower_percentile)
        ci_upper = np.percentile(bootstrap_effects, upper_percentile)

        return (float(ci_lower), float(ci_upper))

    def calculate_required_sample_size(
        self,
        baseline_mean: float,
        baseline_std: float,
        minimum_detectable_effect: float = 0.05,
        alpha: float = 0.05,
        power: float = 0.80,
    ) -> int:
        """
        Calculate required sample size for experiment.

        Uses standard power analysis formula from statistics.

        Args:
            baseline_mean: Mean of baseline/control
            baseline_std: Standard deviation of baseline/control
            minimum_detectable_effect: Smallest effect we want to detect (e.g., 0.05 = 5%)
            alpha: Type I error rate (false positive)
            power: Statistical power (1 - Type II error rate)

        Returns:
            Required sample size per group
        """
        from scipy.stats import norm

        # Convert effect size to absolute difference
        delta = baseline_mean * minimum_detectable_effect

        # Z-scores for alpha and power
        z_alpha = norm.ppf(1 - alpha / 2)  # Two-tailed test
        z_beta = norm.ppf(power)

        # Standard sample size formula
        n = (2 * (baseline_std ** 2) * ((z_alpha + z_beta) ** 2)) / (delta ** 2)

        return int(math.ceil(n))
