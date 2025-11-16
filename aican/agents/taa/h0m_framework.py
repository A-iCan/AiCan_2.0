"""
H0M Framework - Hypothesis-Outcome-Measurement for Scientific Agent Development

Purpose: Provides structured hypothesis testing framework following rigorous
         scientific methodology for agent development and optimization.

Framework Components:
- H: Hypothesis formulation (If X, then Y)
- 0: Outcome definition (Measurable success criteria)
- M: Measurement protocol (Statistical validation)

Created: 2025-11-16 (Phase 1 - TAA Infrastructure)
SOP: v25.3 (ADSM-compliant)
References: SOP § 6.3 H0M Framework, § 6.4 KIO Decision Framework
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, validator


class HypothesisType(str, Enum):
    """Type of hypothesis being tested"""

    PERFORMANCE = "performance"  # Latency, throughput improvements
    ACCURACY = "accuracy"  # Quality, correctness improvements
    COST = "cost"  # Cost reduction hypotheses
    UX = "ux"  # User experience improvements
    RELIABILITY = "reliability"  # Uptime, error rate improvements
    FEATURE = "feature"  # New capability hypotheses


class HypothesisStatus(str, Enum):
    """Status of hypothesis in experiment lifecycle"""

    DRAFT = "draft"  # Being formulated
    PENDING = "pending"  # Ready to test
    RUNNING = "running"  # Experiment in progress
    COMPLETED = "completed"  # Experiment finished
    VALIDATED = "validated"  # Hypothesis confirmed (p < 0.05)
    REJECTED = "rejected"  # Hypothesis rejected (p ≥ 0.05)
    ABANDONED = "abandoned"  # Stopped before completion


class KIODecision(str, Enum):
    """KIO (Keep/Integrate/Omit) decision based on NNP score"""

    KEEP = "keep"  # NNP ≥ 0.70 - Deploy to production
    INTEGRATE = "integrate"  # NNP 0.40-0.69 - Needs improvement
    OMIT = "omit"  # NNP < 0.40 - Prune or archive


class Hypothesis(BaseModel):
    """
    H0M Hypothesis Definition

    Format: "If [intervention], then [outcome] will [change] by [magnitude]"
    Example: "If we add prompt caching, then API cost will decrease by ≥30%"
    """

    hypothesis_id: str = Field(..., description="Unique identifier (e.g., H61, H62)")
    created_at: datetime = Field(default_factory=datetime.now)
    created_by: str = Field(..., description="Agent ID that created hypothesis")

    # Hypothesis statement
    hypothesis_type: HypothesisType
    statement: str = Field(
        ...,
        description="Full hypothesis statement",
        min_length=10,
        max_length=500,
    )
    intervention: str = Field(..., description="What change is being made")
    expected_outcome: str = Field(..., description="What result is expected")

    # Measurement definition
    primary_metric: str = Field(..., description="Main metric to measure (e.g., latency_p95)")
    baseline_value: Optional[float] = Field(None, description="Current baseline value")
    target_value: float = Field(..., description="Target value to achieve")
    improvement_percent: float = Field(..., description="Expected % improvement")

    # Statistical parameters
    min_sample_size: int = Field(default=30, ge=30, description="Minimum n for significance")
    p_value_threshold: float = Field(default=0.05, gt=0, lt=1, description="Significance level")
    confidence_level: float = Field(default=0.95, description="Confidence level")

    # Experiment design
    duration_days: int = Field(..., ge=1, le=90, description="Expected experiment duration")
    control_group_size: Optional[int] = Field(None, description="Control group n")
    treatment_group_size: Optional[int] = Field(None, description="Treatment group n")

    # Status tracking
    status: HypothesisStatus = Field(default=HypothesisStatus.DRAFT)
    priority: str = Field(default="P2", pattern="^P[0-3]$", description="P0-P3 priority")

    # Results (populated after experiment)
    observed_value: Optional[float] = None
    sample_size: Optional[int] = None
    p_value: Optional[float] = None
    effect_size: Optional[float] = None
    is_significant: Optional[bool] = None

    # KIO decision
    nnp_score: Optional[float] = Field(None, ge=0, le=1, description="Net Negative Prediction")
    kio_decision: Optional[KIODecision] = None
    decision_rationale: Optional[str] = None

    # Metadata
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")
    related_hypotheses: List[str] = Field(default_factory=list, description="Related H-IDs")
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}

    @validator("improvement_percent")
    def validate_improvement(cls, v, values):
        """Ensure improvement is meaningful (≥5%)"""
        if abs(v) < 5.0:
            raise ValueError("Improvement must be ≥5% to be meaningful")
        return v


class Outcome(BaseModel):
    """
    Measured outcome from experiment execution

    Captures actual results and compares to expected outcomes
    """

    outcome_id: str = Field(..., description="Unique outcome identifier")
    hypothesis_id: str = Field(..., description="Associated hypothesis ID")
    measured_at: datetime = Field(default_factory=datetime.now)
    measured_by: str = Field(..., description="Agent ID that measured outcome")

    # Measurement results
    metric_name: str
    observed_value: float
    baseline_value: float
    target_value: float
    actual_improvement_percent: float

    # Sample information
    sample_size: int = Field(..., ge=1)
    data_points: List[float] = Field(default_factory=list, description="Raw measurements")

    # Statistical validation
    p_value: Optional[float] = Field(None, ge=0, le=1)
    confidence_interval: Optional[tuple[float, float]] = None
    effect_size: Optional[float] = None
    statistical_test: Optional[str] = None
    is_significant: bool = Field(default=False)

    # Quality assessment
    data_quality_score: float = Field(default=1.0, ge=0, le=1, description="Data quality 0-1")
    measurement_error: Optional[float] = None
    outliers_detected: int = Field(default=0)
    outliers_removed: int = Field(default=0)

    # Conclusion
    conclusion: str = Field(..., description="Verbal summary of outcome")
    recommendation: str = Field(..., description="Recommended action")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}

    @validator("actual_improvement_percent", always=True)
    def calculate_improvement(cls, v, values):
        """Auto-calculate improvement percentage"""
        if "observed_value" in values and "baseline_value" in values:
            baseline = values["baseline_value"]
            observed = values["observed_value"]
            if baseline != 0:
                return ((observed - baseline) / baseline) * 100
        return v or 0.0


class Measurement(BaseModel):
    """
    Statistical measurement and validation

    Performs rigorous statistical analysis on outcomes
    """

    measurement_id: str
    hypothesis_id: str
    outcome_id: str
    measured_at: datetime = Field(default_factory=datetime.now)
    measured_by: str = Field(..., description="Agent ID (usually TAA1sc)")

    # Statistical analysis
    test_type: str = Field(..., description="e.g., t-test, chi-square, ANOVA")
    null_hypothesis: str = Field(..., description="H0 statement")
    alternative_hypothesis: str = Field(..., description="H1 statement")

    # Results
    test_statistic: float
    p_value: float = Field(..., ge=0, le=1)
    degrees_of_freedom: Optional[int] = None
    confidence_interval_95: Optional[tuple[float, float]] = None
    effect_size: float
    effect_size_interpretation: str = Field(
        ..., description="small/medium/large", pattern="^(small|medium|large)$"
    )

    # Sample validation
    sample_size: int = Field(..., ge=1)
    meets_minimum_sample: bool
    power_analysis: Optional[float] = Field(None, ge=0, le=1, description="Statistical power")

    # Decision
    is_significant: bool
    significance_level: float = Field(default=0.05)
    conclusion: str
    nnp_impact: float = Field(..., ge=-1, le=1, description="Impact on NNP score")

    # Quality checks
    assumptions_met: bool = Field(
        default=True, description="Statistical test assumptions satisfied"
    )
    assumptions_checked: List[str] = Field(
        default_factory=list, description="e.g., normality, equal variance"
    )
    data_quality_issues: List[str] = Field(default_factory=list)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}

    @validator("is_significant", always=True)
    def determine_significance(cls, v, values):
        """Auto-determine significance based on p-value"""
        if "p_value" in values and "significance_level" in values:
            return values["p_value"] < values["significance_level"]
        return v


class KIOReport(BaseModel):
    """
    KIO (Keep/Integrate/Omit) Decision Report

    Final decision on hypothesis based on NNP score and evidence
    """

    report_id: str
    hypothesis_id: str
    generated_at: datetime = Field(default_factory=datetime.now)
    generated_by: str = Field(..., description="Agent ID (usually TAA1co)")

    # NNP calculation
    nnp_score: float = Field(..., ge=0, le=1, description="Net Negative Prediction score")
    nnp_components: Dict[str, float] = Field(
        ..., description="Breakdown of NNP calculation"
    )

    # Decision
    decision: KIODecision
    decision_rationale: str = Field(..., min_length=50)
    confidence: float = Field(..., ge=0, le=1, description="Decision confidence")

    # Evidence summary
    hypothesis_validated: bool
    p_value: float
    effect_size: float
    sample_size: int
    statistical_power: Optional[float] = None

    # Recommendations
    actions: List[str] = Field(..., description="Specific actions to take")
    risks: List[str] = Field(default_factory=list, description="Identified risks")
    mitigations: List[str] = Field(default_factory=list, description="Risk mitigations")

    # Next steps
    next_hypothesis: Optional[str] = Field(None, description="Follow-up hypothesis ID")
    pr_recommendation: Optional[str] = Field(
        None, description="PR to create (if KEEP decision)"
    )

    # Metadata
    review_required: bool = Field(
        default=False, description="Requires human review before action"
    )
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}

    @validator("decision", always=True)
    def validate_decision_alignment(cls, v, values):
        """Ensure KIO decision aligns with NNP score"""
        if "nnp_score" in values:
            nnp = values["nnp_score"]
            if nnp >= 0.70 and v != KIODecision.KEEP:
                raise ValueError(f"NNP {nnp} should be KEEP, not {v}")
            elif 0.40 <= nnp < 0.70 and v != KIODecision.INTEGRATE:
                raise ValueError(f"NNP {nnp} should be INTEGRATE, not {v}")
            elif nnp < 0.40 and v != KIODecision.OMIT:
                raise ValueError(f"NNP {nnp} should be OMIT, not {v}")
        return v


# Factory functions
def create_hypothesis(
    hypothesis_id: str,
    statement: str,
    intervention: str,
    expected_outcome: str,
    primary_metric: str,
    target_value: float,
    improvement_percent: float,
    hypothesis_type: HypothesisType = HypothesisType.PERFORMANCE,
    created_by: str = "TAA1st",
    **kwargs,
) -> Hypothesis:
    """
    Factory function to create a well-formed Hypothesis.

    Args:
        hypothesis_id: Unique ID (e.g., "H61")
        statement: Full hypothesis statement
        intervention: What is being changed
        expected_outcome: What result is expected
        primary_metric: Metric to measure
        target_value: Target value to achieve
        improvement_percent: Expected % improvement
        hypothesis_type: Type of hypothesis
        created_by: Agent creating the hypothesis
        **kwargs: Additional fields

    Returns:
        Hypothesis instance
    """
    return Hypothesis(
        hypothesis_id=hypothesis_id,
        statement=statement,
        intervention=intervention,
        expected_outcome=expected_outcome,
        primary_metric=primary_metric,
        target_value=target_value,
        improvement_percent=improvement_percent,
        hypothesis_type=hypothesis_type,
        created_by=created_by,
        **kwargs,
    )


def calculate_nnp(
    success_rate: float,
    quality_score: float,
    speed_score: float,
    cost_factor: float,
    error_rate: float,
) -> float:
    """
    Calculate NNP (Net Negative Prediction) score.

    Formula:
    NNP = (Success_Rate × Quality_Score × Speed_Score) - (Cost_Factor + Error_Rate)

    All inputs should be normalized to 0-1 scale.

    Args:
        success_rate: Success rate (0-1)
        quality_score: Quality score (0-1)
        speed_score: Speed score (0-1, where 1 = fastest)
        cost_factor: Cost penalty (0-1, where 0 = cheapest)
        error_rate: Error rate (0-1, where 0 = no errors)

    Returns:
        NNP score (0-1), where:
        - ≥ 0.70: KEEP (production ready)
        - 0.40-0.69: INTEGRATE (needs work)
        - < 0.40: OMIT (prune/archive)
    """
    # Calculate positive component (weighted geometric mean)
    positive = (success_rate * 0.5 + quality_score * 0.3 + speed_score * 0.2)

    # Calculate negative component
    negative = (cost_factor * 0.4 + error_rate * 0.6)

    # NNP calculation
    nnp = positive - negative

    # Normalize to 0-1
    nnp_normalized = max(0.0, min(1.0, nnp))

    return nnp_normalized


def determine_kio_decision(nnp_score: float) -> KIODecision:
    """
    Determine KIO decision from NNP score.

    Args:
        nnp_score: NNP score (0-1)

    Returns:
        KIODecision (KEEP/INTEGRATE/OMIT)
    """
    if nnp_score >= 0.70:
        return KIODecision.KEEP
    elif nnp_score >= 0.40:
        return KIODecision.INTEGRATE
    else:
        return KIODecision.OMIT


if __name__ == "__main__":
    """Demo H0M framework"""
    print("\n" + "=" * 70)
    print("H0M FRAMEWORK - DEMO")
    print("=" * 70)

    # Create sample hypothesis
    print("\n1. CREATE HYPOTHESIS")
    print("-" * 70)
    h61 = create_hypothesis(
        hypothesis_id="H61",
        statement="If we add semantic caching to Gmail agent, then API cost will decrease by ≥30%",
        intervention="Add semantic prompt caching to Gmail draft generation",
        expected_outcome="30% reduction in API costs while maintaining quality",
        primary_metric="api_cost_per_draft_usd",
        target_value=0.015,  # $0.015 per draft (30% reduction from $0.02)
        improvement_percent=-30.0,  # Negative = cost reduction
        baseline_value=0.02,
        duration_days=7,
        priority="P0",
        tags=["cost-optimization", "gmail-agent", "caching"],
    )
    print(f"Hypothesis: {h61.hypothesis_id}")
    print(f"Statement: {h61.statement}")
    print(f"Metric: {h61.primary_metric}")
    print(f"Target: {h61.target_value} ({h61.improvement_percent}% improvement)")

    # Calculate NNP
    print("\n2. CALCULATE NNP SCORE")
    print("-" * 70)
    nnp = calculate_nnp(
        success_rate=0.95,  # 95% success rate
        quality_score=0.90,  # 90% quality
        speed_score=0.85,  # Fast (P95 < 5s)
        cost_factor=0.20,  # Low cost
        error_rate=0.05,  # 5% error rate
    )
    print(f"NNP Score: {nnp:.3f}")
    decision = determine_kio_decision(nnp)
    print(f"KIO Decision: {decision.value.upper()}")

    # Create outcome
    print("\n3. CREATE OUTCOME")
    print("-" * 70)
    outcome = Outcome(
        outcome_id="O61-001",
        hypothesis_id="H61",
        measured_by="TAA1sc",
        metric_name="api_cost_per_draft_usd",
        observed_value=0.014,  # Actually achieved $0.014
        baseline_value=0.02,
        target_value=0.015,
        actual_improvement_percent=0.0,  # Will be auto-calculated
        sample_size=150,
        p_value=0.003,
        is_significant=True,
        conclusion="Hypothesis VALIDATED: 30% cost reduction achieved",
        recommendation="KEEP: Deploy to production",
    )
    print(f"Outcome: {outcome.outcome_id}")
    print(f"Observed: ${outcome.observed_value:.4f}")
    print(f"Improvement: {outcome.actual_improvement_percent:.1f}%")
    print(f"p-value: {outcome.p_value:.4f} {'✅ SIGNIFICANT' if outcome.is_significant else '❌ NOT SIGNIFICANT'}")

    print("\n" + "=" * 70)
    print("H0M FRAMEWORK READY")
    print("=" * 70)
