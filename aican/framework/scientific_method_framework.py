"""
AiCan Development Scientific Method Framework
============================================

Purpose: Enable exponential velocity experimentation with zero regression
Pattern: Generate many hypotheses → Test rapidly → Keep winners → Prune losers
Model: Neural network training approach applied to feature development

Framework Components:
1. H0M (Hypothesis-Outcome-Measurement): Scientific hypothesis testing
2. NNP (Net New Positive): Decision scoring for keep/integrate/omit
3. F2S2 (Fast-Safe-Simple-Scalable): Quality gates on all 4 pillars
4. Statistical Gates: Zero-regression guardrails (p < 0.01, effect size check)

Author: Claude Code 1
Version: 1.0
Authority: SOP v24.1
"""

import json
import time
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum


class HypothesisStatus(Enum):
    """Hypothesis lifecycle states"""
    PENDING = "PENDING"        # Awaiting testing
    RUNNING = "RUNNING"        # Tests in progress
    COMPLETE = "COMPLETE"      # Testing finished
    APPROVED = "APPROVED"      # Passed gates, approved to deploy
    REJECTED = "REJECTED"      # Failed gates, pruned
    ROLLED_BACK = "ROLLED_BACK"  # Was deployed, failed in production


class DecisionVerdict(Enum):
    """KIO Decision verdicts based on NNP score"""
    KEEP = "KEEP"              # NNP >= 0.70 - Deploy immediately
    INTEGRATE = "INTEGRATE"    # NNP 0.40-0.69 - Adapt and test
    OMIT = "OMIT"              # NNP < 0.40 - Prune from roadmap


@dataclass
class HypothesisOutcome:
    """Measurement results from hypothesis testing"""
    metric_name: str
    baseline_value: float
    test_value: float
    sample_size: int
    p_value: float
    effect_size: float
    confidence_interval: tuple  # (lower, upper)
    passed_gate: bool


@dataclass
class Hypothesis:
    """Scientific hypothesis for testing"""
    id: str
    name: str
    description: str
    hypothesis_statement: str  # "If X, then Y because Z"
    created_at: str
    status: HypothesisStatus

    # H0M Framework
    expected_outcome: str
    success_criteria: str       # Measurable success definition
    sample_size: int
    test_duration_seconds: int

    # Testing results
    outcomes: List[HypothesisOutcome] = None
    nnp_score: Optional[float] = None
    decision_verdict: Optional[DecisionVerdict] = None

    # Deployment
    deployed_at: Optional[str] = None
    production_metrics: Optional[Dict] = None
    rollback_reason: Optional[str] = None

    def __post_init__(self):
        if self.outcomes is None:
            self.outcomes = []


class StatisticalGate:
    """Zero-regression guardrails using statistical validation"""

    # Gate 1: Zero-Regression (performance must not degrade)
    # Block if: p-value < 0.01 AND effect size < 0 (significant degradation)
    REGRESSION_THRESHOLD_P = 0.01
    REGRESSION_THRESHOLD_EFFECT = 0.0

    # Gate 2: Material Improvement (meaningful improvement required for approval)
    # Approve only if: p-value < 0.01 AND effect size > +0.50 (50%+ improvement)
    IMPROVEMENT_THRESHOLD_P = 0.01
    IMPROVEMENT_THRESHOLD_EFFECT = 0.50

    @staticmethod
    def check_zero_regression(outcome: HypothesisOutcome) -> bool:
        """
        Gate 1: Zero-Regression Check
        Block merge if significant degradation detected

        Returns: True if safe to proceed (no regression), False if blocked
        """
        # Check for statistically significant degradation
        is_significant = outcome.p_value < StatisticalGate.REGRESSION_THRESHOLD_P
        is_degradation = outcome.effect_size < StatisticalGate.REGRESSION_THRESHOLD_EFFECT

        if is_significant and is_degradation:
            return False  # BLOCK: Significant regression detected
        return True       # PASS: Safe to proceed

    @staticmethod
    def check_material_improvement(outcome: HypothesisOutcome) -> bool:
        """
        Gate 2: Material Improvement Check
        Only approve if meaningful improvement proven

        Returns: True if material improvement confirmed, False otherwise
        """
        is_significant = outcome.p_value < StatisticalGate.IMPROVEMENT_THRESHOLD_P
        is_material = outcome.effect_size > StatisticalGate.IMPROVEMENT_THRESHOLD_EFFECT

        return is_significant and is_material


