#!/usr/bin/env python3
"""
NNP Decision Engine: Keep/Integrate/Omit Classification

Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1

Purpose: Classify hypotheses using Net New Positive (NNP) scoring
- KEEP (NNP >= 0.40): Deploy immediately
- INTEGRATE (NNP 0.20-0.40): Deploy with monitoring
- OMIT (NNP < 0.20): Archive for future review
"""

import logging
from dataclasses import dataclass
from typing import Dict, Any

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[NNPDecisionEngine] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class NNPScore:
    """Net New Positive score for a hypothesis."""
    hypothesis_id: str
    benefits: float  # Score contribution from benefits
    costs: float  # Score contribution from costs
    nnp_score: float  # benefits - costs
    decision: str  # KEEP, INTEGRATE, or OMIT
    confidence: float  # 0.0 to 1.0

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for logging."""
        return {
            "hypothesis_id": self.hypothesis_id,
            "benefits": f"{self.benefits:.4f}",
            "costs": f"{self.costs:.4f}",
            "nnp_score": f"{self.nnp_score:.4f}",
            "decision": self.decision,
            "confidence": f"{self.confidence:.2f}"
        }


class NNPDecisionEngine:
    """
    Keep/Integrate/Omit classification using Net New Positive (NNP) scoring.

    NNP Framework:
    - Hypothesis value = Benefits - Costs
    - KEEP if NNP >= 0.40 (strong positive value)
    - INTEGRATE if 0.20 <= NNP < 0.40 (positive but monitor)
    - OMIT if NNP < 0.20 (low value or net negative)

    Benefits typically include:
    - Effect size improvement
    - Throughput or performance gain
    - Reduced regression risk

    Costs typically include:
    - Implementation complexity
    - Testing burden
    - Maintenance overhead
    - External dependency risk
    """

    def __init__(self):
        """Initialize decision engine with KIO thresholds."""
        self.keep_threshold = 0.40
        self.integrate_threshold = 0.20
        logger.info(
            f"NNPDecisionEngine initialized: "
            f"KEEP >= {self.keep_threshold}, "
            f"INTEGRATE >= {self.integrate_threshold}, "
            f"OMIT < {self.integrate_threshold}"
        )

    def score_hypothesis(
        self,
        hypothesis_id: str,
        effect_size: float,
        implementation_complexity: float,
        confidence: float = 0.80
    ) -> NNPScore:
        """
        Score a hypothesis using simplified NNP calculation.

        Args:
            hypothesis_id: Hypothesis identifier
            effect_size: Cohen's d or similar (0.0 to 1.0+)
            implementation_complexity: Effort estimate (0.0 to 1.0)
            confidence: Confidence in measurement (0.0 to 1.0)

        Returns:
            NNPScore with decision classification
        """
        # Benefits: effect size weighted by confidence
        # Assume effect_size > 0.50 (passed Gate 2)
        benefits = effect_size * confidence

        # Costs: implementation complexity and risk
        # Simplified: complexity directly reduces value
        costs = implementation_complexity * 0.5  # Complexity weighted 50%

        # Net New Positive
        nnp_score = benefits - costs

        # Classify decision
        if nnp_score >= self.keep_threshold:
            decision = "KEEP"
        elif nnp_score >= self.integrate_threshold:
            decision = "INTEGRATE"
        else:
            decision = "OMIT"

        score = NNPScore(
            hypothesis_id=hypothesis_id,
            benefits=benefits,
            costs=costs,
            nnp_score=nnp_score,
            decision=decision,
            confidence=confidence
        )

        # Log decision
        symbol = "✅" if decision == "KEEP" else ("⚠️" if decision == "INTEGRATE" else "❌")
        logger.info(
            f"{symbol} {decision}: {hypothesis_id} "
            f"(NNP={nnp_score:.4f}, benefits={benefits:.4f}, costs={costs:.4f})"
        )

        return score

    def make_decision(
        self,
        hypothesis_id: str,
        effect_size: float,
        implementation_complexity: float = 0.3,
        confidence: float = 0.80
    ) -> NNPScore:
        """
        Make NNP decision for a hypothesis (convenience method, calls score_hypothesis).

        This method provides an alternative API for consistency with pipeline expectations.

        Args:
            hypothesis_id: Hypothesis identifier
            effect_size: Cohen's d or similar (0.0 to 1.0+)
            implementation_complexity: Effort estimate (0.0 to 1.0)
            confidence: Confidence in measurement (0.0 to 1.0)

        Returns:
            NNPScore with KEEP/INTEGRATE/OMIT decision
        """
        return self.score_hypothesis(
            hypothesis_id=hypothesis_id,
            effect_size=effect_size,
            implementation_complexity=implementation_complexity,
            confidence=confidence
        )

    def get_decision_thresholds(self) -> Dict[str, Any]:
        """Return current decision thresholds for logging."""
        return {
            "keep_threshold": f">= {self.keep_threshold}",
            "integrate_threshold": f">= {self.integrate_threshold}",
            "omit_threshold": f"< {self.integrate_threshold}",
            "keep_meaning": "Deploy immediately",
            "integrate_meaning": "Deploy with monitoring",
            "omit_meaning": "Archive for future review"
        }
