"""
KIO Decision Engine - Keep/Integrate/Omit Automation

Convenience wrapper around experiment_registry.py for NNP-based decisions.
"""

from aican.science.experiment_registry import (
    ExperimentVerdict,
    ExperimentMetadata,
)

__all__ = [
    "KIODecision",
    "NNPCalculator",
    "DecisionEngine",
]

# Aliases for convenience
KIODecision = ExperimentVerdict


class NNPCalculator:
    """
    Calculate NNP scores for KIO decisions.
    
    NNP = (Value × Feasibility × Alignment) / Risk
    
    Decision thresholds:
    - NNP ≥ 0.70: KEEP (deploy to production)
    - 0.40 ≤ NNP < 0.70: INTEGRATE (adapt, iterate)
    - NNP < 0.40: OMIT (prune, archive)
    """
    
    @staticmethod
    def calculate(value: float, feasibility: float, alignment: float, risk: float) -> float:
        """Calculate NNP score"""
        if risk == 0:
            risk = 0.1
        return (value * feasibility * alignment) / risk
    
    @staticmethod
    def get_verdict(nnp_score: float) -> ExperimentVerdict:
        """Get KIO verdict from NNP score"""
        if nnp_score >= 0.70:
            return ExperimentVerdict.KEEP
        elif nnp_score >= 0.40:
            return ExperimentVerdict.INTEGRATE
        else:
            return ExperimentVerdict.OMIT


class DecisionEngine:
    """High-level decision engine for experiments"""
    
    def __init__(self):
        self.calculator = NNPCalculator()
    
    def decide(
        self,
        value: float,
        feasibility: float,
        alignment: float,
        risk: float
    ) -> tuple[float, ExperimentVerdict]:
        """
        Make KIO decision based on NNP score.
        
        Returns:
            (nnp_score, verdict)
        """
        nnp = self.calculator.calculate(value, feasibility, alignment, risk)
        verdict = self.calculator.get_verdict(nnp)
        return nnp, verdict