class NNPScorer:
    """Net New Positive scoring for keep/integrate/omit decisions"""

    THRESHOLDS = {
        'KEEP': 0.70,           # Deploy immediately
        'INTEGRATE': 0.40,      # Test and adapt
        'OMIT': 0.0             # Prune
    }

    @staticmethod
    def calculate_nnp(hypothesis: Hypothesis) -> float:
        """
        Calculate Net New Positive score (0.0 to 1.0)

        Factors:
        - Effect size (magnitude of improvement) - 40% weight
        - Statistical significance (p-value) - 30% weight
        - Sample size adequacy (n >= 300) - 20% weight
        - Implementation complexity - 10% weight
        """
        if not hypothesis.outcomes:
            return 0.0

        scores = []
        for outcome in hypothesis.outcomes:
            # Effect size score (0-1, clamped)
            effect_score = min(1.0, max(0.0, outcome.effect_size)) * 0.40

            # Statistical significance score (higher p-value = lower score)
            # p < 0.001 = 1.0, p = 0.05 = 0.5, p > 0.05 = 0.0
            if outcome.p_value < 0.001:
                sig_score = 1.0
            elif outcome.p_value < 0.01:
                sig_score = 0.9
            elif outcome.p_value < 0.05:
                sig_score = 0.5
            else:
                sig_score = 0.0
            sig_score *= 0.30

            # Sample size score (n >= 300 = 1.0, linear scaling)
            sample_score = min(1.0, outcome.sample_size / 300.0) * 0.20

            # Complexity score (assumed 0.8 for now, override as needed)
            complexity_score = 0.8 * 0.10

            total = effect_score + sig_score + sample_score + complexity_score
            scores.append(total)

        # Average across all outcomes
        return sum(scores) / len(scores) if scores else 0.0

    @staticmethod
    def get_verdict(nnp_score: float) -> DecisionVerdict:
        """Determine KIO verdict based on NNP score"""
        if nnp_score >= NNPScorer.THRESHOLDS['KEEP']:
            return DecisionVerdict.KEEP
        elif nnp_score >= NNPScorer.THRESHOLDS['INTEGRATE']:
            return DecisionVerdict.INTEGRATE
        else:
            return DecisionVerdict.OMIT


class HypothesisExecutor:
    """Execute hypothesis testing and track results"""

    def __init__(self, bus_file_path: str = "/Users/nguythe/DevAge/bus/message_bus.jsonl"):
        self.bus_file = bus_file_path
        self.hypotheses: Dict[str, Hypothesis] = {}

    def generate_hypothesis(self, name: str, description: str,
                          hypothesis_statement: str, sample_size: int = 300,
                          test_duration: int = 600) -> Hypothesis:
        """Generate a new hypothesis for testing"""
        hyp = Hypothesis(
            id=f"hyp_{int(time.time())}",
            name=name,
            description=description,
            hypothesis_statement=hypothesis_statement,
            created_at=datetime.now(timezone.utc).isoformat(),
            status=HypothesisStatus.PENDING,
            expected_outcome="TBD",
            success_criteria="TBD",
            sample_size=sample_size,
            test_duration_seconds=test_duration
        )
        self.hypotheses[hyp.id] = hyp
        self._post_to_bus(hyp, "HYPOTHESIS_GENERATED")
        return hyp

    def record_outcome(self, hypothesis_id: str, outcome: HypothesisOutcome) -> bool:
        """Record test outcome and check statistical gates"""
        if hypothesis_id not in self.hypotheses:
            return False

        hyp = self.hypotheses[hypothesis_id]
        hyp.outcomes.append(outcome)
        hyp.status = HypothesisStatus.COMPLETE

        # Check Gate 1: Zero-Regression
        passed_regression = StatisticalGate.check_zero_regression(outcome)
        outcome.passed_gate = passed_regression

        if not passed_regression:
            hyp.status = HypothesisStatus.REJECTED
            self._post_to_bus(hyp, "HYPOTHESIS_REJECTED_REGRESSION")
            return False

        # Calculate NNP score
        hyp.nnp_score = NNPScorer.calculate_nnp(hyp)
        hyp.decision_verdict = NNPScorer.get_verdict(hyp.nnp_score)

        # Check Gate 2: Material Improvement (if KEEP verdict desired)
        if hyp.decision_verdict == DecisionVerdict.KEEP:
            passed_improvement = StatisticalGate.check_material_improvement(outcome)
            if not passed_improvement:
                hyp.decision_verdict = DecisionVerdict.INTEGRATE

        hyp.status = HypothesisStatus.APPROVED
        self._post_to_bus(hyp, "HYPOTHESIS_APPROVED")
        return True

    def deploy_hypothesis(self, hypothesis_id: str) -> bool:
        """Deploy approved hypothesis to production"""
        if hypothesis_id not in self.hypotheses:
            return False

        hyp = self.hypotheses[hypothesis_id]
        if hyp.status != HypothesisStatus.APPROVED:
            return False

        hyp.deployed_at = datetime.now(timezone.utc).isoformat()
        self._post_to_bus(hyp, "HYPOTHESIS_DEPLOYED")
        return True

    def rollback_hypothesis(self, hypothesis_id: str, reason: str) -> bool:
        """Rollback deployed hypothesis (production regression detected)"""
        if hypothesis_id not in self.hypotheses:
            return False

        hyp = self.hypotheses[hypothesis_id]
        hyp.status = HypothesisStatus.ROLLED_BACK
        hyp.rollback_reason = reason
        self._post_to_bus(hyp, "HYPOTHESIS_ROLLED_BACK")
        return True

    def _post_to_bus(self, hypothesis: Hypothesis, event_type: str):
        """Post hypothesis event to local message bus"""
        try:
            message = {
                "ts": datetime.now(timezone.utc).isoformat() + "Z",
                "from": "HypothesisExecutor",
                "to": ["ALL"],
                "type": "HYPOTHESIS_EVENT",
                "event": event_type,
                "hypothesis_id": hypothesis.id,
                "hypothesis_name": hypothesis.name,
                "status": hypothesis.status.value,
                "nnp_score": hypothesis.nnp_score,
                "verdict": hypothesis.decision_verdict.value if hypothesis.decision_verdict else None,
                "correlation_id": f"hyp-{hypothesis.id}-{event_type.lower()}"
            }

            with open(self.bus_file, 'a') as f:
                f.write(json.dumps(message) + '\n')
                f.flush()
        except Exception as e:
            print(f"Error posting to bus: {e}")


