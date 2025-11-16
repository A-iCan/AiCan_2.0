#!/usr/bin/env python3
"""
H0M Revenue Loop - Revenue Validation Framework for H59/H60 Monetization Agents
=================================================================================

Purpose:
--------
Validates that H59 (Product Agent) and H60 (Sales Agent) deliver measurable
revenue impact by connecting agent metrics to actual revenue outcomes.

H0M Framework:
--------------
H (Hypothesis): H59/H60 agents increase revenue by improving quality, speed, and conversion
O (Outcome): Measurable revenue increase, margin compliance, and ROI validation
M (Measurement): Statistical analysis with n ≥ 30, p < 0.05, baseline comparison

Industry Best Practices:
-------------------------
✅ Salesforce Revenue Cloud: Deal tracking, revenue attribution, forecasting accuracy
✅ Stripe Revenue Recognition: MRR, ARR, churn tracking, cohort analysis
✅ HubSpot Revenue Operations: Lead-to-revenue tracking, conversion funnel analysis
✅ Gong Revenue Intelligence: Deal insights, win/loss analysis, revenue forecasting

KIO Framework Integration:
--------------------------
- KEEP (NNP ≥ 0.70): Agents drive measurable revenue increase
- INTEGRATE (0.40-0.69): Agents show promise but need optimization
- OMIT (< 0.40): Agents fail to deliver revenue value

SOP Compliance: v25.1
Anti-Hallucination Protocol: All revenue claims backed by actual transaction data
"""

import json
import logging
import sqlite3
import statistics
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum

# Configure logging
logger = logging.getLogger(__name__)


class RevenueStage(str, Enum):
    """Revenue funnel stages"""
    LEAD = "lead"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"
    CHURNED = "churned"


class AttributionModel(str, Enum):
    """Revenue attribution models"""
    FIRST_TOUCH = "first_touch"  # Credit to first agent interaction
    LAST_TOUCH = "last_touch"  # Credit to last agent interaction before close
    LINEAR = "linear"  # Equal credit to all agent touchpoints
    TIME_DECAY = "time_decay"  # More credit to recent interactions


@dataclass
class RevenueEvent:
    """
    Revenue event tracking for H59/H60 agent interactions

    Tracks actual revenue outcomes from deals influenced by monetization agents.
    """

    # Identifiers
    event_id: str
    deal_id: str
    customer_id: str
    timestamp: str

    # Agent Attribution
    agent_id: str  # H59_PRODUCT or H60_SALES
    agent_interaction_type: str  # "offer_generation", "pricing_proposal", etc.
    correlation_id: Optional[str] = None

    # Revenue Metrics
    deal_value_usd: float  # Total deal value
    gross_margin_pct: float  # Actual margin achieved
    agent_cost_usd: float  # Cost of agent operation

    # Stage and Outcome
    stage: RevenueStage = RevenueStage.PROPOSAL
    is_won: bool = False
    is_attributed: bool = False  # Whether revenue is attributed to agent
    attribution_weight: float = 0.0  # 0.0-1.0 attribution percentage

    # Performance Context (from H59/H60 metrics)
    quality_score: Optional[float] = None  # H59: 1-5 scale
    personalization_score: Optional[float] = None  # H59: 1-5 scale
    generation_time_seconds: Optional[float] = None  # H59: Time to generate
    proposal_acceptance_time_days: Optional[float] = None  # H60: Time to accept

    # Baseline Comparison
    baseline_deal_value_usd: Optional[float] = None
    baseline_margin_pct: Optional[float] = None
    baseline_close_rate: Optional[float] = None

    # Metadata
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def calculate_roi(self) -> float:
        """
        Calculate ROI of agent interaction

        ROI = (Revenue - Cost) / Cost
        """
        if self.agent_cost_usd <= 0:
            return 0.0

        attributed_revenue = self.deal_value_usd * self.attribution_weight if self.is_won else 0.0
        return (attributed_revenue - self.agent_cost_usd) / self.agent_cost_usd

    def calculate_revenue_lift(self) -> Optional[float]:
        """
        Calculate revenue lift compared to baseline

        Returns percentage improvement over baseline, or None if no baseline
        """
        if self.baseline_deal_value_usd is None or self.baseline_deal_value_usd <= 0:
            return None

        if not self.is_won:
            return None

        return ((self.deal_value_usd - self.baseline_deal_value_usd) /
                self.baseline_deal_value_usd) * 100.0

    def validate(self) -> Tuple[bool, List[str]]:
        """Validate revenue event data"""
        errors = []

        if self.deal_value_usd < 0:
            errors.append("Deal value cannot be negative")

        if not (0.0 <= self.gross_margin_pct <= 100.0):
            errors.append(f"Margin {self.gross_margin_pct}% must be 0-100")

        if self.agent_cost_usd < 0:
            errors.append("Agent cost cannot be negative")

        if not (0.0 <= self.attribution_weight <= 1.0):
            errors.append(f"Attribution weight {self.attribution_weight} must be 0-1")

        # H60 margin floor validation
        if self.agent_id == "H60_SALES" and self.is_won:
            MIN_MARGIN_FLOOR = 40.0
            if self.gross_margin_pct < MIN_MARGIN_FLOOR:
                errors.append(f"H60 margin {self.gross_margin_pct}% violates {MIN_MARGIN_FLOOR}% floor")

        return len(errors) == 0, errors


