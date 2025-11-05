#!/usr/bin/env python3
"""
Statistical Gate: Hypothesis Validation Framework

Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1

Purpose: Implement two-gate validation for hypothesis improvement claims
- Gate 1: Statistical significance (p-value < 0.01)
- Gate 2: Material improvement (effect_size > 0.50)

Both gates MUST PASS for hypothesis to proceed to decision stage.
"""

import logging
import math
from dataclasses import dataclass
from typing import Optional, Dict, Any

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[StatisticalGate] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of statistical gate validation."""
    hypothesis_id: str
    gate_1_pass: bool  # p-value < 0.01
    gate_2_pass: bool  # effect_size > 0.50
    p_value: float
    effect_size: float
    baseline_win_rate: float
    hypothesis_win_rate: float
    sample_size: int
    both_gates_pass: bool  # Gate 1 AND Gate 2

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for logging."""
        return {
            "hypothesis_id": self.hypothesis_id,
            "gate_1_pass": self.gate_1_pass,
            "gate_2_pass": self.gate_2_pass,
            "both_gates_pass": self.both_gates_pass,
            "p_value": f"{self.p_value:.6f}",
            "effect_size": f"{self.effect_size:.4f}",
            "baseline_win_rate": f"{self.baseline_win_rate:.4f}",
            "hypothesis_win_rate": f"{self.hypothesis_win_rate:.4f}",
            "win_rate_improvement": f"{(self.hypothesis_win_rate - self.baseline_win_rate):.4f}",
            "sample_size": self.sample_size
        }


