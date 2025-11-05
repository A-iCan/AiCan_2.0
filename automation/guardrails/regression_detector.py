#!/usr/bin/env python3
"""
Zero-Regression Guardrails: Automated Rollback System
Monitors hypothesis deployment for regressions and triggers automatic rollback.

Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1
"""

import json
import logging
import sqlite3
import threading
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Import real rollback mechanism
try:
    from automation.guardrails.hypothesis_rollback import HypothesisRollback
    ROLLBACK_AVAILABLE = True
except ImportError:
    ROLLBACK_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("HypothesisRollback not available - rollback will be disabled")

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[RegressionDetector] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class RegressionAlert:
    """Alert triggered by regression detection."""
    alert_id: str
    alert_type: str  # "FPR_WARNING", "FPR_CRITICAL", "PASSAGE_RATE", "EFFECT_DRIFT"
    severity: str  # "WARNING", "CRITICAL"
    metric_name: str
    metric_value: float
    threshold: float
    message: str
    action_taken: str  # "NONE", "ENHANCED_MONITORING", "ROLLBACK"
    timestamp: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class RegressionDetector:
    """
    Three-Level Regression Detection System

    Level 1: False Positive Rate (FPR) Monitoring
    - Threshold: > 10% warning, > 15% critical → ROLLBACK

    Level 2: Passage Rate Monitoring
    - Expected: 5-50% (tuned during staging)
    - Alert if outside range

    Level 3: Effect Size Drift Detection
    - Monitor average Cohen's d
    - Alert if drifts > 20% from baseline
    """

    # FPR thresholds
    FPR_WARNING_THRESHOLD = 0.10  # 10%
    FPR_CRITICAL_THRESHOLD = 0.15  # 15%

    # Passage rate expected range
    PASSAGE_RATE_MIN = 0.05  # 5%
    PASSAGE_RATE_MAX = 0.50  # 50%

    # Effect size drift tolerance
    EFFECT_SIZE_DRIFT_TOLERANCE = 0.20  # 20%

    def __init__(
        self,
        guardrails_db: str = "automation/guardrails/regression_alerts.db",
        metrics_db: str = "automation/monitoring/hypothesis_metrics.db",
        decision_db: str = "automation/decision/decision_log.db"
    ):
        self.guardrails_db = Path(guardrails_db)
        self.guardrails_db.parent.mkdir(parents=True, exist_ok=True)
        self.metrics_db = Path(metrics_db)
        self.decision_db = Path(decision_db)

        self._lock = threading.Lock()
        self._init_database()
        self._baseline_effect_size: Optional[float] = None

        # Initialize real rollback mechanism if available
        self._rollback = None
        if ROLLBACK_AVAILABLE:
            self._rollback = HypothesisRollback(
                decision_db=str(self.decision_db),
                rollback_db=str(self.guardrails_db.parent / "rollback_history.db")
            )

    def _init_database(self):
        """Initialize SQLite database for regression alerts."""
        try:
            with sqlite3.connect(self.guardrails_db) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS alerts (
                        alert_id TEXT PRIMARY KEY,
                        alert_type TEXT NOT NULL,
                        severity TEXT NOT NULL,
                        metric_name TEXT NOT NULL,
                        metric_value REAL NOT NULL,
                        threshold REAL NOT NULL,
                        message TEXT NOT NULL,
                        action_taken TEXT NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_severity ON alerts(severity)
                """)
                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_type ON alerts(alert_type)
                """)
                conn.commit()
                logger.info(f"Regression alert database initialized: {self.guardrails_db}")
        except Exception as e:
            logger.error(f"Failed to initialize guardrails database: {e}")

    def calculate_false_positive_rate(self, hours: int = 24) -> Tuple[float, int]:
        """
        Calculate false positive rate in last N hours.

        False positive = Hypothesis passed both gates but actual performance degraded

        Returns:
            Tuple of (fpr, total_hypotheses_evaluated)
        """
        try:
            with sqlite3.connect(self.metrics_db) as conn:
                cursor = conn.execute("""
                    SELECT
                        COUNT(*) as total,
                        SUM(CASE WHEN gate1_passed AND gate2_passed THEN 1 ELSE 0 END) as passed_gates,
                        SUM(CASE WHEN gate1_passed AND gate2_passed AND actual_effect < 0.30 THEN 1 ELSE 0 END) as false_positives
                    FROM hypothesis_records
                    WHERE created_at >= datetime('now', '-' || ? || ' hours')
                """, (hours,))

                row = cursor.fetchone()
                if row and row[0] > 0:
                    total = row[0]
                    passed_gates = row[1] or 0
                    false_positives = row[2] or 0

                    if passed_gates > 0:
                        fpr = false_positives / passed_gates
                    else:
                        fpr = 0.0

                    logger.info(
                        f"FPR calculation: {false_positives}/{passed_gates} false positives "
                        f"({fpr:.1%})"
                    )
                    return fpr, total
                else:
                    return 0.0, 0

        except Exception as e:
            logger.error(f"Failed to calculate FPR: {e}")
            return 0.0, 0

    def calculate_passage_rate(self, hours: int = 24) -> Tuple[float, int]:
        """
        Calculate passage rate (% passing both gates) in last N hours.

        Returns:
            Tuple of (passage_rate, total_hypotheses_evaluated)
        """
        try:
            with sqlite3.connect(self.metrics_db) as conn:
                cursor = conn.execute("""
                    SELECT
                        COUNT(*) as total,
                        SUM(CASE WHEN gate1_passed AND gate2_passed THEN 1 ELSE 0 END) as passed
                    FROM hypothesis_records
                    WHERE created_at >= datetime('now', '-' || ? || ' hours')
                """, (hours,))

                row = cursor.fetchone()
                if row and row[0] > 0:
                    total = row[0]
                    passed = row[1] or 0
                    passage_rate = passed / total

                    logger.info(f"Passage rate: {passed}/{total} ({passage_rate:.1%})")
                    return passage_rate, total
                else:
                    return 0.0, 0

        except Exception as e:
            logger.error(f"Failed to calculate passage rate: {e}")
            return 0.0, 0

    def calculate_avg_effect_size(self, hours: int = 24) -> Tuple[float, int]:
        """
        Calculate average effect size (Cohen's d) in last N hours.

        Returns:
            Tuple of (avg_effect_size, count)
        """
        try:
            with sqlite3.connect(self.metrics_db) as conn:
                cursor = conn.execute("""
                    SELECT
                        AVG(ABS(effect_size)) as avg_effect,
                        COUNT(*) as count
                    FROM hypothesis_records
                    WHERE created_at >= datetime('now', '-' || ? || ' hours')
                    AND gate1_passed AND gate2_passed
                """, (hours,))

                row = cursor.fetchone()
                if row and row[0] is not None:
                    avg_effect = row[0]
                    count = row[1]
                    logger.info(f"Average effect size: {avg_effect:.3f} (n={count})")
                    return avg_effect, count
                else:
                    return 0.0, 0

        except Exception as e:
            logger.error(f"Failed to calculate average effect size: {e}")
            return 0.0, 0

    def set_baseline_effect_size(self, effect_size: float):
        """Set baseline effect size for drift detection."""
        self._baseline_effect_size = effect_size
        logger.info(f"Baseline effect size set: {effect_size:.3f}")

    def check_regressions(self) -> Tuple[bool, List[RegressionAlert]]:
        """
        Check all three regression detection levels.

        Returns:
            Tuple of (safe_to_deploy, list_of_alerts)
        """
        alerts: List[RegressionAlert] = []
        safe_to_deploy = True

        logger.info("Starting regression detection cycle...")

        # LEVEL 1: FPR MONITORING
        # =======================
        fpr, fpr_count = self.calculate_false_positive_rate(24)

        if fpr > self.FPR_CRITICAL_THRESHOLD:
            alerts.append(RegressionAlert(
                alert_id=f"fpr-critical-{datetime.now(timezone.utc).isoformat()}",
                alert_type="FPR_CRITICAL",
                severity="CRITICAL",
                metric_name="false_positive_rate",
                metric_value=fpr,
                threshold=self.FPR_CRITICAL_THRESHOLD,
                message=f"FPR {fpr:.1%} exceeds critical threshold {self.FPR_CRITICAL_THRESHOLD:.1%}",
                action_taken="ROLLBACK",
                timestamp=datetime.now(timezone.utc).isoformat()
            ))
            safe_to_deploy = False
            logger.error(f"🔴 CRITICAL: FPR {fpr:.1%} > {self.FPR_CRITICAL_THRESHOLD:.1%} → ROLLBACK TRIGGERED")

            # Execute real rollback
            rollback_result = self.execute_rollback(count=5, trigger_reason="FPR_CRITICAL")
            if rollback_result:
                logger.error(f"🔴 ROLLBACK EXECUTED: {rollback_result['successful_count']}/{rollback_result['hypotheses_count']} successful")
            else:
                logger.error("🔴 ROLLBACK FAILED - Manual intervention required")

        elif fpr > self.FPR_WARNING_THRESHOLD:
            alerts.append(RegressionAlert(
                alert_id=f"fpr-warning-{datetime.now(timezone.utc).isoformat()}",
                alert_type="FPR_WARNING",
                severity="WARNING",
                metric_name="false_positive_rate",
                metric_value=fpr,
                threshold=self.FPR_WARNING_THRESHOLD,
                message=f"FPR {fpr:.1%} exceeds warning threshold {self.FPR_WARNING_THRESHOLD:.1%}",
                action_taken="ENHANCED_MONITORING",
                timestamp=datetime.now(timezone.utc).isoformat()
            ))
            logger.warning(f"🟡 WARNING: FPR {fpr:.1%} > {self.FPR_WARNING_THRESHOLD:.1%} → Enhanced monitoring enabled")

        else:
            logger.info(f"✅ FPR {fpr:.1%} within acceptable range")

        # LEVEL 2: PASSAGE RATE MONITORING
        # ================================
        pr, pr_count = self.calculate_passage_rate(24)

        if pr < self.PASSAGE_RATE_MIN or pr > self.PASSAGE_RATE_MAX:
            alerts.append(RegressionAlert(
                alert_id=f"pr-alert-{datetime.now(timezone.utc).isoformat()}",
                alert_type="PASSAGE_RATE",
                severity="WARNING",
                metric_name="passage_rate",
                metric_value=pr,
                threshold=self.PASSAGE_RATE_MIN if pr < self.PASSAGE_RATE_MIN else self.PASSAGE_RATE_MAX,
                message=f"Passage rate {pr:.1%} outside expected range [{self.PASSAGE_RATE_MIN:.1%}, {self.PASSAGE_RATE_MAX:.1%}]",
                action_taken="NONE",
                timestamp=datetime.now(timezone.utc).isoformat()
            ))
            logger.warning(f"🟡 WARNING: Passage rate {pr:.1%} outside range → Investigation recommended")

        else:
            logger.info(f"✅ Passage rate {pr:.1%} within acceptable range")

        # LEVEL 3: EFFECT SIZE DRIFT DETECTION
        # ====================================
        if self._baseline_effect_size is not None:
            avg_effect, effect_count = self.calculate_avg_effect_size(24)

            if effect_count > 0:
                drift = abs(avg_effect - self._baseline_effect_size) / self._baseline_effect_size

                if drift > self.EFFECT_SIZE_DRIFT_TOLERANCE:
                    alerts.append(RegressionAlert(
                        alert_id=f"effect-drift-{datetime.now(timezone.utc).isoformat()}",
                        alert_type="EFFECT_DRIFT",
                        severity="WARNING",
                        metric_name="effect_size_drift",
                        metric_value=drift,
                        threshold=self.EFFECT_SIZE_DRIFT_TOLERANCE,
                        message=f"Effect size drifting {drift:.1%} from baseline {self._baseline_effect_size:.3f}",
                        action_taken="NONE",
                        timestamp=datetime.now(timezone.utc).isoformat()
                    ))
                    logger.warning(
                        f"🟡 WARNING: Effect size drift {drift:.1%} > {self.EFFECT_SIZE_DRIFT_TOLERANCE:.1%}"
                    )

                else:
                    logger.info(f"✅ Effect size drift {drift:.1%} within acceptable range")

        # Log all alerts
        for alert in alerts:
            self._log_alert(alert)

        status = "✅ SAFE" if safe_to_deploy else "🔴 UNSAFE (ROLLBACK)"
        logger.info(f"Regression detection complete: {status}")
        logger.info(f"Alerts generated: {len(alerts)}")

        return safe_to_deploy, alerts

    def _log_alert(self, alert: RegressionAlert) -> bool:
        """Log alert to database."""
        try:
            with sqlite3.connect(self.guardrails_db) as conn:
                conn.execute("""
                    INSERT INTO alerts (
                        alert_id, alert_type, severity, metric_name, metric_value,
                        threshold, message, action_taken
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    alert.alert_id,
                    alert.alert_type,
                    alert.severity,
                    alert.metric_name,
                    alert.metric_value,
                    alert.threshold,
                    alert.message,
                    alert.action_taken
                ))
                conn.commit()
                logger.debug(f"Alert logged: {alert.alert_id}")
                return True

        except Exception as e:
            logger.error(f"Failed to log alert: {e}")
            return False

    def get_alerts(self, alert_type: Optional[str] = None, hours: int = 24) -> List[Dict[str, Any]]:
        """Retrieve alerts from last N hours."""
        try:
            with sqlite3.connect(self.guardrails_db) as conn:
                if alert_type:
                    cursor = conn.execute("""
                        SELECT * FROM alerts
                        WHERE alert_type = ? AND created_at >= datetime('now', '-' || ? || ' hours')
                        ORDER BY created_at DESC
                    """, (alert_type, hours))
                else:
                    cursor = conn.execute("""
                        SELECT * FROM alerts
                        WHERE created_at >= datetime('now', '-' || ? || ' hours')
                        ORDER BY created_at DESC
                    """, (hours,))

                columns = [description[0] for description in cursor.description]
                results = [dict(zip(columns, row)) for row in cursor.fetchall()]
                return results

        except Exception as e:
            logger.error(f"Failed to retrieve alerts: {e}")
            return []

    def execute_rollback(
        self,
        count: int = 5,
        trigger_reason: str = "FPR_CRITICAL"
    ) -> Optional[Dict[str, Any]]:
        """
        Execute real rollback of last N hypotheses when FPR exceeds critical threshold.

        This is called automatically when FPR > 15%.

        Args:
            count: Number of hypotheses to rollback (default 5)
            trigger_reason: Why rollback was triggered (FPR_CRITICAL, PASSAGE_RATE_ANOMALY, etc)

        Returns:
            Rollback session details if successful, None if rollback not available
        """
        if not self._rollback:
            logger.error("🔴 ROLLBACK NOT AVAILABLE - HypothesisRollback module not imported")
            return None

        logger.error("🔴 CRITICAL ROLLBACK TRIGGERED")
        logger.error(f"Reason: {trigger_reason}")
        logger.error(f"Action: Reverting last {count} hypotheses")

        try:
            # Execute real rollback
            session = self._rollback.rollback_last_n_hypotheses(
                count=count,
                trigger_reason=trigger_reason
            )

            # Log rollback completion
            alert = RegressionAlert(
                alert_id=f"rollback-executed-{datetime.now(timezone.utc).isoformat()}",
                alert_type="ROLLBACK_EXECUTED",
                severity="CRITICAL",
                metric_name="rollback",
                metric_value=float(session.successful_actions) / session.total_actions if session.total_actions > 0 else 0,
                threshold=1.0,  # Expect 100% success
                message=f"Executed rollback of {session.total_actions} hypotheses: {session.successful_actions} successful, {session.failed_actions} failed",
                action_taken="ROLLBACK",
                timestamp=datetime.now(timezone.utc).isoformat()
            )

            self._log_alert(alert)

            logger.error(f"🔴 ROLLBACK COMPLETE: {session.successful_actions}/{session.total_actions} successful")

            return {
                "session_id": session.session_id,
                "hypotheses_count": session.total_actions,
                "successful_count": session.successful_actions,
                "failed_count": session.failed_actions,
                "overall_success": session.overall_success,
                "timestamp": session.timestamp_completed
            }

        except Exception as e:
            logger.error(f"❌ ROLLBACK EXECUTION FAILED: {e}")
            return None

    def simulate_rollback(self, hypothesis_id: str) -> bool:
        """
        Test rollback mechanism (dry-run).

        This is used during testing to verify rollback works without data loss.

        Args:
            hypothesis_id: ID of hypothesis to test rollback

        Returns:
            True if rollback mechanism is working
        """
        if not self._rollback:
            logger.warning("HypothesisRollback not available - cannot test rollback")
            return False

        logger.info(f"[DRY-RUN] Testing rollback mechanism for {hypothesis_id}...")

        try:
            # Test that rollback can identify files to revert
            files = self._rollback.get_hypothesis_files(hypothesis_id)

            if not files:
                logger.warning(f"[DRY-RUN] No files found for hypothesis {hypothesis_id}")
                return False

            # Test backup mechanism
            for file_path in files:
                backup_ok, backup_loc = self._rollback.create_backup(Path(file_path))
                if not backup_ok:
                    logger.error(f"[DRY-RUN] Backup test failed for {file_path}")
                    return False

            logger.info(f"[DRY-RUN] ✅ Rollback mechanism test successful for {hypothesis_id}")
            return True

        except Exception as e:
            logger.error(f"[DRY-RUN] Rollback mechanism test failed: {e}")
            return False


def main():
    """Example usage and testing."""
    print("=" * 70)
    print("REGRESSION DETECTOR - EXAMPLE")
    print("=" * 70)

    detector = RegressionDetector()

    # Set baseline effect size
    detector.set_baseline_effect_size(0.68)

    # Check for regressions
    print("\nChecking for regressions (Level 1-3)...")
    safe_to_deploy, alerts = detector.check_regressions()

    print(f"\nSafe to deploy: {safe_to_deploy}")
    print(f"Alerts generated: {len(alerts)}")

    for alert in alerts:
        print(f"\n  Alert: {alert.alert_type}")
        print(f"  Severity: {alert.severity}")
        print(f"  Message: {alert.message}")
        print(f"  Action: {alert.action_taken}")

    # Test dry-run rollback
    print("\n" + "=" * 70)
    print("Testing Rollback Mechanism (Dry-Run)")
    print("=" * 70)
    rollback_ok = detector.simulate_rollback("hyp-test-001")
    print(f"Rollback simulation: {'✅ PASSED' if rollback_ok else '❌ FAILED'}")


if __name__ == "__main__":
    main()