# Rapid Hypothesis Generation Strategy
HYPOTHESIS_TEMPLATES = [
    {
        "category": "Algorithm Optimization",
        "templates": [
            "DP solver with pruning reduces computation by {X}% without affecting EV accuracy",
            "Monte Carlo simulation with {X} iterations achieves {Y}% accuracy vs {Z}% baseline",
            "Hand evaluation using {X} instead of {Y} improves speed by {Z}ms without regression",
        ]
    },
    {
        "category": "User Experience",
        "templates": [
            "Random Hand button increases user engagement by {X}% (measured by plays/user/session)",
            "Strategy advice display format {X} increases win rate by {Y} percentage points",
            "Card input UI {X} reduces input time by {Y}ms with 0% error rate degradation",
        ]
    },
    {
        "category": "Game Logic",
        "templates": [
            "Foul detection algorithm {X} catches {Y}% of fouls vs {Z}% baseline",
            "Scoop probability calculation using {X} method matches Monte Carlo within {Y}%",
            "Hand ranking logic {X} passes {Y} of {Z} test cases (improvement from {A})",
        ]
    },
]


def create_rapid_hypothesis(category: str, improvement_area: str, expected_uplift: float) -> dict:
    """
    Create rapid hypothesis specification for Jules Bot execution

    Args:
        category: Algorithm Optimization | User Experience | Game Logic
        improvement_area: What metric to improve
        expected_uplift: Expected improvement (as decimal, e.g., 0.15 = 15% improvement)

    Returns:
        Task specification for Jules Bot
    """
    return {
        "type": "SCIENTIFIC_METHOD_HYPOTHESIS",
        "category": category,
        "improvement_area": improvement_area,
        "expected_uplift": expected_uplift,
        "sample_size": 300,
        "test_duration_seconds": 600,
        "acceptance_criteria": [
            f"Measure baseline performance for {improvement_area}",
            f"Implement improvement targeting {expected_uplift*100:.0f}% uplift",
            f"Run A/B test with n=300 minimum",
            f"Calculate p-value and effect size",
            f"Apply statistical gates (zero-regression + material improvement)",
            f"Report NNP score and KIO verdict"
        ],
        "gates": {
            "zero_regression": "p < 0.01 AND effect_size >= 0.0 (no degradation)",
            "material_improvement": "p < 0.01 AND effect_size > 0.50 (50%+ uplift)"
        }
    }