class StatisticalGate:
    """
    Two-gate statistical validation for hypotheses.

    Gate 1 (Statistical Significance):
    - Null hypothesis: hypothesis and baseline have same win rate
    - Alternative: hypothesis has HIGHER win rate
    - Test: Binomial test (proportion test)
    - Threshold: p-value < 0.01 (99% confidence)

    Gate 2 (Material Improvement):
    - Measurement: Cohen's d effect size
    - Threshold: d > 0.50 (medium effect by Cohen's standard)
    - Rationale: Small statistical significance without material improvement not valuable

    Both gates must pass for approval.
    """

    def __init__(self, alpha: float = 0.01, min_effect_size: float = 0.50):
        """
        Initialize statistical gates.

        Args:
            alpha: p-value threshold (default 0.01 for 99% confidence)
            min_effect_size: minimum Cohen's d effect size (default 0.50 for medium effect)
        """
        self.alpha = alpha
        self.min_effect_size = min_effect_size

        logger.info(f"StatisticalGate initialized: alpha={alpha}, min_effect_size={min_effect_size}")

    def validate_hypothesis(
        self,
        hypothesis_id: str,
        baseline_win_rate: float,
        hypothesis_win_rate: float,
        sample_size: int
    ) -> ValidationResult:
        """
        Validate hypothesis against two statistical gates.

        Args:
            hypothesis_id: Hypothesis identifier
            baseline_win_rate: Win rate of baseline strategy (0.0 to 1.0)
            hypothesis_win_rate: Win rate of hypothesis strategy (0.0 to 1.0)
            sample_size: Number of hands played (must be >= 30 for binomial approximation)

        Returns:
            ValidationResult with both gate decisions
        """
        # Validate inputs
        if not (0.0 <= baseline_win_rate <= 1.0):
            raise ValueError(f"baseline_win_rate must be 0.0-1.0, got {baseline_win_rate}")
        if not (0.0 <= hypothesis_win_rate <= 1.0):
            raise ValueError(f"hypothesis_win_rate must be 0.0-1.0, got {hypothesis_win_rate}")
        if sample_size < 30:
            logger.warning(f"Sample size {sample_size} < 30; binomial approximation may be inaccurate")

        # Calculate effect size (Cohen's d for proportions)
        # Formula: (p_hypothesis - p_baseline) / sqrt(p_pooled * (1 - p_pooled))
        effect_size = self._calculate_cohens_d(hypothesis_win_rate, baseline_win_rate)

        # Gate 1: Statistical significance (p-value < alpha)
        p_value = self._calculate_p_value(baseline_win_rate, hypothesis_win_rate, sample_size)
        gate_1_pass = p_value < self.alpha

        # Gate 2: Material improvement (effect_size > threshold)
        gate_2_pass = effect_size > self.min_effect_size

        # Both gates must pass
        both_pass = gate_1_pass and gate_2_pass

        result = ValidationResult(
            hypothesis_id=hypothesis_id,
            gate_1_pass=gate_1_pass,
            gate_2_pass=gate_2_pass,
            p_value=p_value,
            effect_size=effect_size,
            baseline_win_rate=baseline_win_rate,
            hypothesis_win_rate=hypothesis_win_rate,
            sample_size=sample_size,
            both_gates_pass=both_pass
        )

        # Log result
        status = "✅ PASS" if both_pass else "❌ FAIL"
        logger.info(
            f"{status} {hypothesis_id}: Gate1={gate_1_pass} (p={p_value:.6f}), "
            f"Gate2={gate_2_pass} (d={effect_size:.4f}), "
            f"improvement={hypothesis_win_rate - baseline_win_rate:.4f}"
        )

        return result

    @staticmethod
    def _calculate_cohens_d(p1: float, p2: float) -> float:
        """
        Calculate Cohen's d effect size for proportions.

        Formula: d = (p1 - p2) / sqrt(p_pooled * (1 - p_pooled))

        Args:
            p1: First proportion (hypothesis win rate)
            p2: Second proportion (baseline win rate)

        Returns:
            Cohen's d effect size (higher = larger effect)
        """
        p_pooled = (p1 + p2) / 2.0
        denominator = math.sqrt(p_pooled * (1.0 - p_pooled))

        if denominator == 0:
            return 0.0

        cohens_d = (p1 - p2) / denominator
        return cohens_d

    @staticmethod
    def _calculate_p_value(baseline_rate: float, hypothesis_rate: float, sample_size: int) -> float:
        """
        Calculate p-value using binomial test.

        Assumes:
        - We have sample_size hands played under baseline
        - Baseline has win_rate of baseline_rate
        - We're testing if hypothesis_rate is HIGHER than baseline_rate
        - Using binomial approximation (valid for n >= 30)

        Args:
            baseline_rate: Expected win rate under null hypothesis
            hypothesis_rate: Observed win rate in sample
            sample_size: Number of trials

        Returns:
            One-tailed p-value (probability of observing this or more extreme result)
        """
        # Number of successes observed
        observed_successes = int(round(hypothesis_rate * sample_size))

        # Expected successes under null hypothesis
        expected_successes = baseline_rate * sample_size

        # Standard error
        se = math.sqrt(sample_size * baseline_rate * (1.0 - baseline_rate))

        if se == 0:
            return 1.0

        # Z-score (standardized deviation)
        z_score = (observed_successes - expected_successes) / se

        # P-value from standard normal (one-tailed)
        # Using approximation: p ≈ 0.5 * erfc(z / sqrt(2))
        # Call static method directly
        return StatisticalGate._normal_p_value(z_score)

    @staticmethod
    def _normal_p_value(z_score: float) -> float:
        """
        Approximate p-value from z-score using error function.

        For standard normal distribution:
        P(Z > z) = 0.5 * erfc(z / sqrt(2))

        Args:
            z_score: Standardized score

        Returns:
            One-tailed p-value
        """
        # Simple approximation using error function
        # This is accurate for |z| > 1.5
        try:
            # erfc(x) = 1 - erf(x)
            # P(Z > z) = 0.5 * erfc(z / sqrt(2))
            arg = z_score / math.sqrt(2.0)

            # Use math.erf() if available (Python 3.2+)
            p_value = 0.5 * (1.0 + math.erf(arg))

            # Return upper tail probability (1 - CDF)
            return max(0.0, 1.0 - p_value)

        except (ValueError, ZeroDivisionError):
            return 1.0

    def get_gate_thresholds(self) -> Dict[str, Any]:
        """Return current gate thresholds for logging."""
        return {
            "gate_1_p_value_threshold": f"< {self.alpha}",
            "gate_2_effect_size_threshold": f"> {self.min_effect_size}",
            "gate_1_description": "Statistical significance (99% confidence)",
            "gate_2_description": "Material improvement (medium effect)",
            "both_required": "BOTH gates must pass for approval"
        }
