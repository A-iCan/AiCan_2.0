#!/usr/bin/env python3
"""
Net New Positive (NNP) Decision Engine
Classifies validated hypotheses as KEEP/INTEGRATE/OMIT based on benefit-cost analysis.

Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1
"""

import json
import logging
import sqlite3
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[NNPEngine] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Validated hypothesis from statistical gates."""
    hypothesis_id: str
    file: str
    change: str
    p_value: float
    effect_size: float  # Cohen's d
    gate1_passed: bool
    gate2_passed: bool
    sample_size_baseline: int
    sample_size_experiment: int
    test_type: str
    timestamp: str


@dataclass
class NNPScore:
    """Net New Positive score for decision-making."""
    hypothesis_id: str
    benefit_score: float  # [0, 1]
    cost_score: float  # [0, 1]
    nnp_score: float  # benefit - cost
    decision: Literal["KEEP", "INTEGRATE", "OMIT"]
    reasoning: str
    confidence: float  # [0, 1] confidence in decision
    timestamp: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class NNPDecisionEngine:
    """
    Net New Positive Decision Engine for AiCan Dev Scientific Method.

    Scores validated hypotheses and decides: KEEP (deploy) / INTEGRATE (monitor) / OMIT (archive)

    Decision Logic:
    - KEEP (NNP ≥ 0.40): Deploy immediately to staging
    - INTEGRATE (0.20 ≤ NNP < 0.40): Deploy with enhanced monitoring
    - OMIT (NNP < 0.20): Archive without deployment
    """

    # Decision thresholds
    KEEP_THRESHOLD = 0.40
    INTEGRATE_THRESHOLD = 0.20

    # Scoring weights
    EFFECT_SIZE_WEIGHT = 0.40  # Cohen's d impact
    PASSAGE_RATE_WEIGHT = 0.35  # How often improvement occurs
    EFFICIENCY_WEIGHT = 0.25  # Latency/memory gains

    COMPLEXITY_WEIGHT = 0.40  # Cost: lines added
    MAINTENANCE_WEIGHT = 0.35  # Cost: test coverage
    REGRESSION_RISK_WEIGHT = 0.25  # Cost: false positive risk

    def __init__(
        self,
        decision_db: str = "automation/decision/decision_log.db",
        validation_results: Optional[List[ValidationResult]] = None
    ):
        self.decision_db = Path(decision_db)
        self.decision_db.parent.mkdir(parents=True, exist_ok=True)
        self.validation_results = validation_results or []
        self._init_database()

    def _init_database(self):
        """Initialize SQLite database for decision logging."""
        try:
            with sqlite3.connect(self.decision_db) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS decisions (
                        hypothesis_id TEXT PRIMARY KEY,
                        hypothesis_file TEXT NOT NULL,
                        hypothesis_change TEXT NOT NULL,
                        benefit_score REAL NOT NULL,
                        cost_score REAL NOT NULL,
                        nnp_score REAL NOT NULL,
                        decision TEXT NOT NULL,
                        reasoning TEXT NOT NULL,
                        confidence REAL NOT NULL,
                        p_value REAL NOT NULL,
                        effect_size REAL NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_decision ON decisions(decision)
                """)
                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_nnp ON decisions(nnp_score)
                """)
                conn.commit()
                logger.info(f"Decision database initialized: {self.decision_db}")
        except Exception as e:
            logger.error(f"Failed to initialize decision database: {e}")

    def score_hypothesis(
        self,
        validation: ValidationResult,
        code_complexity: int = 0,  # Lines of code added
        test_coverage_impact: float = 0.0,  # Test count added
        base_regression_risk: float = 0.05  # FPR baseline
    ) -> NNPScore:
        """
        Calculate Net New Positive (NNP) score for hypothesis.

        Args:
            validation: Validated hypothesis from statistical gates
            code_complexity: Number of lines added
            test_coverage_impact: Number of tests added
            base_regression_risk: Estimated false positive rate

        Returns:
            NNPScore with decision and reasoning
        """
        timestamp = datetime.now(timezone.utc).isoformat()

        # BENEFIT SCORING
        # ==============
        # 1. Effect size score (Cohen's d normalized to [0, 1])
        effect_score = min(abs(validation.effect_size) / 2.0, 1.0)  # d=0.50→0.25, d=2.0→1.0

        # 2. Passage rate score (How consistently does this improve?)
        # For now, use gate passage as proxy (passed both gates = 1.0)
        passage_score = 1.0 if (validation.gate1_passed and validation.gate2_passed) else 0.0

        # 3. Efficiency score (estimated from effect size magnitude)
        # Larger effects suggest better efficiency gains
        efficiency_score = min(abs(validation.effect_size) / 1.5, 1.0)

        # Weighted benefit score
        benefit_score = (
            effect_score * self.EFFECT_SIZE_WEIGHT +
            passage_score * self.PASSAGE_RATE_WEIGHT +
            efficiency_score * self.EFFICIENCY_WEIGHT
        )

        # COST SCORING
        # ============
        # 1. Complexity cost (lines of code)
        # Assume: every 10 lines = 0.05 cost (up to 0.40 maximum)
        complexity_cost = min(code_complexity / 200.0, 0.40)

        # 2. Maintenance cost (test coverage burden)
        # Assume: 1 test = 0.03 cost (up to 0.35 maximum)
        maintenance_cost = min(test_coverage_impact / 11.67, 0.35)

        # 3. Regression risk cost
        # Based on p-value confidence and FPR baseline
        regression_cost = base_regression_risk if validation.gate1_passed else 0.20

        # Weighted cost score
        cost_score = (
            complexity_cost * self.COMPLEXITY_WEIGHT +
            maintenance_cost * self.MAINTENANCE_WEIGHT +
            regression_cost * self.REGRESSION_RISK_WEIGHT
        )

        # NNP CALCULATION AND DECISION
        # ============================
        nnp_score = benefit_score - cost_score

        # Determine decision and confidence
        if nnp_score >= self.KEEP_THRESHOLD:
            decision = "KEEP"
            confidence = min(nnp_score / 0.80, 1.0)  # Higher NNP = higher confidence
            reasoning = (
                f"Strong positive NNP score ({nnp_score:.2f}). "
                f"Benefits ({benefit_score:.2f}) significantly exceed costs ({cost_score:.2f}). "
                f"Recommend immediate deployment to staging."
            )

        elif nnp_score >= self.INTEGRATE_THRESHOLD:
            decision = "INTEGRATE"
            confidence = 0.65  # Moderate confidence for borderline cases
            reasoning = (
                f"Borderline positive NNP score ({nnp_score:.2f}). "
                f"Benefits ({benefit_score:.2f}) moderately exceed costs ({cost_score:.2f}). "
                f"Recommend deployment with enhanced monitoring and rollback ready."
            )

        else:
            decision = "OMIT"
            confidence = min((0.20 - nnp_score) / 0.20, 1.0)  # Negative score = high confidence to omit
            reasoning = (
                f"Insufficient NNP score ({nnp_score:.2f}). "
                f"Costs ({cost_score:.2f}) exceed or match benefits ({benefit_score:.2f}). "
                f"Recommend archival without deployment."
            )

        result = NNPScore(
            hypothesis_id=validation.hypothesis_id,
            benefit_score=benefit_score,
            cost_score=cost_score,
            nnp_score=nnp_score,
            decision=decision,
            reasoning=reasoning,
            confidence=confidence,
            timestamp=timestamp
        )

        logger.info(
            f"[{validation.hypothesis_id}] NNP Score: {nnp_score:.3f} → {decision} "
            f"(confidence: {confidence:.1%})"
        )

        return result

    def log_decision(self, nnp_score: NNPScore, validation: ValidationResult) -> bool:
        """
        Log decision to database for audit trail.

        Args:
            nnp_score: NNP score and decision
            validation: Original validation result

        Returns:
            True if logged successfully
        """
        try:
            with sqlite3.connect(self.decision_db) as conn:
                conn.execute("""
                    INSERT INTO decisions (
                        hypothesis_id, hypothesis_file, hypothesis_change,
                        benefit_score, cost_score, nnp_score, decision, reasoning, confidence,
                        p_value, effect_size
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    nnp_score.hypothesis_id,
                    validation.file,
                    validation.change,
                    nnp_score.benefit_score,
                    nnp_score.cost_score,
                    nnp_score.nnp_score,
                    nnp_score.decision,
                    nnp_score.reasoning,
                    nnp_score.confidence,
                    validation.p_value,
                    validation.effect_size
                ))
                conn.commit()
                logger.debug(f"Decision logged: {nnp_score.hypothesis_id}")
                return True

        except Exception as e:
            logger.error(f"Failed to log decision: {e}")
            return False

    def get_decisions_by_type(self, decision_type: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get decisions of a specific type (KEEP/INTEGRATE/OMIT)."""
        try:
            with sqlite3.connect(self.decision_db) as conn:
                cursor = conn.execute("""
                    SELECT * FROM decisions
                    WHERE decision = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                """, (decision_type, limit))

                columns = [description[0] for description in cursor.description]
                results = [dict(zip(columns, row)) for row in cursor.fetchall()]
                return results

        except Exception as e:
            logger.error(f"Failed to retrieve decisions: {e}")
            return []

    def get_decision_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get summary of decisions in last N hours."""
        try:
            with sqlite3.connect(self.decision_db) as conn:
                # Total decisions
                cursor = conn.execute("""
                    SELECT COUNT(*) as total,
                           SUM(CASE WHEN decision = 'KEEP' THEN 1 ELSE 0 END) as keep_count,
                           SUM(CASE WHEN decision = 'INTEGRATE' THEN 1 ELSE 0 END) as integrate_count,
                           SUM(CASE WHEN decision = 'OMIT' THEN 1 ELSE 0 END) as omit_count,
                           AVG(nnp_score) as avg_nnp,
                           AVG(confidence) as avg_confidence
                    FROM decisions
                    WHERE created_at >= datetime('now', '-' || ? || ' hours')
                """, (hours,))

                summary = {}
                row = cursor.fetchone()
                if row:
                    summary = {
                        "total_decisions": row[0] or 0,
                        "keep_count": row[1] or 0,
                        "integrate_count": row[2] or 0,
                        "omit_count": row[3] or 0,
                        "avg_nnp": round(row[4] or 0.0, 3),
                        "avg_confidence": round(row[5] or 0.0, 3),
                        "keep_rate": round((row[1] or 0) / max(row[0] or 1, 1), 3),
                    }

                return summary

        except Exception as e:
            logger.error(f"Failed to get decision summary: {e}")
            return {}


def main():
    """Example usage of NNP Decision Engine."""
    print("=" * 70)
    print("NNP DECISION ENGINE - EXAMPLE")
    print("=" * 70)

    engine = NNPDecisionEngine()

    # Example 1: Strong improvement (KEEP)
    print("\n1. Strong Improvement (Expected: KEEP)")
    print("-" * 70)
    validation1 = ValidationResult(
        hypothesis_id="hyp-001",
        file="blackjack/core/evaluator.py",
        change="Vectorize card evaluation matrix",
        p_value=0.0001,
        effect_size=0.89,
        gate1_passed=True,
        gate2_passed=True,
        sample_size_baseline=1000,
        sample_size_experiment=1000,
        test_type="welch_ttest",
        timestamp=datetime.now(timezone.utc).isoformat()
    )

    score1 = engine.score_hypothesis(
        validation1,
        code_complexity=45,
        test_coverage_impact=3,
        base_regression_risk=0.05
    )
    print(f"NNP Score: {score1.nnp_score:.3f}")
    print(f"Decision: {score1.decision}")
    print(f"Reasoning: {score1.reasoning}")
    print()

    # Example 2: Borderline improvement (INTEGRATE)
    print("2. Borderline Improvement (Expected: INTEGRATE)")
    print("-" * 70)
    validation2 = ValidationResult(
        hypothesis_id="hyp-002",
        file="blackjack/core/bet_sizing.py",
        change="Add Kelly criterion for bet sizing",
        p_value=0.005,
        effect_size=0.52,
        gate1_passed=True,
        gate2_passed=True,
        sample_size_baseline=800,
        sample_size_experiment=800,
        test_type="mann_whitney_u",
        timestamp=datetime.now(timezone.utc).isoformat()
    )

    score2 = engine.score_hypothesis(
        validation2,
        code_complexity=80,
        test_coverage_impact=5,
        base_regression_risk=0.08
    )
    print(f"NNP Score: {score2.nnp_score:.3f}")
    print(f"Decision: {score2.decision}")
    print(f"Reasoning: {score2.reasoning}")
    print()

    # Example 3: Weak improvement (OMIT)
    print("3. Weak Improvement (Expected: OMIT)")
    print("-" * 70)
    validation3 = ValidationResult(
        hypothesis_id="hyp-003",
        file="blackjack/core/hand_valuation.py",
        change="Minor edge case handling",
        p_value=0.08,
        effect_size=0.35,
        gate1_passed=False,
        gate2_passed=True,
        sample_size_baseline=300,
        sample_size_experiment=300,
        test_type="welch_ttest",
        timestamp=datetime.now(timezone.utc).isoformat()
    )

    score3 = engine.score_hypothesis(
        validation3,
        code_complexity=120,
        test_coverage_impact=2,
        base_regression_risk=0.12
    )
    print(f"NNP Score: {score3.nnp_score:.3f}")
    print(f"Decision: {score3.decision}")
    print(f"Reasoning: {score3.reasoning}")
    print()

    # Log decisions
    for score, validation in [(score1, validation1), (score2, validation2), (score3, validation3)]:
        engine.log_decision(score, validation)

    # Get summary
    print("=" * 70)
    print("DECISION SUMMARY (Last 24h)")
    print("=" * 70)
    summary = engine.get_decision_summary(24)
    for key, value in summary.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
