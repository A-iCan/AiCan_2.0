"""AiCan Dev Scientific Method - Rapid iteration framework with guardrails.

This framework implements the neural network training analogy for AI experimentation:
- Generate many hypotheses quickly
- Test rapidly with guardrails
- Measure outcomes with scientific rigor
- Keep what works, prune what doesn't
- Zero regression guarantee through multi-layer safety

Framework Components:
- Hypothesis System (H0M): Scientific hypothesis management with state machine
- Metrics Engine: RED signals and Golden Signals collection
- Experimentation: Controlled experiment execution with timeouts
- Pruning System: Automatic regression detection
- Integration Pipeline: Canary deployment strategy
- Guardrails: 7-layer safety framework preventing regressions
"""

__version__ = "1.0.0"

# Hypothesis System - H0M Framework Integration
from .hypothesis_system import (
    HypothesisState,
    HypothesisMetric,
    HypothesisResult,
    HypothesisSystem,
)

# Metrics Engine - RED Signals & Golden Signals
from .metrics_engine import (
    GoldenSignals,
    MetricsCollector,
    MetricsAggregator,
)

# Guardrails - Multi-Layer Safety Framework
from .guardrails import (
    GuardrailSeverity,
    GuardrailViolation,
    BaselineGuardrail,
    RegressionGuardrail,
    ValidationScoreGuardrail,
    ErrorRateGuardrail,
    LatencyGuardrail,
    CostGuardrail,
    SuccessRateGuardrail,
    SaturationGuardrail,
    GuardrailEngine,
    create_standard_guardrails,
)

# Experimentation - Controlled Experiment Execution
from .experimentation import (
    HypothesisPhase,
    Hypothesis,
    ExperimentResult,
    ExperimentationEngine,
)

# Pruning System - Automatic Regression Detection
from .pruning_system import (
    RegressionResult,
    RegressionDetector,
    AutomaticPruner,
)

# Integration Pipeline - Canary Deployment
from .integration_pipeline import (
    DeploymentStage,
    ValidationGate,
    IntegrationPipeline,
)

__all__ = [
    # Version
    "__version__",
    # Hypothesis System
    "HypothesisState",
    "HypothesisMetric",
    "HypothesisResult",
    "HypothesisSystem",
    # Metrics Engine
    "GoldenSignals",
    "MetricsCollector",
    "MetricsAggregator",
    # Guardrails
    "GuardrailSeverity",
    "GuardrailViolation",
    "BaselineGuardrail",
    "RegressionGuardrail",
    "ValidationScoreGuardrail",
    "ErrorRateGuardrail",
    "LatencyGuardrail",
    "CostGuardrail",
    "SuccessRateGuardrail",
    "SaturationGuardrail",
    "GuardrailEngine",
    "create_standard_guardrails",
    # Experimentation
    "HypothesisPhase",
    "Hypothesis",
    "ExperimentResult",
    "ExperimentationEngine",
    # Pruning System
    "RegressionResult",
    "RegressionDetector",
    "AutomaticPruner",
    # Integration Pipeline
    "DeploymentStage",
    "ValidationGate",
    "IntegrationPipeline",
]