@dataclass
class RevenueAnalysisResult:
    """Statistical analysis of revenue performance"""

    agent_id: str
    analysis_period_days: int
    timestamp: str

    # Sample Statistics
    total_events: int
    won_deals: int
    lost_deals: int
    win_rate: float

    # Revenue Metrics
    total_revenue_usd: float
    attributed_revenue_usd: float
    total_agent_cost_usd: float
    average_deal_value_usd: float

    # Performance Metrics
    average_margin_pct: float
    margin_violations: int  # Deals below 40% margin floor
    average_roi: float

    # Statistical Validation
    baseline_comparison_available: bool
    revenue_lift_pct: Optional[float] = None  # Compared to baseline
    p_value: Optional[float] = None  # Statistical significance
    confidence_interval_95: Optional[Tuple[float, float]] = None

    # KIO Classification
    nnp_score: float = 0.0
    kio_action: str = "OMIT"
    recommendation: str = ""

    def __post_init__(self):
        """Calculate KIO action and recommendation"""
        if self.nnp_score >= 0.70:
            self.kio_action = "KEEP"
            self.recommendation = "Agent drives measurable revenue - deploy to production"
        elif self.nnp_score >= 0.40:
            self.kio_action = "INTEGRATE"
            self.recommendation = "Agent shows promise - optimize and retest"
        else:
            self.kio_action = "OMIT"
            self.recommendation = "Agent fails revenue validation - investigate or deprecate"


