"""
[A]iCan Dev Scientific Method Framework

Rapid experimentation with AI-speed iteration and zero-regression guardrails.

Industry patterns integrated from:
- Google Vertex AI
- Meta PyTorch
- AWS SageMaker
- Microsoft Azure MLOps v2
- Anthropic Claude Agent SDK
"""

from .framework import (
    # Core classes
    ScientificMethodFramework,
    ExperimentTracker,
    Hypothesis,
    ExperimentResult,
    ExperimentMetrics,
    ExperimentStatus,

    # Guardrails
    Guardrail,
    GuardrailType,
    RegressionGuardrail,
    DriftDetectionGuardrail,
    StatisticalValidationGuardrail,
)

__version__ = "1.0.0"

__all__ = [
    "ScientificMethodFramework",
    "ExperimentTracker",
    "Hypothesis",
    "ExperimentResult",
    "ExperimentMetrics",
    "ExperimentStatus",
    "Guardrail",
    "GuardrailType",
    "RegressionGuardrail",
    "DriftDetectionGuardrail",
    "StatisticalValidationGuardrail",
]
