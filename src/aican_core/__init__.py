"""
AiCan Core - Scientific Method Framework

This module provides the [A]iCan Dev Scientific Method (ADSM) framework for
rapid experimentation with AI-speed iteration and zero-regression guardrails.

Based on best practices from:
- Google's A/B testing framework (Exp-Platform)
- Meta's AI experimentation infrastructure
- AWS's feature flags and deployment strategies
- Microsoft's hypothesis-driven development
- Salesforce's CRM experimentation platform

Key Components:
- Experiment: Base class for hypothesis-driven experiments
- ExperimentRegistry: Track and manage experiments
- StatisticalValidator: Validate results with statistical rigor
- GuardrailFramework: Prevent regressions
- MetricsCollector: Collect and analyze metrics
"""

__version__ = "1.0.0"

from .adsm import (
    Experiment,
    ExperimentResult,
    ExperimentStatus,
    Hypothesis,
)
from .experiment_registry import ExperimentRegistry, ExperimentMetadata
from .statistical_validation import (
    StatisticalValidator,
    StatisticalTest,
    ValidationResult,
)
from .guardrails import GuardrailFramework, Guardrail, GuardrailResult
from .metrics import MetricsCollector, Metric, MetricType
from .config import ADSMConfig

__all__ = [
    "Experiment",
    "ExperimentResult",
    "ExperimentStatus",
    "Hypothesis",
    "ExperimentRegistry",
    "ExperimentMetadata",
    "StatisticalValidator",
    "StatisticalTest",
    "ValidationResult",
    "GuardrailFramework",
    "Guardrail",
    "GuardrailResult",
    "MetricsCollector",
    "Metric",
    "MetricType",
    "ADSMConfig",
]
