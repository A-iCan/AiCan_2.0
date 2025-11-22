"""AiCan Dev Scientific Method Framework

A comprehensive system for rapid AI-speed experimentation with zero-regression guardrails.

Think of it like neural network training:
- Generate many hypotheses (H0M)
- Test rapidly (ExperimentRunner)
- Keep what works (NNP ≥ 0.70 → KEEP)
- Prune what doesn't (NNP < 0.40 → OMIT)
- Auto-rollback on regression (GuardrailEngine)
"""

from aican.dev_science_method.hypothesis_system import HypothesisSystem, Hypothesis, HypothesisState
from aican.dev_science_method.experimentation import ExperimentRunner, ExperimentTracker, Experiment
from aican.dev_science_method.metrics_engine import MetricsCollector, GoldenSignals
from aican.dev_science_method.pruning_system import RegressionDetector, AutomaticPruner
from aican.dev_science_method.integration_pipeline import ValidationGate, CanaryDeployment
from aican.dev_science_method.guardrails import GuardrailEngine, create_standard_guardrails
from aican.dev_science_method.baseline_metrics import (
    MetricsSnapshot,
    BaselineMetric,
    BaselineRecord,
    BaselineMetricsStore,
    get_baseline_store,
)
from aican.dev_science_method.orchestration_integration import (
    OrchestrationMiddleware,
    DevScienceConfig,
    get_orchestration_middleware,
    integrate_dev_science_method
)

__all__ = [
    "HypothesisSystem", "Hypothesis", "HypothesisState",
    "ExperimentRunner", "ExperimentTracker", "Experiment",
    "MetricsCollector", "GoldenSignals",
    "RegressionDetector", "AutomaticPruner",
    "ValidationGate", "CanaryDeployment",
    "GuardrailEngine", "create_standard_guardrails",
    "MetricsSnapshot", "BaselineMetric", "BaselineRecord", "BaselineMetricsStore", "get_baseline_store",
    "OrchestrationMiddleware", "DevScienceConfig",
    "get_orchestration_middleware", "integrate_dev_science_method",
]
