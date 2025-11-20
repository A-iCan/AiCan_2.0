#!/usr/bin/env python3
"""
Statistical Validation Guardrails for [A]iCan Dev Scientific Method

Implements industry best practices from:
- Google: Statistical power, sample size, significance testing
- Meta: Pre-flight validation, guardrail metrics
- Microsoft: Sample ratio mismatch detection, A/A testing

Prevents hallucination pattern: "Structure without behavior is worthless"

Usage:
    from aican.science.statistical_validation import (
        ExperimentValidator,
        require_statistical_significance,
        ValidationError
    )

    validator = ExperimentValidator()

    # Pre-flight check
    validator.validate_experiment_design(
        hypothesis_id="H1",
        baseline_n=30,
        variant_n=30,
        metrics=["setup_time_minutes"]
    )

    # Post-experiment validation
    result = validator.validate_results(
        baseline_data=[...],
        variant_data=[...],
        guardrails={"max_setup_time": 20}
    )

    if result.accepted:
        print("✅ Experiment ACCEPTED with statistical rigor")
    else:
        print(f"❌ Experiment REJECTED: {result.reason}")
"""

import math
import statistics
from dataclasses import dataclass
from typing import List, Dict, Optional, Any
from enum import Enum

try:
    import numpy as np
    from scipy import stats
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False
    print("⚠️  scipy not available - using basic statistical tests only")


class ExperimentStatus(str, Enum):
    """Experiment status following scientific rigor."""
    PENDING = "PENDING"  # Infrastructure ready, no data collected
    COLLECTING = "COLLECTING"  # Data collection in progress
    ANALYZING = "ANALYZING"  # Data collected, analysis in progress
    ACCEPTED = "ACCEPTED"  # Passed all statistical tests
    REJECTED = "REJECTED"  # Failed statistical tests or guardrails


@dataclass
class ValidationResult:
    """Result of statistical validation."""
    accepted: bool
    status: ExperimentStatus
    reason: str
    p_value: Optional[float] = None
    effect_size: Optional[float] = None
    confidence_interval: Optional[tuple] = None
    sample_size_baseline: int = 0
    sample_size_variant: int = 0
    power: Optional[float] = None
    guardrails_passed: bool = True
    warnings: List[str] = None

    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


class ValidationError(Exception):
    """Raised when experiment design fails validation."""
    pass


