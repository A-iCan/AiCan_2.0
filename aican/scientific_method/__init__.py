"""
AiCan Dev Scientific Method Framework

Enables AI-speed rapid experimentation with zero regression through:
- Hypothesis-driven development (HDD)
- Statistical validation (H0M framework)
- Automated decision-making (KIO system)
- Regression prevention guardrails
- Continuous feedback loops
"""

from .h0m import (
    Hypothesis,
    Measurement,
    HypothesisStatus,
    StatisticalResult,
    H0MFramework,
)

from .kio import (
    KIODecision,
    KIOAction,
    ComponentAssessment,
    KIODecisionEngine,
)

from .experiment import (
    ExperimentConfig,
    ExperimentResult,
    VariantType,
    ExperimentExecutor,
)

from .guardrails import (
    GuardrailConfig,
    GuardrailResult,
    RegressionPreventionSystem,
)

from .pipeline import (
    ScientificMethodPipeline,
)

__version__ = "1.0.0"

__all__ = [
    # H0M
    "Hypothesis",
    "Measurement",
    "HypothesisStatus",
    "StatisticalResult",
    "H0MFramework",
    # KIO
    "KIODecision",
    "KIOAction",
    "ComponentAssessment",
    "KIODecisionEngine",
    # Experiment
    "ExperimentConfig",
    "ExperimentResult",
    "VariantType",
    "ExperimentExecutor",
    # Guardrails
    "GuardrailConfig",
    "GuardrailResult",
    "RegressionPreventionSystem",
    # Pipeline
    "ScientificMethodPipeline",
]
