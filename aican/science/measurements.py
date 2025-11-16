"""
H0M Measurement Engine - Statistical Validation Wrapper

Convenience wrapper around h0m_validator.py for easy integration.
"""

from aican.science.h0m_validator import (
    PowerAnalysis,
    SampleStatistics,
    HypothesisTest,
    ValidationResult,
)

__all__ = [
    "H0MMeasurement",
    "StatisticalValidator",
    "PowerAnalysis",
    "SampleStatistics",
    "HypothesisTest",
    "ValidationResult",
]

# Aliases for convenience
H0MMeasurement = HypothesisTest
StatisticalValidator = PowerAnalysis