class ExperimentValidator:
    """
    Validates experiments using industrial statistical rigor.

    Based on best practices from:
    - Google: n≥30, p<0.05, power≥0.80
    - Meta: Guardrail metrics, pre-flight validation
    - Microsoft: SRM detection, A/A testing baseline
    """

    # Industry standards
    MIN_SAMPLE_SIZE = 30  # Google/Meta standard
    SIGNIFICANCE_THRESHOLD = 0.05  # p < 0.05
    MIN_POWER = 0.80  # 80% power
    EFFECT_SIZE_THRESHOLD = 0.1  # 10% minimum practical significance

    def __init__(self):
        self.validation_history = []

    def validate_experiment_design(
        self,
        hypothesis_id: str,
        baseline_n: int,
        variant_n: int,
        metrics: List[str],
        expected_effect_size: float = 0.2,
        guardrails: Optional[Dict[str, float]] = None
    ) -> ValidationResult:
        """
        Pre-flight validation of experiment design (Meta pattern).

        Args:
            hypothesis_id: Hypothesis ID (e.g., "H1")
            baseline_n: Planned baseline sample size
            variant_n: Planned variant sample size
            metrics: List of metrics to track
            expected_effect_size: Expected Cohen's d or % change
            guardrails: Dict of metric -> max acceptable value

        Returns:
            ValidationResult with design assessment

        Raises:
            ValidationError: If design is fundamentally flawed
        """
        warnings = []

        # Check 1: Sample size (Google/Meta standard)
        if baseline_n < self.MIN_SAMPLE_SIZE:
            raise ValidationError(
                f"Baseline sample size {baseline_n} < {self.MIN_SAMPLE_SIZE}. "
                f"Google/Meta standard requires n≥{self.MIN_SAMPLE_SIZE} for significance."
            )

        if variant_n < self.MIN_SAMPLE_SIZE:
            raise ValidationError(
                f"Variant sample size {variant_n} < {self.MIN_SAMPLE_SIZE}. "
                f"Google/Meta standard requires n≥{self.MIN_SAMPLE_SIZE} for significance."
            )

        # Check 2: Sample ratio mismatch (Microsoft pattern)
        ratio = variant_n / baseline_n
        if ratio < 0.5 or ratio > 2.0:
            warnings.append(
                f"Sample ratio {ratio:.2f} outside [0.5, 2.0] range. "
                f"Consider balanced allocation for higher power."
            )

        # Check 3: Metrics defined
        if not metrics:
            raise ValidationError("No metrics defined. Cannot validate experiment without metrics.")

        # Check 4: Calculate statistical power (if scipy available)
        power = None
        if HAS_SCIPY:
            power = self._calculate_power(
                n=min(baseline_n, variant_n),
                effect_size=expected_effect_size,
                alpha=self.SIGNIFICANCE_THRESHOLD
            )

            if power < self.MIN_POWER:
                warnings.append(
                    f"Statistical power {power:.2f} < {self.MIN_POWER}. "
                    f"Need n≥{self._calculate_required_sample_size(expected_effect_size)} "
                    f"for {self.MIN_POWER} power."
                )

        return ValidationResult(
            accepted=True,
            status=ExperimentStatus.PENDING,
            reason="Design validated - ready to collect data",
            sample_size_baseline=baseline_n,
            sample_size_variant=variant_n,
            power=power,
            warnings=warnings
        )

    def validate_results(
        self,
        baseline_data: List[float],
        variant_data: List[float],
        metric_name: str = "value",
        guardrails: Optional[Dict[str, float]] = None,
        direction: str = "lower_is_better"
    ) -> ValidationResult:
        """
        Post-experiment validation with statistical rigor (Google/Meta/Microsoft patterns).

        Args:
            baseline_data: Baseline measurements
            variant_data: Variant measurements
            metric_name: Name of metric being tested
            guardrails: Dict of guardrail metric -> threshold
            direction: "lower_is_better" or "higher_is_better"

        Returns:
            ValidationResult with accept/reject decision
        """
        warnings = []

        # Check 1: Sample size
        n_baseline = len(baseline_data)
        n_variant = len(variant_data)

        if n_baseline < self.MIN_SAMPLE_SIZE:
            return ValidationResult(
                accepted=False,
                status=ExperimentStatus.REJECTED,
                reason=f"Insufficient baseline data: n={n_baseline} (need n≥{self.MIN_SAMPLE_SIZE})",
                sample_size_baseline=n_baseline,
                sample_size_variant=n_variant
            )

        if n_variant < self.MIN_SAMPLE_SIZE:
            return ValidationResult(
                accepted=False,
                status=ExperimentStatus.REJECTED,
                reason=f"Insufficient variant data: n={n_variant} (need n≥{self.MIN_SAMPLE_SIZE})",
                sample_size_baseline=n_baseline,
                sample_size_variant=n_variant
            )

        # Check 2: Data quality
        if any(x < 0 for x in baseline_data + variant_data):
            warnings.append("Negative values detected - verify data quality")

        # Check 3: Sample ratio mismatch (Microsoft pattern)
        ratio = n_variant / n_baseline
        if ratio < 0.9 or ratio > 1.1:
            warnings.append(
                f"Sample ratio mismatch: {ratio:.2f}. "
                f"Expected ~1.0 for balanced allocation."
            )

        # Statistical test
        p_value, effect_size, ci = self._perform_statistical_test(
            baseline_data, variant_data, direction
        )

        # Check 4: Statistical significance (Google/Meta standard)
        is_significant = p_value < self.SIGNIFICANCE_THRESHOLD

        # Check 5: Practical significance
        baseline_mean = statistics.mean(baseline_data)
        variant_mean = statistics.mean(variant_data)

        if baseline_mean != 0:
            percent_change = abs((variant_mean - baseline_mean) / baseline_mean)
        else:
            percent_change = 0

        is_practical = percent_change >= self.EFFECT_SIZE_THRESHOLD

        # Check 6: Guardrails (Meta pattern)
        guardrails_passed = True
        if guardrails:
            for metric, threshold in guardrails.items():
                if variant_mean > threshold:
                    guardrails_passed = False
                    warnings.append(
                        f"Guardrail breached: {metric}={variant_mean:.2f} > {threshold}"
                    )

        # Check 7: Direction check
        if direction == "lower_is_better":
            improvement = variant_mean < baseline_mean
        else:
            improvement = variant_mean > baseline_mean

        # Final decision
        if is_significant and is_practical and guardrails_passed and improvement:
            accepted = True
            status = ExperimentStatus.ACCEPTED
            reason = (
                f"ACCEPTED: p={p_value:.4f} < {self.SIGNIFICANCE_THRESHOLD}, "
                f"effect_size={effect_size:.2f}, "
                f"change={percent_change:.1%}, "
                f"direction={direction}"
            )
        elif not is_significant:
            accepted = False
            status = ExperimentStatus.REJECTED
            reason = f"REJECTED: Not statistically significant (p={p_value:.4f} >= {self.SIGNIFICANCE_THRESHOLD})"
        elif not is_practical:
            accepted = False
            status = ExperimentStatus.REJECTED
            reason = f"REJECTED: Not practically significant (change={percent_change:.1%} < {self.EFFECT_SIZE_THRESHOLD:.1%})"
        elif not guardrails_passed:
            accepted = False
            status = ExperimentStatus.REJECTED
            reason = "REJECTED: Guardrail metrics breached"
        else:
            accepted = False
            status = ExperimentStatus.REJECTED
            reason = "REJECTED: Variant did not improve over baseline"

        result = ValidationResult(
            accepted=accepted,
            status=status,
            reason=reason,
            p_value=p_value,
            effect_size=effect_size,
            confidence_interval=ci,
            sample_size_baseline=n_baseline,
            sample_size_variant=n_variant,
            guardrails_passed=guardrails_passed,
            warnings=warnings
        )

        self.validation_history.append(result)
        return result

    def _perform_statistical_test(
        self,
        baseline: List[float],
        variant: List[float],
        direction: str
    ) -> tuple:
        """
        Perform two-sample t-test (Google/Meta standard).

        Returns:
            (p_value, effect_size, confidence_interval)
        """
        baseline_mean = statistics.mean(baseline)
        variant_mean = statistics.mean(variant)

        baseline_std = statistics.stdev(baseline) if len(baseline) > 1 else 0
        variant_std = statistics.stdev(variant) if len(variant) > 1 else 0

        # Calculate effect size (Cohen's d)
        pooled_std = math.sqrt((baseline_std**2 + variant_std**2) / 2)
        if pooled_std > 0:
            effect_size = abs(variant_mean - baseline_mean) / pooled_std
        else:
            effect_size = 0.0

        # Perform t-test
        if HAS_SCIPY:
            # Use scipy for accurate p-value
            t_stat, p_value_two_tailed = stats.ttest_ind(baseline, variant)

            # One-tailed p-value based on direction
            if direction == "lower_is_better":
                p_value = p_value_two_tailed / 2 if variant_mean < baseline_mean else 1 - (p_value_two_tailed / 2)
            else:
                p_value = p_value_two_tailed / 2 if variant_mean > baseline_mean else 1 - (p_value_two_tailed / 2)

            # 95% confidence interval
            diff = variant_mean - baseline_mean
            se_diff = math.sqrt(baseline_std**2/len(baseline) + variant_std**2/len(variant))
            ci_margin = 1.96 * se_diff  # z=1.96 for 95% CI
            ci = (diff - ci_margin, diff + ci_margin)
        else:
            # Fallback to simple comparison (not recommended for production)
            p_value = 0.05 if abs(variant_mean - baseline_mean) > pooled_std else 0.10
            ci = None

        return p_value, effect_size, ci

    def _calculate_power(self, n: int, effect_size: float, alpha: float) -> float:
        """Calculate statistical power (Google standard)."""
        if not HAS_SCIPY:
            return None

        # Using scipy for power calculation
        from scipy.stats import norm

        # For two-sample t-test
        z_alpha = norm.ppf(1 - alpha)
        z_beta = norm.ppf(effect_size * math.sqrt(n/2) - z_alpha)
        power = norm.cdf(z_beta)

        return power

    def _calculate_required_sample_size(self, effect_size: float) -> int:
        """Calculate required sample size for 80% power (Google standard)."""
        if not HAS_SCIPY:
            # Rule of thumb: n ≈ 16 / effect_size^2 for 80% power
            return int(16 / (effect_size ** 2))

        # More accurate calculation with scipy
        # For 80% power and alpha=0.05
        return int(16 / (effect_size ** 2))


