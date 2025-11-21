"""AiCan Dev Scientific Method Framework

Neural network-inspired rapid experimentation system with automatic pruning and zero regression.

Core Components:
- Hypothesis Generation: Generate testable hypotheses using H0M framework
- Rapid Experimentation: Test hypotheses at AI-speed with automated benchmarks
- Metrics Collection: Track golden signals (RED) + custom metrics
- Pruning System: Automatically reject failing experiments (no regression)
- Integration Pipeline: Promote validated experiments to production
- Guardrails: Quality gates, regression detection, rollback automation

Principle: Generate many hypotheses → test rapidly → keep what works → prune what doesn't
Result: Exponential progress with zero regression
"""

from aican.dev_science_method.hypothesis_system import HypothesisGenerator, HypothesisValidator
from aican.dev_science_method.experimentation import ExperimentRunner, ExperimentTracker
from aican.dev_science_method.metrics_engine import MetricsCollector, GoldenSignals
from aican.dev_science_method.pruning_system import AutomaticPruner, RegressionDetector
from aican.dev_science_method.integration_pipeline import IntegrationPipeline, ValidationGate
from aican.dev_science_method.guardrails import (
    GuardrailEngine,
    GuardrailSeverity,
    GuardrailAction,
    Guardrail,
    BaselineGuardrail,
    RegressionGuardrail,
    ValidationScoreGuardrail,
    SafetyGuardrail,
    create_standard_guardrails,
)

__version__ = "1.0.0"
__author__ = "Claude Code (CC)"

__all__ = [
    "HypothesisGenerator",
    "HypothesisValidator",
    "ExperimentRunner",
    "ExperimentTracker",
    "MetricsCollector",
    "GoldenSignals",
    "AutomaticPruner",
    "RegressionDetector",
    "IntegrationPipeline",
    "ValidationGate",
    "GuardrailEngine",
    "GuardrailSeverity",
    "GuardrailAction",
    "Guardrail",
    "BaselineGuardrail",
    "RegressionGuardrail",
    "ValidationScoreGuardrail",
    "SafetyGuardrail",
    "create_standard_guardrails",
]
