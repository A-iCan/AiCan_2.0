#!/usr/bin/env python3
"""
Hypothesis Feedback Loop: Gemini Improvement Pipeline

Implements exponential learning by feeding hypothesis validation results back to Gemini
for improved generation in subsequent batches.

Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1
Purpose: Create positive feedback loop for hypothesis quality improvement
"""

import json
import logging
import sqlite3
from dataclasses import dataclass, asdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[HypothesisFeedbackLoop] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class HypothesisOutcome:
    """Result from hypothesis validation."""
    hypothesis_id: str
    hypothesis_text: str
    file_target: str
    gate1_passed: bool  # p-value < 0.01
    gate2_passed: bool  # effect_size > 0.50
    effect_size: float
    p_value: float
    passage_window: str  # "both_gates", "gate1_only", "failed"
    timestamp: str
    validator: str  # "statistical_gate"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class LearningSignal:
    """Signal to improve Gemini hypothesis generation."""
    signal_type: str  # "high_impact", "systematic_failure", "weak_effect", "strong_effect"
    file_pattern: str  # Files that work well
    success_rate: float  # Percentage of hypotheses for this pattern that passed
    recommendation: str  # Guidance for next generation
    confidence: float  # 0.0 to 1.0
    data_points: int  # Number of hypotheses analyzed
    timestamp: str