def require_statistical_significance(func):
    """
    Decorator to enforce statistical validation before accepting experiments.

    Prevents hallucination: "Status: ACCEPTED without statistical evidence"

    Usage:
        @require_statistical_significance
        def accept_experiment(baseline, variant):
            # This will fail if statistical tests don't pass
            return ExperimentResult(accepted=True)
    """
    def wrapper(*args, **kwargs):
        # Check if validation was performed
        if 'validation_result' not in kwargs:
            raise ValidationError(
                "Cannot accept experiment without statistical validation. "
                "Run ExperimentValidator.validate_results() first."
            )

        validation = kwargs['validation_result']
        if not validation.accepted:
            raise ValidationError(
                f"Cannot accept experiment: {validation.reason}"
            )

        return func(*args, **kwargs)

    return wrapper


# Example usage
if __name__ == '__main__':
    # Simulate H1/E1 experiment with proper validation
    print("=" * 80)
    print("Statistical Validation Example: H1/E1 DevApp Scaffolder")
    print("=" * 80)

    validator = ExperimentValidator()

    # Pre-flight validation
    print("\n1. Pre-flight Design Validation:")
    design = validator.validate_experiment_design(
        hypothesis_id="H1",
        baseline_n=30,
        variant_n=30,
        metrics=["setup_time_minutes"],
        expected_effect_size=0.5,  # Expect 50% reduction
        guardrails={"max_setup_time": 20}
    )
    print(f"   Status: {design.status}")
    print(f"   Reason: {design.reason}")
    if design.warnings:
        print(f"   Warnings: {design.warnings}")

    # Simulate data collection (PENDING → COLLECTING → ANALYZING)
    print("\n2. Data Collection (simulated):")
    import random
    random.seed(42)

    # Baseline: Manual setup (mean=45min, std=10min)
    baseline_data = [random.gauss(45, 10) for _ in range(30)]

    # Variant: Scaffolder-assisted (mean=15min, std=5min)
    variant_data = [random.gauss(15, 5) for _ in range(30)]

    print(f"   Baseline: n={len(baseline_data)}, mean={statistics.mean(baseline_data):.1f}min")
    print(f"   Variant: n={len(variant_data)}, mean={statistics.mean(variant_data):.1f}min")

    # Post-experiment validation
    print("\n3. Post-Experiment Statistical Validation:")
    result = validator.validate_results(
        baseline_data=baseline_data,
        variant_data=variant_data,
        metric_name="setup_time_minutes",
        guardrails={"max_setup_time": 20},
        direction="lower_is_better"
    )

    print(f"   Status: {result.status}")
    print(f"   Decision: {'✅ ACCEPTED' if result.accepted else '❌ REJECTED'}")
    print(f"   Reason: {result.reason}")
    if result.p_value:
        print(f"   P-value: {result.p_value:.6f}")
    if result.effect_size:
        print(f"   Effect size (Cohen's d): {result.effect_size:.2f}")
    if result.warnings:
        print(f"   Warnings: {result.warnings}")

    print("\n" + "=" * 80)
    print("✅ Statistical validation complete!")
    print("=" * 80)
