"""
KIO (Keep/Integrate/Omit) Decision Engine

Automated decision-making framework based on NNP (Net-Net-Percentage) scoring.

Decision Logic:
- NNP ≥ 0.70: KEEP (deploy to production)
- NNP 0.40-0.69: INTEGRATE (run additional tests, adapt)
- NNP < 0.40: OMIT (archive, do not deploy)

NNP Formula:
    NNP = (value / cost) × reliability × statistical_confidence
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from uuid import uuid4

from .h0m import StatisticalResult


class KIOAction(Enum):
    """Decision actions from KIO analysis"""
    KEEP = "keep"  # NNP ≥ 0.70: Deploy to production
    INTEGRATE = "integrate"  # NNP 0.40-0.69: Additional testing/adaptation
    OMIT = "omit"  # NNP < 0.40: Archive/do not deploy


@dataclass
class ComponentAssessment:
    """
    Assessment of a component or experiment for KIO decision.
    """
    component_name: str
    nnp_score: float  # Net-Net-Percentage score [0, 1]
    value: float  # Business value or improvement
    cost: float  # Total cost (compute, time, maintenance)
    reliability: float  # Reliability score [0, 1]
    statistical_confidence: float  # Statistical confidence [0, 1]
    statistical_result: Optional[StatisticalResult] = None
    assessment_id: str = field(default_factory=lambda: f"assess_{uuid4().hex[:16]}")
    created_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate assessment parameters"""
        if not (0 <= self.nnp_score <= 1):
            raise ValueError("NNP score must be between 0 and 1")
        if self.cost <= 0:
            raise ValueError("Cost must be positive")
        if not (0 <= self.reliability <= 1):
            raise ValueError("Reliability must be between 0 and 1")
        if not (0 <= self.statistical_confidence <= 1):
            raise ValueError("Statistical confidence must be between 0 and 1")

    @property
    def decision(self) -> KIOAction:
        """Determine KIO action based on NNP score"""
        if self.nnp_score >= 0.70:
            return KIOAction.KEEP
        elif self.nnp_score >= 0.40:
            return KIOAction.INTEGRATE
        else:
            return KIOAction.OMIT

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for persistence"""
        return {
            "assessment_id": self.assessment_id,
            "component_name": self.component_name,
            "nnp_score": self.nnp_score,
            "value": self.value,
            "cost": self.cost,
            "reliability": self.reliability,
            "statistical_confidence": self.statistical_confidence,
            "decision": self.decision.value,
            "created_at": self.created_at.isoformat(),
            "metadata": self.metadata,
            "statistical_result": (
                self.statistical_result.to_dict()
                if self.statistical_result
                else None
            ),
        }


@dataclass
class KIODecision:
    """
    Final KIO decision with deployment instructions.
    """
    action: KIOAction
    component_name: str
    nnp_score: float
    deployment_type: str  # "full_rollout", "gradual_rollout_20pct", "rollback", "archive"
    rationale: str
    next_steps: List[str]
    risk_level: str  # "low", "medium", "high"
    estimated_impact: str
    decision_id: str = field(default_factory=lambda: f"decision_{uuid4().hex[:16]}")
    created_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for persistence"""
        return {
            "decision_id": self.decision_id,
            "action": self.action.value,
            "component_name": self.component_name,
            "nnp_score": self.nnp_score,
            "deployment_type": self.deployment_type,
            "rationale": self.rationale,
            "next_steps": self.next_steps,
            "risk_level": self.risk_level,
            "estimated_impact": self.estimated_impact,
            "created_at": self.created_at.isoformat(),
            "metadata": self.metadata,
        }


