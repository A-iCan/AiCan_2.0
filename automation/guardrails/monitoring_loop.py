#!/usr/bin/env python3
"""
Real-Time Monitoring Loop: Continuous Regression Detection

Runs continuously during gameplay, checks every new monitoring metric,
and triggers automatic rollback if regression detected.

Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1
Purpose: Zero-regression guarantee through real-time monitoring
"""

import logging
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional

# Import regression detection system
from automation.guardrails.regression_detector import RegressionDetector

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[MonitoringLoop] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MonitoringLoop:
    """
    Real-time monitoring loop that:
    1. Watches monitoring database for new metrics
    2. Calculates win rate, FP rate, trends
    3. Triggers regression detector
    4. Executes auto-rollback if regression detected
    """

    # Thresholds (match Phase1a requirements)
    WIN_RATE_FLOOR = 0.40  # 40% minimum
    FP_RATE_CEILING = 0.15  # 15% maximum
    BASELINE_WIN_RATE = 0.45  # 45% baseline

    def __init__(
        self,
        monitoring_db: str = "automation/deployment/phase1a_state.db",
        guardrails_db: str = "automation/guardrails/regression_alerts.db",
        decision_db: str = "automation/decision/decision_log.db"
    ):
        self.monitoring_db = Path(monitoring_db)
        self.guardrails_db = Path(guardrails_db)
        self.decision_db = Path(decision_db)

        # Initialize regression detector
        self.detector = RegressionDetector(
            guardrails_db=str(guardrails_db),
            metrics_db=str(monitoring_db),
            decision_db=str(decision_db)
        )

        self._last_check_id = 0  # Track last processed metric
        logger.info("Monitoring loop initialized")

    def check_latest_metrics(self) -> Dict[str, Any]:
        """
        Check latest monitoring metrics and analyze for regression.

        Returns:
            Analysis result with win_rate, fp_rate, regression_detected
        """
        try:
            with sqlite3.connect(self.monitoring_db) as conn:
                # Get latest metric that we haven't processed yet
                cursor = conn.execute("""
                    SELECT id, hands_played, wins, losses, pushes, win_rate, fp_rate, effect_size, p_value
                    FROM monitoring_metrics
                    WHERE id > ?
                    ORDER BY id DESC
                    LIMIT 1
                """, (self._last_check_id,))

                row = cursor.fetchone()

                if not row:
                    # No new metrics
                    return {
                        "new_data": False,
                        "regression_detected": False,
                    }

                # Parse metric
                metric_id, hands_played, wins, losses, pushes, win_rate, fp_rate, effect_size, p_value = row
                self._last_check_id = metric_id

                logger.info(f"Checking metric #{metric_id}: hands={hands_played}, win_rate={win_rate:.2%}, fp_rate={fp_rate:.2%}")

                # Analyze for regression
                regression_detected = False
                trigger_reason = None

                # Gate 1: Win rate floor
                if win_rate < self.WIN_RATE_FLOOR:
                    regression_detected = True
                    trigger_reason = f"WIN_RATE_BELOW_FLOOR: {win_rate:.2%} < {self.WIN_RATE_FLOOR:.2%}"
                    logger.error(f"🚨 {trigger_reason}")

                # Gate 2: FP rate ceiling
                if fp_rate > self.FP_RATE_CEILING:
                    regression_detected = True
                    trigger_reason = f"FP_RATE_ABOVE_CEILING: {fp_rate:.2%} > {self.FP_RATE_CEILING:.2%}"
                    logger.error(f"🚨 {trigger_reason}")

                # Gate 3: Win rate trend (optional - check if dropping rapidly)
                if win_rate < self.BASELINE_WIN_RATE - 0.10:  # 10% drop from baseline
                    logger.warning(f"⚠️  WIN_RATE_DROP: {win_rate:.2%} is {self.BASELINE_WIN_RATE - win_rate:.2%} below baseline")

                result = {
                    "new_data": True,
                    "metric_id": metric_id,
                    "hands_played": hands_played,
                    "win_rate": win_rate,
                    "fp_rate": fp_rate,
                    "effect_size": effect_size,
                    "p_value": p_value,
                    "regression_detected": regression_detected,
                    "trigger_reason": trigger_reason,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }

                # Execute rollback if regression detected
                if regression_detected:
                    logger.error(f"🔴 REGRESSION DETECTED - TRIGGERING ROLLBACK")
                    self._execute_rollback(trigger_reason)

                return result

        except Exception as e:
            logger.error(f"Failed to check metrics: {e}")
            return {
                "new_data": False,
                "regression_detected": False,
                "error": str(e)
            }

    def _execute_rollback(self, trigger_reason: str):
        """
        Execute automatic rollback when regression detected.

        Args:
            trigger_reason: Why rollback was triggered
        """
        logger.error(f"🔴 EXECUTING AUTO-ROLLBACK: {trigger_reason}")

        try:
            # Use regression detector to execute rollback
            rollback_result = self.detector.execute_rollback(
                count=5,  # Rollback last 5 hypotheses
                trigger_reason=trigger_reason
            )

            if rollback_result:
                logger.error(f"✅ ROLLBACK COMPLETE: {rollback_result['successful_count']}/{rollback_result['hypotheses_count']} successful")
                logger.error(f"   Session ID: {rollback_result['session_id']}")
            else:
                logger.error(f"❌ ROLLBACK FAILED - Manual intervention required")

        except Exception as e:
            logger.error(f"❌ ROLLBACK EXECUTION ERROR: {e}")

    def run_continuous_monitoring(self, check_interval: int = 5):
        """
        Run continuous monitoring loop (for long-running processes).

        Args:
            check_interval: Seconds between checks (default 5)
        """
        logger.info(f"Starting continuous monitoring (check every {check_interval}s)")

        try:
            while True:
                result = self.check_latest_metrics()

                if result["new_data"]:
                    if result["regression_detected"]:
                        logger.error(f"🚨 REGRESSION: {result['trigger_reason']}")
                        # Rollback already executed in check_latest_metrics
                    else:
                        logger.info(f"✅ Metrics OK: win_rate={result['win_rate']:.2%}, fp_rate={result['fp_rate']:.2%}")

                time.sleep(check_interval)

        except KeyboardInterrupt:
            logger.info("Monitoring loop stopped by user")

    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get current monitoring status and latest metrics."""
        try:
            with sqlite3.connect(self.monitoring_db) as conn:
                # Get latest metric
                cursor = conn.execute("""
                    SELECT hands_played, wins, losses, win_rate, fp_rate, regression_detected, timestamp
                    FROM monitoring_metrics
                    ORDER BY id DESC
                    LIMIT 1
                """)
                latest = cursor.fetchone()

                # Get total regression count
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM monitoring_metrics WHERE regression_detected = 1
                """)
                regression_count = cursor.fetchone()[0]

                # Get total metrics count
                cursor = conn.execute("SELECT COUNT(*) FROM monitoring_metrics")
                total_metrics = cursor.fetchone()[0]

            return {
                "monitoring_active": True,
                "last_check_id": self._last_check_id,
                "total_metrics": total_metrics,
                "regression_count": regression_count,
                "latest_metric": {
                    "hands_played": latest[0] if latest else 0,
                    "wins": latest[1] if latest else 0,
                    "losses": latest[2] if latest else 0,
                    "win_rate": latest[3] if latest else 0.0,
                    "fp_rate": latest[4] if latest else 0.0,
                    "regression_detected": latest[5] if latest else False,
                    "timestamp": latest[6] if latest else None,
                } if latest else None,
            }

        except Exception as e:
            logger.error(f"Failed to get monitoring status: {e}")
            return {"monitoring_active": False, "error": str(e)}


def main():
    """Example usage and testing."""
    print("=" * 70)
    print("REAL-TIME MONITORING LOOP - EXAMPLE")
    print("=" * 70)

    loop = MonitoringLoop()

    print("\n1. Checking latest metrics...")
    result = loop.check_latest_metrics()
    print(f"   New data: {result['new_data']}")
    if result["new_data"]:
        print(f"   Win rate: {result['win_rate']:.2%}")
        print(f"   FP rate: {result['fp_rate']:.2%}")
        print(f"   Regression: {result['regression_detected']}")

    print("\n2. Getting monitoring status...")
    status = loop.get_monitoring_status()
    print(f"   Active: {status['monitoring_active']}")
    print(f"   Total metrics: {status['total_metrics']}")
    print(f"   Regressions: {status['regression_count']}")

    print("\n3. Starting continuous monitoring (Ctrl+C to stop)...")
    print("   (Checking every 5 seconds)")
    loop.run_continuous_monitoring(check_interval=5)


if __name__ == "__main__":
    main()
