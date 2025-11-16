"""
TAA (Test, Assess, Approve) Quality Gate System

Production-grade quality gates for AI/ML deployments following:
- Google MLOps Level 2 (Full Automation)
- AWS Multi-Account Strategy
- Salesforce SF Eval Framework
- OpenAI Evals Best Practices

Implements NNP (Net Negative Prevention) scoring:
- NNP >= 0.70: KEEP (Deploy)
- NNP 0.40-0.69: INTEGRATE (Iterate)
- NNP < 0.40: OMIT (Reject)
"""

from .quality_gate import (
    QualityGate,
    QualityMetric,
    QualityThreshold,
    GateDecision,
    create_quality_gate,
)

__all__ = [
    "QualityGate",
    "QualityMetric",
    "QualityThreshold",
    "GateDecision",
    "create_quality_gate",
]

__version__ = "1.0.0"