class KIODecisionEngine:
    """
    Production-grade KIO decision engine.

    Responsibilities:
    1. Calculate NNP (Net-Net-Percentage) scores
    2. Make KEEP/INTEGRATE/OMIT decisions
    3. Determine deployment strategies
    4. Provide actionable recommendations
    """

    # NNP thresholds
    THRESHOLD_KEEP = 0.70
    THRESHOLD_INTEGRATE = 0.40

    # Risk thresholds
    RISK_HIGH_COST = 1000.0  # Cost in units
    RISK_LOW_RELIABILITY = 0.80
    RISK_LOW_CONFIDENCE = 0.85

    def __init__(
        self,
        keep_threshold: float = THRESHOLD_KEEP,
        integrate_threshold: float = THRESHOLD_INTEGRATE
    ):
        """
        Initialize KIO decision engine.

        Args:
            keep_threshold: NNP threshold for KEEP decision (default: 0.70)
            integrate_threshold: NNP threshold for INTEGRATE decision (default: 0.40)
        """
        if not (0 < integrate_threshold < keep_threshold <= 1):
            raise ValueError(
                f"Thresholds must satisfy: 0 < integrate ({integrate_threshold}) "
                f"< keep ({keep_threshold}) <= 1"
            )
        self.keep_threshold = keep_threshold
        self.integrate_threshold = integrate_threshold

    def calculate_nnp(
        self,
        value: float,
        cost: float,
        reliability: float,
        statistical_confidence: float
    ) -> float:
        """
        Calculate NNP (Net-Net-Percentage) score.

        Formula:
            NNP = (value / cost) × reliability × statistical_confidence

        Args:
            value: Business value or improvement magnitude
            cost: Total cost (compute, time, maintenance)
            reliability: Reliability score [0, 1]
            statistical_confidence: Statistical confidence [0, 1]

        Returns:
            NNP score [0, 1]
        """
        if cost <= 0:
            raise ValueError("Cost must be positive")

        # Calculate raw value/cost ratio
        value_cost_ratio = value / cost

        # Normalize to [0, 1] using sigmoid-like function
        # This ensures very high value/cost ratios don't exceed 1
        normalized_ratio = min(value_cost_ratio, 1.0)

        # Calculate NNP
        nnp = normalized_ratio * reliability * statistical_confidence

        # Ensure result is in [0, 1]
        return max(0.0, min(1.0, nnp))

    def assess_component(
        self,
        component_name: str,
        statistical_result: StatisticalResult,
        cost: float,
        reliability: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ComponentAssessment:
        """
        Assess a component based on statistical results and business metrics.

        Args:
            component_name: Name of component being assessed
            statistical_result: Results from H0M statistical analysis
            cost: Total cost of deploying this component
            reliability: Optional reliability score (default: use guardrails_passed)
            metadata: Optional metadata dictionary

        Returns:
            ComponentAssessment with NNP score and recommendation
        """
        # Calculate value from effect size
        # Positive effect size = improvement, negative = regression
        value = max(0.0, abs(statistical_result.effect_size))

        # Determine reliability
        if reliability is None:
            # Use guardrails_passed as reliability indicator
            reliability = 1.0 if statistical_result.guardrails_passed else 0.0

        # Calculate statistical confidence (1 - p_value)
        statistical_confidence = 1 - statistical_result.p_value

        # Calculate NNP
        nnp_score = self.calculate_nnp(
            value=value,
            cost=cost,
            reliability=reliability,
            statistical_confidence=statistical_confidence
        )

        # Adjust NNP for negative effect (regression)
        if statistical_result.effect_size < 0:
            # Regression should always be OMIT
            nnp_score = 0.0

        return ComponentAssessment(
            component_name=component_name,
            nnp_score=nnp_score,
            value=value,
            cost=cost,
            reliability=reliability,
            statistical_confidence=statistical_confidence,
            statistical_result=statistical_result,
            metadata=metadata or {}
        )

    def make_decision(self, assessment: ComponentAssessment) -> KIODecision:
        """
        Make KIO decision based on component assessment.

        Args:
            assessment: ComponentAssessment to decide on

        Returns:
            KIODecision with action and deployment instructions
        """
        action = assessment.decision
        nnp_score = assessment.nnp_score

        # Determine deployment type
        if action == KIOAction.KEEP:
            deployment_type = "full_rollout"
            rationale = (
                f"NNP score {nnp_score:.3f} ≥ {self.keep_threshold} indicates high "
                "value with acceptable cost and high confidence. "
            )
            next_steps = [
                "Begin gradual rollout (5% → 20% → 50% → 100%)",
                "Monitor metrics at each stage",
                "Set up automated rollback on guardrail violations",
                "Update baseline metrics after successful deployment"
            ]

        elif action == KIOAction.INTEGRATE:
            deployment_type = "gradual_rollout_20pct"
            rationale = (
                f"NNP score {nnp_score:.3f} is between {self.integrate_threshold} "
                f"and {self.keep_threshold}. Shows promise but needs additional validation. "
            )
            next_steps = [
                "Deploy to 20% of traffic for extended testing",
                "Collect additional metrics (extend to 7 days)",
                "Analyze edge cases and failure modes",
                "Re-evaluate after extended testing period",
                "Consider cost optimization to improve NNP"
            ]

        else:  # OMIT
            deployment_type = "rollback"
            rationale = (
                f"NNP score {nnp_score:.3f} < {self.integrate_threshold} indicates "
                "insufficient value, too high cost, or low confidence. "
            )

            # Provide specific feedback
            if assessment.statistical_result:
                if assessment.statistical_result.effect_size < 0:
                    rationale += "Statistical analysis shows regression. "
                elif not assessment.statistical_result.is_significant:
                    rationale += "Results not statistically significant. "
                if not assessment.statistical_result.guardrails_passed:
                    rationale += "Guardrails failed. "

            next_steps = [
                "Rollback to baseline immediately",
                "Archive experiment results for learning",
                "Analyze failure modes and root causes",
                "Generate new hypothesis addressing identified issues",
                "Consider alternative approaches"
            ]

        # Determine risk level
        risk_level = self._calculate_risk_level(assessment)

        # Estimate impact
        estimated_impact = self._estimate_impact(assessment)

        return KIODecision(
            action=action,
            component_name=assessment.component_name,
            nnp_score=nnp_score,
            deployment_type=deployment_type,
            rationale=rationale,
            next_steps=next_steps,
            risk_level=risk_level,
            estimated_impact=estimated_impact,
            metadata={
                "assessment_id": assessment.assessment_id,
                "value": assessment.value,
                "cost": assessment.cost,
                "reliability": assessment.reliability,
                "statistical_confidence": assessment.statistical_confidence,
            }
        )

    def _calculate_risk_level(self, assessment: ComponentAssessment) -> str:
        """
        Calculate risk level based on assessment metrics.

        Returns:
            "low", "medium", or "high"
        """
        risk_factors = 0

        # High cost increases risk
        if assessment.cost > self.RISK_HIGH_COST:
            risk_factors += 1

        # Low reliability increases risk
        if assessment.reliability < self.RISK_LOW_RELIABILITY:
            risk_factors += 1

        # Low statistical confidence increases risk
        if assessment.statistical_confidence < self.RISK_LOW_CONFIDENCE:
            risk_factors += 1

        # Regression is high risk
        if assessment.statistical_result and assessment.statistical_result.effect_size < 0:
            risk_factors += 2

        if risk_factors >= 3:
            return "high"
        elif risk_factors >= 1:
            return "medium"
        else:
            return "low"

    def _estimate_impact(self, assessment: ComponentAssessment) -> str:
        """
        Estimate business impact of the decision.

        Returns:
            Impact description string
        """
        if not assessment.statistical_result:
            return "Unknown impact - no statistical results"

        improvement_pct = assessment.statistical_result.improvement_percentage()
        effect_size = assessment.statistical_result.effect_size

        if abs(improvement_pct) < 5:
            magnitude = "Minimal"
        elif abs(improvement_pct) < 15:
            magnitude = "Moderate"
        elif abs(improvement_pct) < 30:
            magnitude = "Significant"
        else:
            magnitude = "Major"

        direction = "improvement" if improvement_pct > 0 else "regression"

        return (
            f"{magnitude} {direction}: {improvement_pct:+.1f}% "
            f"(effect size: {effect_size:.3f})"
        )

    def format_decision_report(self, decision: KIODecision) -> str:
        """
        Format KIO decision as human-readable report.

        Args:
            decision: KIODecision to format

        Returns:
            Formatted string report
        """
        action_emoji = {
            KIOAction.KEEP: "✅",
            KIOAction.INTEGRATE: "⚠️",
            KIOAction.OMIT: "❌"
        }

        report = f"""
KIO Decision Report
==================

Component: {decision.component_name}
Decision ID: {decision.decision_id}
Timestamp: {decision.created_at.isoformat()}

Decision: {action_emoji[decision.action]} {decision.action.value.upper()}
---------------------------------------
NNP Score: {decision.nnp_score:.3f}
Deployment Type: {decision.deployment_type}
Risk Level: {decision.risk_level.upper()}
Estimated Impact: {decision.estimated_impact}

Rationale:
{decision.rationale}

Next Steps:
"""
        for i, step in enumerate(decision.next_steps, 1):
            report += f"{i}. {step}\n"

        return report.strip()

    def batch_assess(
        self,
        experiments: List[Dict[str, Any]]
    ) -> List[ComponentAssessment]:
        """
        Assess multiple components in batch.

        Args:
            experiments: List of dicts with keys:
                - component_name: str
                - statistical_result: StatisticalResult
                - cost: float
                - reliability: Optional[float]
                - metadata: Optional[Dict]

        Returns:
            List of ComponentAssessment objects
        """
        assessments = []
        for exp in experiments:
            assessment = self.assess_component(
                component_name=exp["component_name"],
                statistical_result=exp["statistical_result"],
                cost=exp["cost"],
                reliability=exp.get("reliability"),
                metadata=exp.get("metadata")
            )
            assessments.append(assessment)
        return assessments

    def batch_decide(
        self,
        assessments: List[ComponentAssessment]
    ) -> List[KIODecision]:
        """
        Make KIO decisions for multiple assessments in batch.

        Args:
            assessments: List of ComponentAssessment objects

        Returns:
            List of KIODecision objects
        """
        return [self.make_decision(assessment) for assessment in assessments]