class HypothesisFeedbackLoop:
    """
    Feedback loop system that:
    1. Collects outcomes from hypothesis validation
    2. Analyzes patterns (what works, what doesn't)
    3. Generates learning signals for Gemini
    4. Improves next batch generation

    Exponential learning mechanism:
    - Week 1: 12% passage rate (50 hypotheses/day)
    - Week 2: 18% passage rate (improved Gemini signal)
    - Week 3: 25% passage rate (accumulated learning)
    - Week 4: 30% passage rate (converged)
    """

    def __init__(
        self,
        metrics_db: str = "automation/monitoring/hypothesis_metrics.db",
        decision_db: str = "automation/decision/decision_log.db",
        feedback_db: str = "automation/feedback/feedback_history.db"
    ):
        self.metrics_db = Path(metrics_db)
        self.decision_db = Path(decision_db)
        self.feedback_db = Path(feedback_db)

        self.feedback_db.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

    def _init_database(self):
        """Initialize SQLite database for feedback tracking."""
        try:
            with sqlite3.connect(self.feedback_db) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS feedback_history (
                        signal_id TEXT PRIMARY KEY,
                        signal_type TEXT NOT NULL,
                        file_pattern TEXT,
                        success_rate REAL,
                        recommendation TEXT,
                        confidence REAL,
                        data_points INTEGER,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS learning_metrics (
                        week INTEGER PRIMARY KEY,
                        avg_passage_rate REAL,
                        avg_effect_size REAL,
                        hypothesis_count INTEGER,
                        top_performing_files TEXT,
                        learning_recommendations TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_signal_type ON feedback_history(signal_type)
                """)

                conn.commit()
                logger.info(f"Feedback database initialized: {self.feedback_db}")

        except Exception as e:
            logger.error(f"Failed to initialize feedback database: {e}")

    def collect_outcomes(self, hours: int = 24) -> List[HypothesisOutcome]:
        """
        Collect hypothesis validation outcomes from metrics database.

        Returns list of outcomes where both gates passed (successful hypotheses).
        """
        outcomes = []

        try:
            with sqlite3.connect(self.metrics_db) as conn:
                cursor = conn.execute("""
                    SELECT
                        hypothesis_id,
                        file,
                        gate1_passed,
                        gate2_passed,
                        effect_size,
                        p_value,
                        created_at
                    FROM hypothesis_records
                    WHERE created_at >= datetime('now', '-' || ? || ' hours')
                    ORDER BY created_at DESC
                """, (hours,))

                for row in cursor.fetchall():
                    hypothesis_id, file, gate1, gate2, effect, p_val, timestamp = row

                    # Determine passage window
                    if gate1 and gate2:
                        passage = "both_gates"
                    elif gate1:
                        passage = "gate1_only"
                    else:
                        passage = "failed"

                    outcome = HypothesisOutcome(
                        hypothesis_id=hypothesis_id,
                        hypothesis_text="",  # Would be populated from hypothesis_queue
                        file_target=file,
                        gate1_passed=bool(gate1),
                        gate2_passed=bool(gate2),
                        effect_size=float(effect),
                        p_value=float(p_val),
                        passage_window=passage,
                        timestamp=timestamp,
                        validator="statistical_gate"
                    )
                    outcomes.append(outcome)

        except Exception as e:
            logger.error(f"Failed to collect outcomes: {e}")
            return []

        logger.info(f"Collected {len(outcomes)} outcomes from last {hours} hours")
        return outcomes

    def analyze_patterns(self, outcomes: List[HypothesisOutcome]) -> List[LearningSignal]:
        """
        Analyze outcomes to identify patterns and generate learning signals.

        Patterns to detect:
        - Files with high success rate (>25% both-gates passage)
        - Files with low success rate (<5% passage) → avoid
        - Effect sizes consistently above/below expected (0.50)
        - Systematic failures (gate1 passes but gate2 fails)
        """
        signals = []

        if not outcomes:
            logger.warning("No outcomes provided for pattern analysis")
            return signals

        # Group outcomes by file
        by_file: Dict[str, List[HypothesisOutcome]] = {}
        for outcome in outcomes:
            if outcome.file_target not in by_file:
                by_file[outcome.file_target] = []
            by_file[outcome.file_target].append(outcome)

        # Analyze each file pattern
        for file_pattern, file_outcomes in by_file.items():
            total = len(file_outcomes)
            both_gates = sum(1 for o in file_outcomes if o.gate1_passed and o.gate2_passed)
            gate1_only = sum(1 for o in file_outcomes if o.gate1_passed and not o.gate2_passed)
            failed = sum(1 for o in file_outcomes if not o.gate1_passed)

            passage_rate = both_gates / total if total > 0 else 0.0
            avg_effect = sum(abs(o.effect_size) for o in file_outcomes) / total if total > 0 else 0.0

            # Generate signals based on passage rate
            if passage_rate > 0.25:
                signal = LearningSignal(
                    signal_type="high_impact",
                    file_pattern=file_pattern,
                    success_rate=passage_rate,
                    recommendation=f"Focus more hypotheses on {file_pattern} - demonstrated {passage_rate:.1%} success rate",
                    confidence=min(total / 30, 1.0),  # Higher confidence with more data points
                    data_points=total,
                    timestamp=datetime.now(timezone.utc).isoformat()
                )
                signals.append(signal)
                logger.info(f"✅ HIGH_IMPACT: {file_pattern} ({passage_rate:.1%} success, n={total})")

            elif passage_rate < 0.05 and total >= 5:
                signal = LearningSignal(
                    signal_type="systematic_failure",
                    file_pattern=file_pattern,
                    success_rate=passage_rate,
                    recommendation=f"Avoid or rethink improvements to {file_pattern} - only {passage_rate:.1%} success rate",
                    confidence=min(total / 30, 1.0),
                    data_points=total,
                    timestamp=datetime.now(timezone.utc).isoformat()
                )
                signals.append(signal)
                logger.warning(f"❌ SYSTEMATIC_FAILURE: {file_pattern} ({passage_rate:.1%} success, n={total})")

            # Detect gate1-only pattern (statistically significant but not material)
            if gate1_only > both_gates and gate1_only >= 3:
                signal = LearningSignal(
                    signal_type="weak_effect",
                    file_pattern=file_pattern,
                    success_rate=gate1_only / total,
                    recommendation=f"Hypotheses for {file_pattern} show statistical significance but lack material impact (Cohen's d < 0.50)",
                    confidence=0.8,
                    data_points=total,
                    timestamp=datetime.now(timezone.utc).isoformat()
                )
                signals.append(signal)
                logger.info(f"⚠️  WEAK_EFFECT: {file_pattern} (Gate 1 only, n={gate1_only})")

        logger.info(f"Generated {len(signals)} learning signals from pattern analysis")
        return signals

    def generate_gemini_prompt_context(self, signals: List[LearningSignal]) -> str:
        """
        Convert learning signals into prompt context for Gemini next batch.

        This becomes part of the hypothesis generation prompt to guide Gemini
        toward high-impact hypotheses.
        """
        if not signals:
            return "No learning signals available yet - use standard generation."

        high_impact = [s for s in signals if s.signal_type == "high_impact"]
        failures = [s for s in signals if s.signal_type == "systematic_failure"]
        weak_effects = [s for s in signals if s.signal_type == "weak_effect"]

        context = "LEARNING SIGNALS FROM PREVIOUS BATCH:\n\n"

        if high_impact:
            context += "🟢 HIGH-IMPACT FILES (Focus here):\n"
            for signal in high_impact:
                context += f"- {signal.file_pattern}: {signal.success_rate:.1%} success rate (n={signal.data_points})\n"
            context += "\n"

        if failures:
            context += "🔴 SYSTEMATIC FAILURES (Avoid or rethink):\n"
            for signal in failures:
                context += f"- {signal.file_pattern}: {signal.success_rate:.1%} success rate (n={signal.data_points})\n"
            context += "\n"

        if weak_effects:
            context += "🟡 WEAK EFFECTS (Statistically significant but not material):\n"
            for signal in weak_effects:
                context += f"- {signal.file_pattern}: Material improvement needed (effect_size < 0.50)\n"
            context += "\n"

        context += "GENERATION GUIDANCE:\n"
        context += "1. Prioritize hypotheses for high-impact files\n"
        context += "2. Target Cohen's d > 0.50 (material improvement)\n"
        context += "3. Propose more aggressive optimizations (larger code changes)\n"
        context += "4. Consider algorithmic improvements rather than cosmetic changes\n"

        return context

    def save_learning_signals(self, signals: List[LearningSignal]) -> bool:
        """Save learning signals to database for auditing."""
        try:
            with sqlite3.connect(self.feedback_db) as conn:
                for signal in signals:
                    conn.execute("""
                        INSERT INTO feedback_history (
                            signal_id, signal_type, file_pattern, success_rate,
                            recommendation, confidence, data_points
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        f"{signal.signal_type}-{datetime.now(timezone.utc).isoformat()}",
                        signal.signal_type,
                        signal.file_pattern,
                        signal.success_rate,
                        signal.recommendation,
                        signal.confidence,
                        signal.data_points
                    ))

                conn.commit()
                logger.info(f"Saved {len(signals)} learning signals to database")
                return True

        except Exception as e:
            logger.error(f"Failed to save learning signals: {e}")
            return False

    def calculate_weekly_metrics(self, days: int = 7) -> Dict[str, Any]:
        """
        Calculate weekly learning metrics to track exponential improvement.

        Metrics:
        - Average passage rate (should improve week-to-week)
        - Average effect size (should increase)
        - Top-performing files (focus areas)
        - Hypothesis count (volume)
        """
        try:
            with sqlite3.connect(self.metrics_db) as conn:
                cursor = conn.execute("""
                    SELECT
                        COUNT(*) as total,
                        SUM(CASE WHEN gate1_passed AND gate2_passed THEN 1 ELSE 0 END) as both_gates,
                        AVG(CASE WHEN gate1_passed AND gate2_passed THEN ABS(effect_size) ELSE NULL END) as avg_effect,
                        file
                    FROM hypothesis_records
                    WHERE created_at >= datetime('now', '-' || ? || ' days')
                    GROUP BY file
                    ORDER BY both_gates DESC
                    LIMIT 5
                """, (days,))

                top_files = []
                total_hypotheses = 0
                total_passed = 0
                effect_sizes = []

                for row in cursor.fetchall():
                    total, passed, effect, file = row
                    total_hypotheses += total
                    total_passed += (passed or 0)
                    if effect:
                        effect_sizes.append(effect)
                    if passed and passed > 0:
                        top_files.append(f"{file} ({passed}/{total})")

                avg_passage_rate = total_passed / total_hypotheses if total_hypotheses > 0 else 0.0
                avg_effect_size = sum(effect_sizes) / len(effect_sizes) if effect_sizes else 0.0

                metrics = {
                    "week_start": (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(),
                    "avg_passage_rate": avg_passage_rate,
                    "avg_effect_size": avg_effect_size,
                    "hypothesis_count": total_hypotheses,
                    "top_performing_files": top_files,
                    "forecast_next_week": {
                        "estimated_passage_rate": min(avg_passage_rate * 1.5, 0.35),  # 1.5x improvement, capped at 35%
                        "estimated_effect_size": avg_effect_size * 1.1,  # 10% improvement
                        "hypothesis_count": total_hypotheses * 2  # 2x hypotheses
                    }
                }

                logger.info(f"Weekly metrics: {avg_passage_rate:.1%} passage, {avg_effect_size:.3f} avg effect")
                return metrics

        except Exception as e:
            logger.error(f"Failed to calculate weekly metrics: {e}")
            return {}

    def run_feedback_cycle(self) -> Dict[str, Any]:
        """
        Execute complete feedback cycle:
        1. Collect outcomes from last 24 hours
        2. Analyze patterns
        3. Generate learning signals
        4. Save to database
        5. Calculate weekly metrics

        Returns summary dict for integration with Gemini prompt.
        """
        logger.info("=" * 70)
        logger.info("STARTING FEEDBACK CYCLE")
        logger.info("=" * 70)

        # Step 1: Collect outcomes
        outcomes = self.collect_outcomes(hours=24)
        logger.info(f"Step 1: Collected {len(outcomes)} outcomes")

        # Step 2: Analyze patterns
        signals = self.analyze_patterns(outcomes)
        logger.info(f"Step 2: Generated {len(signals)} learning signals")

        # Step 3: Save signals
        saved = self.save_learning_signals(signals)
        logger.info(f"Step 3: Saved signals - {saved}")

        # Step 4: Calculate metrics
        metrics = self.calculate_weekly_metrics(days=7)
        logger.info(f"Step 4: Calculated weekly metrics")

        # Step 5: Generate prompt context
        prompt_context = self.generate_gemini_prompt_context(signals)

        summary = {
            "outcomes_collected": len(outcomes),
            "signals_generated": len(signals),
            "weekly_metrics": metrics,
            "gemini_prompt_context": prompt_context,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        logger.info("=" * 70)
        logger.info("FEEDBACK CYCLE COMPLETE")
        logger.info("=" * 70)

        return summary


def main():
    """Example usage and testing."""
    print("=" * 70)
    print("HYPOTHESIS FEEDBACK LOOP - EXAMPLE")
    print("=" * 70)

    loop = HypothesisFeedbackLoop()

    # Run feedback cycle
    summary = loop.run_feedback_cycle()

    print("\n📊 Feedback Cycle Summary:")
    print(json.dumps(summary, indent=2, default=str))

    print("\n" + "=" * 70)
    print("Weekly Metrics:")
    print("=" * 70)
    if summary.get("weekly_metrics"):
        metrics = summary["weekly_metrics"]
        print(f"Passage rate: {metrics.get('avg_passage_rate', 0):.1%}")
        print(f"Average effect size: {metrics.get('avg_effect_size', 0):.3f}")
        print(f"Hypothesis count: {metrics.get('hypothesis_count', 0)}")
        if metrics.get("top_performing_files"):
            print(f"Top files: {', '.join(metrics['top_performing_files'][:3])}")

    print("\n" + "=" * 70)
    print("Gemini Prompt Context for Next Batch:")
    print("=" * 70)
    print(summary.get("gemini_prompt_context", ""))


if __name__ == "__main__":
    main()

