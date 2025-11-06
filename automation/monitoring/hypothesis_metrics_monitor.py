#!/usr/bin/env python3
"""
Hypothesis Metrics Monitoring Dashboard
Real-time tracking of hypothesis generation, passage rates, and false positive detection.

Metrics Tracked:
- Hypotheses generated per day (target: 50 → 150 → 300)
- Passage rate (hypotheses passing both gates)
- False positive rate (statistical significance without practical effect)
- Gate 1 breakdown (statistical significance p < 0.01)
- Gate 2 breakdown (material improvement effect > +0.50)
- Gemini vs Fallback hypothesis comparison
- Average effect size and confidence intervals

SOP v24.1 Compliance:
- Event-driven monitoring (not continuous polling)
- Real-time alerting on anomalies
- Comprehensive audit trail
- No data loss or silent failures
"""

import json
import logging
import sqlite3
import threading
from dataclasses import dataclass, asdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from collections import defaultdict

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[HypothesisMonitor] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class MetricsSnapshot:
    """Point-in-time snapshot of hypothesis metrics."""

    timestamp: str
    total_hypotheses: int
    passed_both_gates: int
    passed_gate1_only: int
    passed_gate2_only: int
    failed_both_gates: int
    passage_rate: float
    false_positive_rate: float
    gemini_count: int
    fallback_count: int
    average_effect_size: float
    p_value_median: float
    alert_status: str  # "NOMINAL", "WARNING", "CRITICAL"
    alert_reasons: List[str]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


@dataclass
class HypothesisRecord:
    """Individual hypothesis validation record."""

    hypothesis_id: str
    timestamp: str
    file: str
    generator: str  # "gemini" or "fallback"
    gate1_passed: bool  # p < 0.01
    gate2_passed: bool  # effect > +0.50
    p_value: float
    effect_size: float
    sample_size_baseline: int
    sample_size_experiment: int
    test_type: str  # "welch_ttest" or "mann_whitney_u"


