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
import os
from dataclasses import dataclass, asdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Gemini API imports
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("Gemini API not available - feedback loop will use fallback analysis")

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
        feedback_db: str = "automation/feedback/feedback_history.db",
        gemini_api_key: Optional[str] = None
    ):
        self.metrics_db = Path(metrics_db)
        self.decision_db = Path(decision_db)
        self.feedback_db = Path(feedback_db)

        self.feedback_db.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

        # Initialize Gemini API
        self.gemini_model = None
        if GEMINI_AVAILABLE:
            api_key = gemini_api_key or os.getenv("GEMINI_API_KEY")
            if api_key:
                try:
                    genai.configure(api_key=api_key)
                    # Try multiple model names for compatibility
                    # NOTE: gemini-1.5-flash is deprecated; use gemini-2.5-flash (current stable)
                    model_options = [
                        'models/gemini-2.5-flash',     # Recommended: Fast, efficient
                        'models/gemini-2.5-pro',        # Alternative: More capable
                        'models/gemini-2.0-flash',      # Fallback: Still available
                        'models/gemini-1.5-flash',      # Old: May not work
                        'gemini-2.5-flash',
                        'gemini-pro'
                    ]

                    for model_name in model_options:
                        try:
                            self.gemini_model = genai.GenerativeModel(model_name)
                            # Test if model works
                            test_response = self.gemini_model.generate_content("test")
                            logger.info(f"✅ Gemini API initialized with model: {model_name}")
                            break
                        except Exception as model_error:
                            logger.debug(f"Model {model_name} not available: {model_error}")
                            continue
                    else:
                        logger.warning("No Gemini models available - using fallback")
                except Exception as e:
                    logger.error(f"Failed to initialize Gemini API: {e}")
            else:
                logger.warning("GEMINI_API_KEY not found - using fallback analysis")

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

    def generate_learning_signal(
        self,
        outcomes: List[HypothesisOutcome],
        signals: List[LearningSignal]
    ) -> str:
        """
        Generate learning signal using Gemini API to analyze outcomes and improve future hypotheses.

        Takes hypothesis validation results and uses Gemini to generate insights for
        improving next batch generation.

        Args:
            outcomes: List of hypothesis outcomes from validation
            signals: Pattern analysis signals from analyze_patterns()

        Returns:
            JSON-formatted learning signal with recommendations for next hypothesis batch
        """
        if not outcomes:
            logger.warning("No outcomes provided for learning signal generation")
            return json.dumps({
                "status": "no_data",
                "recommendation": "Generate more hypotheses to collect outcome data"
            })

        # Prepare context for Gemini
        context = self._prepare_gemini_context(outcomes, signals)

        # Use Gemini if available, otherwise fallback to rule-based
        if self.gemini_model:
            try:
                learning_signal = self._generate_with_gemini(context)
                logger.info("✅ Learning signal generated using Gemini API")
                return learning_signal
            except Exception as e:
                logger.error(f"Gemini generation failed: {e}, using fallback")
                return self._generate_fallback_signal(context)
        else:
            logger.info("Using fallback learning signal generation")
            return self._generate_fallback_signal(context)

    def _prepare_gemini_context(
        self,
        outcomes: List[HypothesisOutcome],
        signals: List[LearningSignal]
    ) -> Dict[str, Any]:
        """Prepare context data for Gemini analysis."""
        # Calculate aggregate metrics
        total = len(outcomes)
        both_gates_passed = sum(1 for o in outcomes if o.gate1_passed and o.gate2_passed)
        gate1_only = sum(1 for o in outcomes if o.gate1_passed and not o.gate2_passed)
        failed = sum(1 for o in outcomes if not o.gate1_passed)

        # Group by file
        by_file: Dict[str, List[HypothesisOutcome]] = {}
        for outcome in outcomes:
            if outcome.file_target not in by_file:
                by_file[outcome.file_target] = []
            by_file[outcome.file_target].append(outcome)

        # Calculate per-file metrics
        file_metrics = []
        for file, file_outcomes in by_file.items():
            file_total = len(file_outcomes)
            file_passed = sum(1 for o in file_outcomes if o.gate1_passed and o.gate2_passed)
            avg_effect = sum(abs(o.effect_size) for o in file_outcomes) / file_total
            avg_pvalue = sum(o.p_value for o in file_outcomes) / file_total

            file_metrics.append({
                "file": file,
                "total_hypotheses": file_total,
                "passed_both_gates": file_passed,
                "passage_rate": file_passed / file_total if file_total > 0 else 0,
                "avg_effect_size": avg_effect,
                "avg_p_value": avg_pvalue
            })

        return {
            "aggregate_metrics": {
                "total_hypotheses": total,
                "both_gates_passed": both_gates_passed,
                "gate1_only_passed": gate1_only,
                "failed": failed,
                "overall_passage_rate": both_gates_passed / total if total > 0 else 0
            },
            "file_metrics": file_metrics,
            "pattern_signals": [
                {
                    "type": s.signal_type,
                    "file": s.file_pattern,
                    "success_rate": s.success_rate,
                    "recommendation": s.recommendation,
                    "confidence": s.confidence,
                    "data_points": s.data_points
                }
                for s in signals
            ]
        }

    def _generate_with_gemini(self, context: Dict[str, Any]) -> str:
        """Generate learning signal using Gemini API."""
        prompt = f"""You are an expert AI system analyzing hypothesis validation results for a blackjack strategy optimization framework.

CONTEXT:
{json.dumps(context, indent=2)}

TASK:
Analyze these hypothesis validation outcomes and generate actionable learning signals to improve future hypothesis generation.

GATES:
- Gate 1: Statistical significance (p-value < 0.01)
- Gate 2: Material improvement (Cohen's d > 0.50)

ANALYSIS REQUIRED:
1. Identify which files/strategies are most promising (high passage rates)
2. Identify which files/strategies are systematic failures (low passage rates)
3. Detect patterns in effect sizes (too small, too large, inconsistent)
4. Assess if hypotheses are targeting the right metrics
5. Provide specific recommendations for next batch generation

OUTPUT FORMAT (JSON):
{{
    "status": "success",
    "key_insights": [
        "insight 1",
        "insight 2",
        "insight 3"
    ],
    "high_impact_files": ["file1.py", "file2.py"],
    "avoid_files": ["file3.py"],
    "generation_strategy": {{
        "focus_areas": ["area1", "area2"],
        "hypothesis_characteristics": ["characteristic1", "characteristic2"],
        "effect_size_target": 0.60,
        "expected_improvements": ["improvement1", "improvement2"]
    }},
    "confidence": 0.85
}}

Generate the learning signal now:"""

        # Call Gemini API
        response = self.gemini_model.generate_content(prompt)

        # Extract and validate JSON response
        try:
            # Try to parse response as JSON
            response_text = response.text.strip()

            # Remove markdown code blocks if present
            if response_text.startswith("```json"):
                response_text = response_text.replace("```json", "").replace("```", "").strip()
            elif response_text.startswith("```"):
                response_text = response_text.replace("```", "").strip()

            learning_signal = json.loads(response_text)
            return json.dumps(learning_signal, indent=2)

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response as JSON: {e}")
            # Return raw response wrapped in JSON
            return json.dumps({
                "status": "partial",
                "raw_analysis": response.text,
                "error": f"Failed to parse structured response: {str(e)}"
            })

    def _generate_fallback_signal(self, context: Dict[str, Any]) -> str:
        """Generate learning signal using rule-based fallback when Gemini unavailable."""
        aggregate = context["aggregate_metrics"]
        file_metrics = context["file_metrics"]

        # Identify high and low performing files
        high_impact = [f for f in file_metrics if f["passage_rate"] > 0.20]
        avoid = [f for f in file_metrics if f["passage_rate"] < 0.05 and f["total_hypotheses"] >= 3]

        # Generate insights
        insights = []
        if aggregate["overall_passage_rate"] < 0.10:
            insights.append("Overall passage rate is low - hypotheses may be too conservative or targeting wrong metrics")
        if aggregate["gate1_only_passed"] > aggregate["both_gates_passed"]:
            insights.append("Many hypotheses pass statistical significance but lack material impact - aim for larger effect sizes")
        if high_impact:
            insights.append(f"Focus on high-performing files: {', '.join([f['file'] for f in high_impact])}")
        if avoid:
            insights.append(f"Avoid or rethink approaches for: {', '.join([f['file'] for f in avoid])}")

        # Build learning signal
        signal = {
            "status": "fallback",
            "key_insights": insights,
            "high_impact_files": [f["file"] for f in high_impact],
            "avoid_files": [f["file"] for f in avoid],
            "generation_strategy": {
                "focus_areas": [f["file"] for f in high_impact[:3]],
                "hypothesis_characteristics": [
                    "Target Cohen's d > 0.60 for material impact",
                    "Focus on algorithmic changes rather than parameter tweaks",
                    "Consider multi-metric optimizations"
                ],
                "effect_size_target": 0.60,
                "expected_improvements": [
                    "Increase effect sizes by 20%",
                    "Improve passage rate from {:.1%} to {:.1%}".format(
                        aggregate["overall_passage_rate"],
                        min(aggregate["overall_passage_rate"] * 1.5, 0.30)
                    )
                ]
            },
            "confidence": 0.65
        }

        return json.dumps(signal, indent=2)

    def run_feedback_cycle(self) -> Dict[str, Any]:
        """
        Execute complete feedback cycle:
        1. Collect outcomes from last 24 hours
        2. Analyze patterns
        3. Generate learning signals with Gemini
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
        logger.info(f"Step 2: Generated {len(signals)} pattern signals")

        # Step 3: Generate AI learning signal with Gemini
        learning_signal_json = self.generate_learning_signal(outcomes, signals)
        logger.info(f"Step 3: Generated AI learning signal")

        # Step 4: Save signals
        saved = self.save_learning_signals(signals)
        logger.info(f"Step 4: Saved pattern signals - {saved}")

        # Step 5: Calculate metrics
        metrics = self.calculate_weekly_metrics(days=7)
        logger.info(f"Step 5: Calculated weekly metrics")

        # Step 6: Generate prompt context
        prompt_context = self.generate_gemini_prompt_context(signals)

        summary = {
            "outcomes_collected": len(outcomes),
            "signals_generated": len(signals),
            "ai_learning_signal": json.loads(learning_signal_json) if learning_signal_json else None,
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

