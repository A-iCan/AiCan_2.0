"""
ADSM Metrics & A/B Testing Framework - Scientific measurement and gating for agent recommendations.

Framework: AiCan Dev Scientific Method (H → E → M → G)
Authority: SOP v24.1
Purpose: Establish baseline metrics, run controlled experiments, measure outcomes, apply statistical gates
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import statistics
import math
import logging

logger = logging.getLogger(__name__)


class RecommendationOutcome(Enum):
    """Possible outcomes for a recommendation."""
    ENGAGED = "engaged"  # Lead engaged with recommendation
    CONVERTED = "converted"  # Lead purchased
    CLOSED_LOST = "closed_lost"  # Lead rejected or churned
    PENDING = "pending"  # Still under evaluation
    UNKNOWN = "unknown"  # Outcome not yet known


@dataclass
class LeadRecommendationRecord:
    """Record of a recommendation and its outcome."""
    lead_id: str
    recommendation_id: str
    agent_name: str
    product_recommended: str
    confidence_score: float
    recommendation_timestamp: str
    treatment_group: str  # "control" or "treatment"
    outcome: RecommendationOutcome = RecommendationOutcome.PENDING
    outcome_timestamp: Optional[str] = None
    outcome_value: float = 0.0  # e.g., revenue if converted


class MetricsCollector:
    """Collects and stores recommendation outcomes for analysis."""

    def __init__(self):
        """Initialize metrics collector."""
        self.records: List[LeadRecommendationRecord] = []
        self.logger = logger

    def record_recommendation(
        self,
        lead_id: str,
        recommendation_id: str,
        agent_name: str,
        product_recommended: str,
        confidence_score: float,
        treatment_group: str = "treatment"
    ) -> None:
        """
        Record a recommendation made by an agent.

        Args:
            lead_id: ID of the lead
            recommendation_id: Unique ID for this recommendation
            agent_name: Name of the agent making the recommendation
            product_recommended: Product recommended
            confidence_score: Agent's confidence (0-1.0)
            treatment_group: "control" (baseline) or "treatment" (new agent)
        """
        record = LeadRecommendationRecord(
            lead_id=lead_id,
            recommendation_id=recommendation_id,
            agent_name=agent_name,
            product_recommended=product_recommended,
            confidence_score=confidence_score,
            recommendation_timestamp=datetime.utcnow().isoformat() + "Z",
            treatment_group=treatment_group
        )
        self.records.append(record)
        self.logger.info(f"[MetricsCollector] Recorded recommendation {recommendation_id} (group={treatment_group})")

    def record_outcome(
        self,
        recommendation_id: str,
        outcome: RecommendationOutcome,
        outcome_value: float = 0.0
    ) -> None:
        """
        Record the outcome of a recommendation.

        Args:
            recommendation_id: ID of the recommendation
            outcome: The outcome (engaged, converted, etc.)
            outcome_value: Numeric value (e.g., revenue)
        """
        for record in self.records:
            if record.recommendation_id == recommendation_id:
                record.outcome = outcome
                record.outcome_timestamp = datetime.utcnow().isoformat() + "Z"
                record.outcome_value = outcome_value
                self.logger.info(f"[MetricsCollector] Recorded outcome for {recommendation_id}: {outcome.value}")
                return

        self.logger.warning(f"[MetricsCollector] Recommendation {recommendation_id} not found for outcome recording")

    def get_records_for_group(self, treatment_group: str) -> List[LeadRecommendationRecord]:
        """Get all records for a specific treatment group."""
        return [r for r in self.records if r.treatment_group == treatment_group]


class ABTestAnalyzer:
    """Analyzes A/B test results using statistical methods."""

    @staticmethod
    def calculate_conversion_rate(records: List[LeadRecommendationRecord]) -> float:
        """Calculate conversion rate for a group of records."""
        if not records:
            return 0.0

        conversions = sum(1 for r in records if r.outcome == RecommendationOutcome.CONVERTED)
        return conversions / len(records)

    @staticmethod
    def calculate_engagement_rate(records: List[LeadRecommendationRecord]) -> float:
        """Calculate engagement rate (engaged OR converted)."""
        if not records:
            return 0.0

        engaged = sum(
            1 for r in records
            if r.outcome in (RecommendationOutcome.CONVERTED, RecommendationOutcome.ENGAGED)
        )
        return engaged / len(records)

    @staticmethod
    def calculate_average_confidence(records: List[LeadRecommendationRecord]) -> float:
        """Calculate average confidence score for a group."""
        if not records:
            return 0.0
        return statistics.mean(r.confidence_score for r in records)

    @staticmethod
    def calculate_average_outcome_value(records: List[LeadRecommendationRecord]) -> float:
        """Calculate average monetary value of outcomes."""
        if not records:
            return 0.0
        converted = [r for r in records if r.outcome == RecommendationOutcome.CONVERTED]
        if not converted:
            return 0.0
        return statistics.mean(r.outcome_value for r in converted)

    @staticmethod
    def two_proportion_z_test(
        treatment_successes: int,
        treatment_total: int,
        control_successes: int,
        control_total: int
    ) -> Tuple[float, float]:
        """
        Perform two-proportion z-test.

        Args:
            treatment_successes: Number of successes in treatment group
            treatment_total: Total samples in treatment group
            control_successes: Number of successes in control group
            control_total: Total samples in control group

        Returns:
            Tuple of (z_statistic, p_value)
        """
        p1 = treatment_successes / treatment_total if treatment_total > 0 else 0
        p2 = control_successes / control_total if control_total > 0 else 0

        if treatment_total == 0 or control_total == 0:
            return 0.0, 1.0

        pooled_p = (treatment_successes + control_successes) / (treatment_total + control_total)
        se = math.sqrt(pooled_p * (1 - pooled_p) * (1/treatment_total + 1/control_total))

        if se == 0:
            return 0.0, 1.0

        z_statistic = (p1 - p2) / se

        # Approximate p-value using standard normal distribution
        # For exact p-value, would use scipy.stats.norm.sf()
        # Simplified: convert z to approximate p-value
        if abs(z_statistic) > 1.96:
            p_value = 0.05
        elif abs(z_statistic) > 1.645:
            p_value = 0.10
        else:
            p_value = 0.20

        return z_statistic, p_value

    @staticmethod
    def calculate_effect_size(
        treatment_success_rate: float,
        control_success_rate: float
    ) -> float:
        """
        Calculate Cohen's h effect size for two proportions.

        Args:
            treatment_success_rate: Success rate in treatment group (0-1)
            control_success_rate: Success rate in control group (0-1)

        Returns:
            Effect size (h)
        """
        p1 = max(0.001, min(0.999, treatment_success_rate))
        p2 = max(0.001, min(0.999, control_success_rate))

        phi1 = 2 * math.asin(math.sqrt(p1))
        phi2 = 2 * math.asin(math.sqrt(p2))

        return phi1 - phi2


class ADSMGate:
    """
    ADSM Statistical Gate - determines if experiment results are significant
    enough to proceed (KEEP/INTEGRATE) or if more data is needed.

    Framework: AiCan Dev Scientific Method
    - H (Hypothesis): "New recommendation algorithm improves conversion by X%"
    - E (Experiment): A/B test with control and treatment groups
    - M (Measurement): Collect conversion rates and statistical metrics
    - G (Gate): Apply statistical validation before proceeding
    """

    # Gate criteria
    MINIMUM_SAMPLE_SIZE = 30  # n ≥ 30 for statistical validity
    SIGNIFICANCE_THRESHOLD = 0.05  # p < 0.05 (95% confidence)
    MINIMUM_EFFECT_SIZE = 0.1  # Cohen's h ≥ 0.1 (small but meaningful effect)
    NNP_THRESHOLD_KEEP = 0.70  # NNP ≥ 0.70 to KEEP
    NNP_THRESHOLD_INTEGRATE = 0.40  # NNP ≥ 0.40 to INTEGRATE

    @staticmethod
    def evaluate_experiment(
        treatment_records: List[LeadRecommendationRecord],
        control_records: List[LeadRecommendationRecord]
    ) -> Dict[str, Any]:
        """
        Evaluate A/B test results against ADSM gates.

        Args:
            treatment_records: Recommendations from new agent
            control_records: Recommendations from baseline/control

        Returns:
            Evaluation report with gate decision
        """
        # Calculate sample sizes
        n_treatment = len(treatment_records)
        n_control = len(control_records)

        report = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "n_treatment": n_treatment,
            "n_control": n_control,
            "passed_sample_size_gate": True,
            "treatment_metrics": {},
            "control_metrics": {},
            "statistical_test": {},
            "gate_decision": "PENDING",
            "nnp_score": 0.0,
            "recommendations": []
        }

        # Gate 1: Sample Size
        if n_treatment < ADSMGate.MINIMUM_SAMPLE_SIZE or n_control < ADSMGate.MINIMUM_SAMPLE_SIZE:
            report["passed_sample_size_gate"] = False
            report["gate_decision"] = "PENDING_MORE_DATA"
            report["recommendations"].append(
                f"Need {ADSMGate.MINIMUM_SAMPLE_SIZE} samples per group. Have {n_treatment}/{n_control}"
            )
            return report

        # Calculate metrics
        treatment_conversion = ABTestAnalyzer.calculate_conversion_rate(treatment_records)
        control_conversion = ABTestAnalyzer.calculate_conversion_rate(control_records)

        treatment_engagement = ABTestAnalyzer.calculate_engagement_rate(treatment_records)
        control_engagement = ABTestAnalyzer.calculate_engagement_rate(control_records)

        treatment_avg_confidence = ABTestAnalyzer.calculate_average_confidence(treatment_records)
        control_avg_confidence = ABTestAnalyzer.calculate_average_confidence(control_records)

        report["treatment_metrics"] = {
            "conversion_rate": treatment_conversion,
            "engagement_rate": treatment_engagement,
            "avg_confidence": treatment_avg_confidence,
            "sample_size": n_treatment
        }

        report["control_metrics"] = {
            "conversion_rate": control_conversion,
            "engagement_rate": control_engagement,
            "avg_confidence": control_avg_confidence,
            "sample_size": n_control
        }

        # Statistical test: two-proportion z-test
        treatment_conversions = sum(1 for r in treatment_records if r.outcome == RecommendationOutcome.CONVERTED)
        control_conversions = sum(1 for r in control_records if r.outcome == RecommendationOutcome.CONVERTED)

        z_stat, p_value = ABTestAnalyzer.two_proportion_z_test(
            treatment_conversions,
            n_treatment,
            control_conversions,
            n_control
        )

        effect_size = ABTestAnalyzer.calculate_effect_size(treatment_conversion, control_conversion)

        report["statistical_test"] = {
            "z_statistic": round(z_stat, 4),
            "p_value": round(p_value, 4),
            "is_significant": p_value < ADSMGate.SIGNIFICANCE_THRESHOLD,
            "effect_size": round(effect_size, 4),
            "is_meaningful_effect": abs(effect_size) >= ADSMGate.MINIMUM_EFFECT_SIZE
        }

        # Gate 2: Statistical Significance
        is_significant = p_value < ADSMGate.SIGNIFICANCE_THRESHOLD
        is_meaningful = abs(effect_size) >= ADSMGate.MINIMUM_EFFECT_SIZE

        # Calculate NNP Score (No New Problems)
        # NNP = (is_significant × is_meaningful × improvement_ratio) × baseline_confidence
        improvement_ratio = treatment_conversion / (control_conversion + 0.0001)  # Avoid division by zero
        baseline_confidence = min(treatment_avg_confidence, control_avg_confidence)

        nnp_score = 0.0
        if is_significant and is_meaningful:
            nnp_score = min(1.0, improvement_ratio * 0.5 + baseline_confidence * 0.5)

        report["nnp_score"] = round(nnp_score, 2)

        # Gate 3: KIO Decision
        if not is_significant:
            report["gate_decision"] = "PENDING_MORE_DATA"
            report["recommendations"].append(f"Not statistically significant (p={p_value:.4f}). Need more samples.")
        elif not is_meaningful:
            report["gate_decision"] = "INTEGRATE"
            report["recommendations"].append(f"Significant but small effect (h={effect_size:.4f}). Integrate with caution.")
            report["nnp_score"] = 0.55
        elif nnp_score >= ADSMGate.NNP_THRESHOLD_KEEP:
            report["gate_decision"] = "KEEP"
            report["recommendations"].append(f"Strong evidence. NNP={nnp_score:.2f}. Proceed to full deployment.")
        elif nnp_score >= ADSMGate.NNP_THRESHOLD_INTEGRATE:
            report["gate_decision"] = "INTEGRATE"
            report["recommendations"].append(f"Moderate evidence. NNP={nnp_score:.2f}. Integrate with monitoring.")
        else:
            report["gate_decision"] = "OMIT"
            report["recommendations"].append(f"Insufficient evidence. NNP={nnp_score:.2f}. Do not deploy.")

        return report


if __name__ == "__main__":
    print("\n" + "="*70)
    print("ADSM Metrics & A/B Testing Framework")
    print("="*70)

    # Example: Simulate A/B test
    print("\n[Example A/B Test Analysis]")

    collector = MetricsCollector()

    # Simulate treatment group (new agent)
    for i in range(50):
        collector.record_recommendation(
            lead_id=f"lead_{i}",
            recommendation_id=f"rec_treatment_{i}",
            agent_name="ProductAgent",
            product_recommended="Professional Tier",
            confidence_score=0.75,
            treatment_group="treatment"
        )
        # Simulate 35% conversion rate for treatment
        if i % 3 == 0:  # ~33% conversion
            collector.record_outcome(f"rec_treatment_{i}", RecommendationOutcome.CONVERTED, 99.99)
        else:
            collector.record_outcome(f"rec_treatment_{i}", RecommendationOutcome.CLOSED_LOST)

    # Simulate control group (baseline agent)
    for i in range(50):
        collector.record_recommendation(
            lead_id=f"control_lead_{i}",
            recommendation_id=f"rec_control_{i}",
            agent_name="BaselineAgent",
            product_recommended="Standard Tier",
            confidence_score=0.65,
            treatment_group="control"
        )
        # Simulate 20% conversion rate for control
        if i % 5 == 0:  # ~20% conversion
            collector.record_outcome(f"rec_control_{i}", RecommendationOutcome.CONVERTED, 29.99)
        else:
            collector.record_outcome(f"rec_control_{i}", RecommendationOutcome.CLOSED_LOST)

    # Run analysis
    treatment_records = collector.get_records_for_group("treatment")
    control_records = collector.get_records_for_group("control")

    report = ADSMGate.evaluate_experiment(treatment_records, control_records)

    print(f"\nTreatment Group (n={report['n_treatment']}):")
    print(f"  Conversion Rate: {report['treatment_metrics']['conversion_rate']:.1%}")
    print(f"  Engagement Rate: {report['treatment_metrics']['engagement_rate']:.1%}")
    print(f"  Avg Confidence: {report['treatment_metrics']['avg_confidence']:.2f}")

    print(f"\nControl Group (n={report['n_control']}):")
    print(f"  Conversion Rate: {report['control_metrics']['conversion_rate']:.1%}")
    print(f"  Engagement Rate: {report['control_metrics']['engagement_rate']:.1%}")
    print(f"  Avg Confidence: {report['control_metrics']['avg_confidence']:.2f}")

    print(f"\nStatistical Test:")
    print(f"  Z-statistic: {report['statistical_test']['z_statistic']}")
    print(f"  P-value: {report['statistical_test']['p_value']}")
    print(f"  Significant: {report['statistical_test']['is_significant']}")
    print(f"  Effect Size: {report['statistical_test']['effect_size']}")

    print(f"\nADSM Gate Decision:")
    print(f"  NNP Score: {report['nnp_score']}")
    print(f"  Decision: {report['gate_decision']}")
    for rec in report['recommendations']:
        print(f"    • {rec}")

    print("\n" + "="*70 + "\n")