class H0MRevenueLoop:
    """
    H0M Revenue Loop - Revenue Validation Framework

    Validates H59/H60 monetization agents against actual revenue outcomes.
    """

    DB_PATH = Path.home() / "AiCan_2.0" / "data" / "revenue_validation.db"
    MIN_SAMPLE_SIZE = 30  # Statistical significance requirement
    SIGNIFICANCE_LEVEL = 0.05  # p < 0.05

    def __init__(self, db_path: Optional[Path] = None):
        """Initialize H0M Revenue Loop"""
        self.db_path = db_path or self.DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_database()
        logger.info(f"H0M Revenue Loop initialized: {self.db_path}")

    def _initialize_database(self):
        """Create revenue validation database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Revenue events table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS revenue_events (
                event_id TEXT PRIMARY KEY,
                deal_id TEXT NOT NULL,
                customer_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                agent_id TEXT NOT NULL,
                agent_interaction_type TEXT NOT NULL,
                correlation_id TEXT,
                deal_value_usd REAL NOT NULL,
                gross_margin_pct REAL NOT NULL,
                agent_cost_usd REAL NOT NULL,
                stage TEXT NOT NULL,
                is_won INTEGER NOT NULL,
                is_attributed INTEGER NOT NULL,
                attribution_weight REAL NOT NULL,
                quality_score REAL,
                personalization_score REAL,
                generation_time_seconds REAL,
                proposal_acceptance_time_days REAL,
                baseline_deal_value_usd REAL,
                baseline_margin_pct REAL,
                baseline_close_rate REAL,
                created_at TEXT NOT NULL
            )
        """)

        # Revenue analysis results table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS revenue_analysis (
                analysis_id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id TEXT NOT NULL,
                analysis_period_days INTEGER NOT NULL,
                timestamp TEXT NOT NULL,
                total_events INTEGER NOT NULL,
                won_deals INTEGER NOT NULL,
                lost_deals INTEGER NOT NULL,
                win_rate REAL NOT NULL,
                total_revenue_usd REAL NOT NULL,
                attributed_revenue_usd REAL NOT NULL,
                total_agent_cost_usd REAL NOT NULL,
                average_deal_value_usd REAL NOT NULL,
                average_margin_pct REAL NOT NULL,
                margin_violations INTEGER NOT NULL,
                average_roi REAL NOT NULL,
                baseline_comparison_available INTEGER NOT NULL,
                revenue_lift_pct REAL,
                p_value REAL,
                nnp_score REAL NOT NULL,
                kio_action TEXT NOT NULL,
                recommendation TEXT NOT NULL
            )
        """)

        # Indexes for performance
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_agent_timestamp ON revenue_events(agent_id, timestamp)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_deal_stage ON revenue_events(deal_id, stage)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_correlation ON revenue_events(correlation_id)")

        conn.commit()
        conn.close()

        logger.info("Revenue validation database schema initialized")

    def log_revenue_event(self, event: RevenueEvent) -> Tuple[bool, str]:
        """
        Log a revenue event

        Args:
            event: RevenueEvent to log

        Returns:
            Tuple of (success, message)
        """
        # Validate event
        valid, errors = event.validate()
        if not valid:
            error_msg = f"Invalid revenue event: {'; '.join(errors)}"
            logger.error(error_msg)
            return False, error_msg

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO revenue_events VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
            """, (
                event.event_id,
                event.deal_id,
                event.customer_id,
                event.timestamp,
                event.agent_id,
                event.agent_interaction_type,
                event.correlation_id,
                event.deal_value_usd,
                event.gross_margin_pct,
                event.agent_cost_usd,
                event.stage.value,
                1 if event.is_won else 0,
                1 if event.is_attributed else 0,
                event.attribution_weight,
                event.quality_score,
                event.personalization_score,
                event.generation_time_seconds,
                event.proposal_acceptance_time_days,
                event.baseline_deal_value_usd,
                event.baseline_margin_pct,
                event.baseline_close_rate,
                event.created_at
            ))

            conn.commit()
            conn.close()

            logger.info(f"Revenue event logged: {event.event_id} - {event.agent_id} - ${event.deal_value_usd:.2f}")
            return True, f"Event logged successfully: {event.event_id}"

        except Exception as e:
            logger.error(f"Failed to log revenue event: {e}")
            return False, f"Database error: {str(e)}"

    def analyze_revenue_performance(
        self,
        agent_id: str,
        days: int = 30,
        attribution_model: AttributionModel = AttributionModel.LAST_TOUCH
    ) -> Optional[RevenueAnalysisResult]:
        """
        Analyze revenue performance for an agent

        Args:
            agent_id: Agent to analyze (H59_PRODUCT or H60_SALES)
            days: Analysis period in days
            attribution_model: Revenue attribution model

        Returns:
            RevenueAnalysisResult or None if insufficient data
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Get events within time window
            cutoff_date = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()

            cursor.execute("""
                SELECT
                    event_id, deal_id, deal_value_usd, gross_margin_pct, agent_cost_usd,
                    is_won, attribution_weight, baseline_deal_value_usd, baseline_margin_pct
                FROM revenue_events
                WHERE agent_id = ? AND timestamp >= ?
                ORDER BY timestamp DESC
            """, (agent_id, cutoff_date))

            events = cursor.fetchall()
            conn.close()

            if len(events) < self.MIN_SAMPLE_SIZE:
                logger.warning(f"Insufficient data for {agent_id}: {len(events)} < {self.MIN_SAMPLE_SIZE}")
                return None

            # Calculate aggregate metrics
            total_events = len(events)
            won_deals = sum(1 for e in events if e[5] == 1)  # is_won
            lost_deals = total_events - won_deals
            win_rate = won_deals / total_events if total_events > 0 else 0.0

            # Revenue metrics
            total_revenue = sum(e[2] for e in events if e[5] == 1)  # deal_value_usd if won
            attributed_revenue = sum(e[2] * e[6] for e in events if e[5] == 1)  # deal_value * attribution_weight
            total_cost = sum(e[4] for e in events)  # agent_cost_usd
            avg_deal_value = total_revenue / won_deals if won_deals > 0 else 0.0

            # Margin analysis
            won_margins = [e[3] for e in events if e[5] == 1]  # gross_margin_pct
            avg_margin = statistics.mean(won_margins) if won_margins else 0.0
            margin_violations = sum(1 for m in won_margins if m < 40.0)  # H60 margin floor

            # ROI calculation
            roi_values = []
            for event in events:
                if event[5] == 1 and event[4] > 0:  # is_won and agent_cost > 0
                    event_revenue = event[2] * event[6]  # deal_value * attribution_weight
                    event_roi = (event_revenue - event[4]) / event[4]
                    roi_values.append(event_roi)
            avg_roi = statistics.mean(roi_values) if roi_values else 0.0

            # Baseline comparison
            baseline_available = any(e[7] is not None for e in events)  # baseline_deal_value_usd
            revenue_lift = None
            p_value = None

            if baseline_available:
                variant_values = [e[2] for e in events if e[5] == 1 and e[7] is not None]
                baseline_values = [e[7] for e in events if e[5] == 1 and e[7] is not None]

                if len(variant_values) >= 30 and len(baseline_values) >= 30:
                    # Calculate revenue lift
                    avg_variant = statistics.mean(variant_values)
                    avg_baseline = statistics.mean(baseline_values)
                    revenue_lift = ((avg_variant - avg_baseline) / avg_baseline) * 100.0

                    # Statistical significance test (paired t-test)
                    from scipy import stats as scipy_stats
                    t_stat, p_value = scipy_stats.ttest_ind(variant_values, baseline_values)

            # Calculate NNP score
            nnp_score = self._calculate_nnp_score(
                win_rate=win_rate,
                avg_margin=avg_margin,
                avg_roi=avg_roi,
                margin_violations=margin_violations,
                total_events=total_events
            )

            # Create analysis result
            result = RevenueAnalysisResult(
                agent_id=agent_id,
                analysis_period_days=days,
                timestamp=datetime.now(timezone.utc).isoformat(),
                total_events=total_events,
                won_deals=won_deals,
                lost_deals=lost_deals,
                win_rate=win_rate,
                total_revenue_usd=total_revenue,
                attributed_revenue_usd=attributed_revenue,
                total_agent_cost_usd=total_cost,
                average_deal_value_usd=avg_deal_value,
                average_margin_pct=avg_margin,
                margin_violations=margin_violations,
                average_roi=avg_roi,
                baseline_comparison_available=baseline_available,
                revenue_lift_pct=revenue_lift,
                p_value=p_value,
                nnp_score=nnp_score
            )

            # Store analysis result
            self._store_analysis_result(result)

            logger.info(f"Revenue analysis complete for {agent_id}: NNP={nnp_score:.3f}, KIO={result.kio_action}")
            return result

        except Exception as e:
            logger.error(f"Revenue analysis failed for {agent_id}: {e}", exc_info=True)
            return None

    def _calculate_nnp_score(
        self,
        win_rate: float,
        avg_margin: float,
        avg_roi: float,
        margin_violations: int,
        total_events: int
    ) -> float:
        """
        Calculate Net New Performance (NNP) score

        Formula:
        - Win rate contribution: 40% (higher is better)
        - Margin performance: 30% (normalized to 0-1, target 42%)
        - ROI performance: 20% (normalized, cap at 300% ROI)
        - Compliance penalty: 10% (margin floor violations)

        Returns:
            NNP score (0.0 - 1.0)
        """
        # Win rate score (0-1)
        win_rate_score = min(1.0, win_rate / 0.30)  # Target: 30% win rate

        # Margin score (0-1, normalized to 42% target)
        margin_score = min(1.0, avg_margin / 42.0) if avg_margin >= 40.0 else 0.0

        # ROI score (0-1, cap at 300% ROI)
        roi_score = min(1.0, max(0.0, avg_roi / 3.0)) if avg_roi > 0 else 0.0

        # Compliance penalty (0-1, penalize margin violations)
        compliance_rate = 1.0 - (margin_violations / total_events) if total_events > 0 else 1.0

        # Weighted average
        nnp = (
            win_rate_score * 0.40 +
            margin_score * 0.30 +
            roi_score * 0.20 +
            compliance_rate * 0.10
        )

        return round(nnp, 4)

    def _store_analysis_result(self, result: RevenueAnalysisResult):
        """Store revenue analysis result in database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO revenue_analysis VALUES (
                    NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
            """, (
                result.agent_id,
                result.analysis_period_days,
                result.timestamp,
                result.total_events,
                result.won_deals,
                result.lost_deals,
                result.win_rate,
                result.total_revenue_usd,
                result.attributed_revenue_usd,
                result.total_agent_cost_usd,
                result.average_deal_value_usd,
                result.average_margin_pct,
                result.margin_violations,
                result.average_roi,
                1 if result.baseline_comparison_available else 0,
                result.revenue_lift_pct,
                result.p_value,
                result.nnp_score,
                result.kio_action,
                result.recommendation
            ))

            conn.commit()
            conn.close()

        except Exception as e:
            logger.error(f"Failed to store analysis result: {e}")

    def get_revenue_summary(self, agent_id: str, days: int = 30) -> Dict[str, Any]:
        """
        Get revenue summary for an agent

        Returns simplified summary for dashboard/reporting
        """
        analysis = self.analyze_revenue_performance(agent_id, days)

        if analysis is None:
            return {
                "status": "insufficient_data",
                "agent_id": agent_id,
                "message": f"Need at least {self.MIN_SAMPLE_SIZE} revenue events for analysis"
            }

        return {
            "status": "success",
            "agent_id": agent_id,
            "period_days": days,
            "summary": {
                "total_revenue_usd": round(analysis.total_revenue_usd, 2),
                "attributed_revenue_usd": round(analysis.attributed_revenue_usd, 2),
                "average_deal_value_usd": round(analysis.average_deal_value_usd, 2),
                "win_rate": round(analysis.win_rate * 100, 1),
                "average_margin_pct": round(analysis.average_margin_pct, 1),
                "average_roi": round(analysis.average_roi * 100, 1),
                "margin_violations": analysis.margin_violations,
            },
            "performance": {
                "nnp_score": analysis.nnp_score,
                "kio_action": analysis.kio_action,
                "recommendation": analysis.recommendation,
                "revenue_lift_pct": round(analysis.revenue_lift_pct, 1) if analysis.revenue_lift_pct else None,
                "statistical_significance": analysis.p_value < 0.05 if analysis.p_value else None,
            },
            "sample_size": {
                "total_events": analysis.total_events,
                "won_deals": analysis.won_deals,
                "lost_deals": analysis.lost_deals,
            }
        }


# CLI execution for testing
if __name__ == "__main__":
    import sys

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    print("🔬 H0M Revenue Loop - Revenue Validation Framework")
    print("=" * 80)

    # Initialize H0M Revenue Loop
    revenue_loop = H0MRevenueLoop()

    print("\n✅ H0M Revenue Loop initialized")
    print(f"   Database: {revenue_loop.db_path}")
    print(f"   Min sample size: {revenue_loop.MIN_SAMPLE_SIZE}")
    print(f"   Significance level: {revenue_loop.SIGNIFICANCE_LEVEL}")

    print("\n" + "=" * 80)
    print("Ready for revenue validation testing.")
    print("Use revenue_loop.log_revenue_event() to add revenue events.")
    print("Use revenue_loop.analyze_revenue_performance() to run analysis.")
