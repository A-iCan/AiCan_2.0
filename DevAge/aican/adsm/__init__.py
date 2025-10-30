"""
AiCan Dev Scientific Method (ADSM) Framework v14
==============================================

Rapid experimentation with zero regression through neural network-style iteration:
- Generate N hypotheses (AI speed)
- Execute in parallel (exponential velocity)
- Measure metrics (PREVENT/DETECT/RESPOND guardrails)
- Keep winners, revert losers
- Record outcome_locks (100% auditability)

Import quick-start:
    from aican.adsm import ADSMFramework, ADSMOrchestrator, HypothesisType

    adsm = ADSMOrchestrator(project_name="aican-read")
    await adsm.run_continuous_loop(cycles=10)
"""

from aican.adsm.adsm_orchestrator import ADSMOrchestrator
from aican.adsm.framework import (
    ADSM Framework,
    DecisionRule,
    ExecutionPhase,
    Guardrail,
    GuardrailType,
    Hypothesis,
    HypothesisType,
    Metric,
)

__version__ = "14.0.0"
__all__ = [
    "ADSMFramework",
    "ADSMOrchestrator",
    "HypothesisType",
    "ExecutionPhase",
    "GuardrailType",
    "DecisionRule",
    "Hypothesis",
    "Guardrail",
    "Metric",
]