class HypothesisMetricsMonitor:
    """
    Real-time monitoring of hypothesis generation and validation.

    Design:
    - Event-driven: Records added only when hypotheses are validated
    - Atomic updates: Uses SQLite for data integrity
    - Alerting: Detects anomalies (passage rate too high/low, false positives)
    - Portability: Works with any hypothesis validation system
    """

    def __init__(
        self,
        metrics_db: str = "automation/monitoring/hypothesis_metrics.db",
        alert_thresholds: Optional[Dict[str, float]] = None
    ):
        """
        Initialize hypothesis metrics monitor.

        Args:
            metrics_db: Path to SQLite database for storing metrics
            alert_thresholds: Optional dictionary to override default alert thresholds
                Supported keys:
                - passage_rate_min: Minimum acceptable passage rate (default: 0.05)
                - passage_rate_max: Maximum acceptable passage rate (default: 0.50)
                - false_positive_rate_max: Maximum acceptable false positive rate (default: 0.10)
                - gemini_fallback_ratio_min: Minimum Gemini ratio (default: 0.7)
                - daily_hypothesis_target: Minimum daily hypotheses (default: 50)

        Example:
            # Use custom alert thresholds
            monitor = HypothesisMetricsMonitor(
                alert_thresholds={
                    "passage_rate_min": 0.10,
                    "passage_rate_max": 0.60,
                    "false_positive_rate_max": 0.05,  # More strict
                }
            )
        """
        self.metrics_db = Path(metrics_db)
        self.metrics_db.parent.mkdir(parents=True, exist_ok=True)

        # Alert thresholds (BUG_004 FIX: Now fully configurable with validation)
        self._default_thresholds = {
            "passage_rate_min": 0.05,  # Below 5% is concerning
            "passage_rate_max": 0.50,  # Above 50% is suspicious
            "false_positive_rate_max": 0.10,  # Above 10% is warning
            "gemini_fallback_ratio_min": 0.7,  # < 70% Gemini is warning
            "daily_hypothesis_target": 50,  # Minimum daily hypotheses
        }

        # Validate and apply custom thresholds
        if alert_thresholds:
            self._validate_thresholds(alert_thresholds)
            self.alert_thresholds = {**self._default_thresholds, **alert_thresholds}
        else:
            self.alert_thresholds = self._default_thresholds.copy()

        self._lock = threading.Lock()
        self._init_database()

    def _validate_thresholds(self, thresholds: Dict[str, float]) -> None:
        """
        Validate alert threshold values.

        BUG_004 FIX: Added validation to prevent invalid threshold configurations.

        Args:
            thresholds: Dictionary of threshold values to validate

        Raises:
            ValueError: If any threshold is invalid
        """
        for key, value in thresholds.items():
            # Validate key is recognized
            if key not in self._default_thresholds:
                raise ValueError(f"Unknown threshold key: {key}")

            # Validate numeric type
            if not isinstance(value, (int, float)):
                raise ValueError(f"Threshold {key} must be numeric, got {type(value)}")

            # Validate reasonable ranges
            if key == "passage_rate_min" and not (0 <= value < 0.5):
                raise ValueError(f"passage_rate_min must be in [0, 0.5), got {value}")

            if key == "passage_rate_max" and not (0.5 < value <= 1.0):
                raise ValueError(f"passage_rate_max must be in (0.5, 1.0], got {value}")

            if key == "false_positive_rate_max" and not (0 < value <= 1.0):
                raise ValueError(f"false_positive_rate_max must be in (0, 1.0], got {value}")

            if key == "gemini_fallback_ratio_min" and not (0 <= value <= 1.0):
                raise ValueError(f"gemini_fallback_ratio_min must be in [0, 1.0], got {value}")

            if key == "daily_hypothesis_target" and not (value > 0):
                raise ValueError(f"daily_hypothesis_target must be positive, got {value}")

        logger.info(f"Alert thresholds validated: {len(thresholds)} overrides applied")

    def _init_database(self):
        """Initialize SQLite database for metrics storage."""
        try:
            with sqlite3.connect(self.metrics_db) as conn:
                # Hypothesis records table
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS hypothesis_records (
                        hypothesis_id TEXT PRIMARY KEY,
                        timestamp TEXT NOT NULL,
                        file TEXT NOT NULL,
                        generator TEXT NOT NULL,
                        gate1_passed INTEGER NOT NULL,
                        gate2_passed INTEGER NOT NULL,
                        p_value REAL NOT NULL,
                        effect_size REAL NOT NULL,
                        sample_size_baseline INTEGER NOT NULL,
                        sample_size_experiment INTEGER NOT NULL,
                        test_type TEXT NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Metrics snapshots table (for historical analysis)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS metrics_snapshots (
                        snapshot_id TEXT PRIMARY KEY,
                        timestamp TEXT NOT NULL,
                        total_hypotheses INTEGER NOT NULL,
                        passed_both_gates INTEGER NOT NULL,
                        passage_rate REAL NOT NULL,
                        false_positive_rate REAL NOT NULL,
                        gemini_count INTEGER NOT NULL,
                        fallback_count INTEGER NOT NULL,
                        alert_status TEXT NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Alert events table
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS alert_events (
                        alert_id TEXT PRIMARY KEY,
                        timestamp TEXT NOT NULL,
                        alert_level TEXT NOT NULL,
                        alert_reason TEXT NOT NULL,
                        context TEXT NOT NULL,
                        acknowledged INTEGER DEFAULT 0,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Indexes for performance
                conn.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON hypothesis_records(timestamp)")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_generator ON hypothesis_records(generator)")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_gates ON hypothesis_records(gate1_passed, gate2_passed)")
                conn.commit()

                logger.info(f"Metrics database initialized: {self.metrics_db}")

        except Exception as e:
            logger.error(f"Failed to initialize metrics database: {e}")

    def record_hypothesis_validation(self, record: HypothesisRecord) -> bool:
        """
        Record a validated hypothesis result.

        Args:
            record: HypothesisRecord with validation results

        Returns:
            True if successful, False otherwise
        """
        with self._lock:
            try:
                with sqlite3.connect(self.metrics_db) as conn:
                    conn.execute("""
                        INSERT INTO hypothesis_records
                        (hypothesis_id, timestamp, file, generator, gate1_passed, gate2_passed,
                         p_value, effect_size, sample_size_baseline, sample_size_experiment, test_type)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        record.hypothesis_id,
                        record.timestamp,
                        record.file,
                        record.generator,
                        1 if record.gate1_passed else 0,
                        1 if record.gate2_passed else 0,
                        record.p_value,
                        record.effect_size,
                        record.sample_size_baseline,
                        record.sample_size_experiment,
                        record.test_type
                    ))
                    conn.commit()

                logger.debug(f"Recorded hypothesis: {record.hypothesis_id}")
                return True

            except Exception as e:
                logger.error(f"Failed to record hypothesis: {e}")
                return False

    def get_current_metrics(
        self,
        hours: int = 24,
        date_str: Optional[str] = None
    ) -> MetricsSnapshot:
        """
        Calculate current metrics for specified period.

        Args:
            hours: Hours of history to include (default: 24 hours)
            date_str: Specific date to analyze (YYYY-MM-DD format), overrides hours

        Returns:
            MetricsSnapshot with current metrics and alert status
        """
        with self._lock:
            try:
                with sqlite3.connect(self.metrics_db) as conn:
                    # Build query based on time filter
                    if date_str:
                        # Specific date
                        start_time = f"{date_str}T00:00:00"
                        end_time = f"{date_str}T23:59:59"
                        where_clause = """
                            WHERE timestamp >= ? AND timestamp <= ?
                        """
                        params = (start_time, end_time)
                    else:
                        # Last N hours
                        cutoff_time = (
                            datetime.now(timezone.utc) - timedelta(hours=hours)
                        ).isoformat()
                        where_clause = "WHERE timestamp >= ?"
                        params = (cutoff_time,)

                    # Count hypotheses by gate outcome
                    query = f"""
                        SELECT
                            COUNT(*) as total,
                            SUM(gate1_passed AND gate2_passed) as both_gates,
                            SUM(gate1_passed AND NOT gate2_passed) as gate1_only,
                            SUM(NOT gate1_passed AND gate2_passed) as gate2_only,
                            SUM(NOT gate1_passed AND NOT gate2_passed) as neither,
                            SUM(CASE WHEN generator = 'gemini' THEN 1 ELSE 0 END) as gemini_count,
                            SUM(CASE WHEN generator = 'fallback' THEN 1 ELSE 0 END) as fallback_count,
                            AVG(effect_size) as avg_effect
                        FROM hypothesis_records
                        {where_clause}
                    """
                    cursor = conn.execute(query, params)
                    row = cursor.fetchone()

                    if row is None:
                        # No data yet
                        return MetricsSnapshot(
                            timestamp=datetime.now(timezone.utc).isoformat(),
                            total_hypotheses=0,
                            passed_both_gates=0,
                            passed_gate1_only=0,
                            passed_gate2_only=0,
                            failed_both_gates=0,
                            passage_rate=0.0,
                            false_positive_rate=0.0,
                            gemini_count=0,
                            fallback_count=0,
                            average_effect_size=0.0,
                            p_value_median=1.0,
                            alert_status="NOMINAL",
                            alert_reasons=[]
                        )

                    (total, both_gates, gate1_only, gate2_only, neither,
                     gemini_count, fallback_count, avg_effect) = row

                    # Calculate median p-value manually from data
                    median_p_query = "SELECT p_value FROM hypothesis_records " + where_clause + " ORDER BY p_value"
                    p_values = [r[0] for r in conn.execute(median_p_query, params).fetchall()]
                    median_p = p_values[len(p_values)//2] if p_values else 1.0

                    # Handle None values from aggregates
                    total = total or 0
                    both_gates = int(both_gates or 0)
                    gate1_only = int(gate1_only or 0)
                    gate2_only = int(gate2_only or 0)
                    neither = int(neither or 0)
                    gemini_count = int(gemini_count or 0)
                    fallback_count = int(fallback_count or 0)
                    avg_effect = float(avg_effect or 0.0)
                    median_p = float(median_p or 1.0)

                    # Calculate rates
                    passage_rate = both_gates / total if total > 0 else 0.0
                    false_positive_rate = gate1_only / total if total > 0 else 0.0
                    gemini_ratio = gemini_count / (gemini_count + fallback_count) if (gemini_count + fallback_count) > 0 else 0.0

                    # Check for alerts
                    alert_status, alert_reasons = self._check_alerts(
                        total=total,
                        passage_rate=passage_rate,
                        false_positive_rate=false_positive_rate,
                        gemini_ratio=gemini_ratio
                    )

                    snapshot = MetricsSnapshot(
                        timestamp=datetime.now(timezone.utc).isoformat(),
                        total_hypotheses=total,
                        passed_both_gates=both_gates,
                        passed_gate1_only=gate1_only,
                        passed_gate2_only=gate2_only,
                        failed_both_gates=neither,
                        passage_rate=passage_rate,
                        false_positive_rate=false_positive_rate,
                        gemini_count=gemini_count,
                        fallback_count=fallback_count,
                        average_effect_size=avg_effect,
                        p_value_median=median_p,
                        alert_status=alert_status,
                        alert_reasons=alert_reasons
                    )

                    # Log snapshot
                    logger.info(
                        f"Metrics snapshot: {total} hypotheses, "
                        f"{passage_rate:.1%} passage rate, "
                        f"{false_positive_rate:.1%} false positive rate, "
                        f"Status: {alert_status}"
                    )

                    return snapshot

            except Exception as e:
                logger.error(f"Failed to calculate metrics: {e}")
                return MetricsSnapshot(
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    total_hypotheses=0,
                    passed_both_gates=0,
                    passed_gate1_only=0,
                    passed_gate2_only=0,
                    failed_both_gates=0,
                    passage_rate=0.0,
                    false_positive_rate=0.0,
                    gemini_count=0,
                    fallback_count=0,
                    average_effect_size=0.0,
                    p_value_median=1.0,
                    alert_status="ERROR",
                    alert_reasons=[f"Metrics calculation failed: {e}"]
                )

    def _check_alerts(
        self,
        total: int,
        passage_rate: float,
        false_positive_rate: float,
        gemini_ratio: float
    ) -> Tuple[str, List[str]]:
        """Check for alert conditions and return status + reasons."""
        alert_reasons = []

        # Check passage rate (too low indicates system malfunction)
        if total >= 10 and passage_rate < self.alert_thresholds["passage_rate_min"]:
            alert_reasons.append(
                f"Passage rate {passage_rate:.1%} below minimum {self.alert_thresholds['passage_rate_min']:.1%}"
            )

        # Check passage rate (too high indicates gate misconfiguration)
        if total >= 10 and passage_rate > self.alert_thresholds["passage_rate_max"]:
            alert_reasons.append(
                f"Passage rate {passage_rate:.1%} above maximum {self.alert_thresholds['passage_rate_max']:.1%}"
            )

        # Check false positive rate (Gate 1 without Gate 2)
        if total >= 10 and false_positive_rate > self.alert_thresholds["false_positive_rate_max"]:
            alert_reasons.append(
                f"False positive rate {false_positive_rate:.1%} above maximum {self.alert_thresholds['false_positive_rate_max']:.1%}"
            )

        # Check Gemini vs Fallback ratio
        if total >= 10 and gemini_ratio < self.alert_thresholds["gemini_fallback_ratio_min"]:
            alert_reasons.append(
                f"Gemini ratio {gemini_ratio:.1%} below minimum {self.alert_thresholds['gemini_fallback_ratio_min']:.1%} "
                f"(too many fallbacks)"
            )

        # Check daily hypothesis count
        if total < self.alert_thresholds["daily_hypothesis_target"]:
            alert_reasons.append(
                f"Daily hypotheses {total} below target {int(self.alert_thresholds['daily_hypothesis_target'])}"
            )

        # Determine alert status
        if not alert_reasons:
            alert_status = "NOMINAL"
        elif len(alert_reasons) == 1:
            alert_status = "WARNING"
        else:
            alert_status = "CRITICAL"

        return alert_status, alert_reasons

    def get_historical_metrics(self, days: int = 30) -> List[Dict[str, Any]]:
        """Get historical metrics snapshots."""
        with self._lock:
            try:
                with sqlite3.connect(self.metrics_db) as conn:
                    cursor = conn.execute("""
                        SELECT snapshot_id, timestamp, total_hypotheses, passed_both_gates,
                               passage_rate, false_positive_rate, gemini_count, fallback_count,
                               alert_status
                        FROM metrics_snapshots
                        WHERE created_at >= datetime('now', '-{} days')
                        ORDER BY timestamp DESC
                    """.format(days))

                    return [
                        {
                            "snapshot_id": row[0],
                            "timestamp": row[1],
                            "total_hypotheses": row[2],
                            "passed_both_gates": row[3],
                            "passage_rate": row[4],
                            "false_positive_rate": row[5],
                            "gemini_count": row[6],
                            "fallback_count": row[7],
                            "alert_status": row[8],
                        }
                        for row in cursor.fetchall()
                    ]

            except Exception as e:
                logger.error(f"Failed to retrieve historical metrics: {e}")
                return []

    def generate_daily_report(self, date_str: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate comprehensive daily report.

        Args:
            date_str: Date to report (YYYY-MM-DD), defaults to today

        Returns:
            Dictionary with daily metrics, alerts, and recommendations
        """
        if date_str is None:
            date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        metrics = self.get_current_metrics(date_str=date_str)

        report = {
            "date": date_str,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "summary": {
                "total_hypotheses": metrics.total_hypotheses,
                "passed_both_gates": metrics.passed_both_gates,
                "passage_rate_percent": metrics.passage_rate * 100,
                "false_positive_rate_percent": metrics.false_positive_rate * 100,
                "status": metrics.alert_status,
            },
            "breakdown": {
                "gate1_and_gate2": metrics.passed_both_gates,
                "gate1_only": metrics.passed_gate1_only,
                "gate2_only": metrics.passed_gate2_only,
                "neither_gate": metrics.failed_both_gates,
            },
            "generator_split": {
                "gemini": metrics.gemini_count,
                "fallback": metrics.fallback_count,
            },
            "statistics": {
                "average_effect_size": metrics.average_effect_size,
                "median_p_value": metrics.p_value_median,
            },
            "alerts": metrics.alert_reasons,
            "recommendations": self._generate_recommendations(metrics),
        }

        logger.info(f"Daily report generated for {date_str}: {report['summary']}")
        return report

    def _generate_recommendations(self, metrics: MetricsSnapshot) -> List[str]:
        """Generate actionable recommendations based on metrics."""
        recommendations = []

        if metrics.passage_rate < 0.05:
            recommendations.append(
                "Passage rate critically low. Check: (1) Statistical gate thresholds, "
                "(2) Hypothesis quality, (3) Gemini API reliability"
            )

        if metrics.passage_rate > 0.30:
            recommendations.append(
                "Passage rate unusually high. Verify: (1) Gate 2 effect size threshold "
                "(currently >+0.50), (2) Data quality, (3) Statistical test assumptions"
            )

        if metrics.false_positive_rate > 0.10:
            recommendations.append(
                "High false positive rate (p<0.01 but effect<+0.50). Consider: "
                "(1) Raising effect size threshold, (2) Checking sample size adequacy, "
                "(3) Multiple comparisons correction"
            )

        if metrics.gemini_count == 0 and metrics.fallback_count > 0:
            recommendations.append(
                "All hypotheses from fallback generator. Investigate Gemini API issues: "
                "rate limits, authentication, service availability"
            )

        if metrics.total_hypotheses < 40:
            recommendations.append(
                "Below daily hypothesis target (50/day). Ensure hypothesis generation is running: "
                "check cron jobs, API quotas, and scheduler status"
            )

        if not recommendations:
            recommendations.append("System operating normally. Continue monitoring.")

        return recommendations


def main():
    """Example usage of HypothesisMetricsMonitor."""
    monitor = HypothesisMetricsMonitor()

    # Record example hypothesis validations
    print("Recording example hypothesis validations...")

    # Example: Successful hypothesis (both gates passed)
    record1 = HypothesisRecord(
        hypothesis_id="hypothesis-20251105-001",
        timestamp=datetime.now(timezone.utc).isoformat(),
        file="aican/agents/base.py",
        generator="gemini",
        gate1_passed=True,
        gate2_passed=True,
        p_value=0.0001,
        effect_size=0.85,
        sample_size_baseline=100,
        sample_size_experiment=100,
        test_type="welch_ttest"
    )
    monitor.record_hypothesis_validation(record1)

    # Example: False positive (Gate 1 only)
    record2 = HypothesisRecord(
        hypothesis_id="hypothesis-20251105-002",
        timestamp=datetime.now(timezone.utc).isoformat(),
        file="aican/services/quota_manager.py",
        generator="gemini",
        gate1_passed=True,
        gate2_passed=False,
        p_value=0.001,
        effect_size=0.30,
        sample_size_baseline=100,
        sample_size_experiment=100,
        test_type="mann_whitney_u"
    )
    monitor.record_hypothesis_validation(record2)

    # Get current metrics
    print("\nCurrent metrics:")
    metrics = monitor.get_current_metrics()
    print(json.dumps(metrics.to_dict(), indent=2))

    # Generate daily report
    print("\nDaily report:")
    report = monitor.generate_daily_report()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
