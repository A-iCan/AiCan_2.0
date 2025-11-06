#!/usr/bin/env python3
"""
Integration Script: Connect Statistical Gate Output to Monitoring Dashboard

This script demonstrates the complete pipeline:
1. Run hypothesis validation (hypothesis_generator + statistical_gate)
2. Record results to monitoring system
3. Check for alerts
4. Generate daily reports

Workflow:
  hypothesis_generator.py
    ↓ (generates hypotheses)
  statistical_gate.py
    ↓ (validates each hypothesis)
  monitoring_integration.py
    ↓ (records results, checks alerts)
  dashboard_server.py
    ↓ (visualizes metrics in web interface)

SOP v24.1 Compliance:
- Event-driven (triggered on validation completion)
- Full audit trail (all metrics recorded)
- Real-time alerting (anomalies detected immediately)
"""

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add parent directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from hypothesis_metrics_monitor import (
    HypothesisMetricsMonitor,
    HypothesisRecord,
)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[MonitoringIntegration] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ValidationPipeline:
    """End-to-end hypothesis validation and monitoring pipeline."""

    def __init__(self, metrics_db: str = "automation/monitoring/hypothesis_metrics.db"):
        self.monitor = HypothesisMetricsMonitor(metrics_db=metrics_db)
        self.validation_count = 0
        self.alert_history = []

    def process_validation_result(
        self,
        hypothesis_id: str,
        file: str,
        generator: str,
        gate1_passed: bool,
        gate2_passed: bool,
        p_value: float,
        effect_size: float,
        sample_size_baseline: int,
        sample_size_experiment: int,
        test_type: str,
        timestamp: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process a single hypothesis validation result.

        Args:
            hypothesis_id: Unique hypothesis identifier
            file: Target file for improvement
            generator: "gemini" or "fallback"
            gate1_passed: Statistical significance (p < 0.01)
            gate2_passed: Material improvement (effect > +0.50)
            p_value: P-value from statistical test
            effect_size: Cohen's d effect size
            sample_size_baseline: Number of baseline samples
            sample_size_experiment: Number of experiment samples
            test_type: "welch_ttest" or "mann_whitney_u"
            timestamp: Optional timestamp (defaults to now)

        Returns:
            Processing result with metrics snapshot and alerts
        """
        if timestamp is None:
            timestamp = datetime.now(timezone.utc).isoformat()

        # Create and record hypothesis result
        record = HypothesisRecord(
            hypothesis_id=hypothesis_id,
            timestamp=timestamp,
            file=file,
            generator=generator,
            gate1_passed=gate1_passed,
            gate2_passed=gate2_passed,
            p_value=p_value,
            effect_size=effect_size,
            sample_size_baseline=sample_size_baseline,
            sample_size_experiment=sample_size_experiment,
            test_type=test_type
        )

        # Record to metrics system
        success = self.monitor.record_hypothesis_validation(record)
        self.validation_count += 1

        # Log result
        gate_status = "✅ PASS" if gate2_passed else "❌ FAIL"
        logger.info(
            f"Recorded hypothesis {self.validation_count}: {hypothesis_id} "
            f"[{generator}] {gate_status} - "
            f"p={p_value:.6f}, effect={effect_size:.4f}"
        )

        # Get current metrics for alert checking
        metrics = self.monitor.get_current_metrics()

        # Build result dictionary
        result = {
            "success": success,
            "hypothesis_id": hypothesis_id,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "validation_count": self.validation_count,
            "current_metrics": {
                "total": metrics.total_hypotheses,
                "passed": metrics.passed_both_gates,
                "passage_rate": metrics.passage_rate,
                "false_positive_rate": metrics.false_positive_rate,
                "status": metrics.alert_status,
            },
            "alerts": metrics.alert_reasons if metrics.alert_reasons else []
        }

        # Store alert history
        if metrics.alert_reasons:
            self.alert_history.append({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "alerts": metrics.alert_reasons,
                "status": metrics.alert_status
            })

        return result

    def process_batch(
        self,
        results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Process a batch of hypothesis validation results.

        Args:
            results: List of validation results

        Returns:
            Batch processing summary
        """
        batch_size = len(results)
        successes = 0
        failures = 0

        for result in results:
            processing_result = self.process_validation_result(**result)
            if processing_result["success"]:
                successes += 1
            else:
                failures += 1

        # Get final metrics
        metrics = self.monitor.get_current_metrics()

        summary = {
            "batch_size": batch_size,
            "successes": successes,
            "failures": failures,
            "total_validated": self.validation_count,
            "current_metrics": {
                "total": metrics.total_hypotheses,
                "passed": metrics.passed_both_gates,
                "passage_rate": metrics.passage_rate,
                "false_positive_rate": metrics.false_positive_rate,
                "gemini_count": metrics.gemini_count,
                "fallback_count": metrics.fallback_count,
                "status": metrics.alert_status,
            },
            "alerts": metrics.alert_reasons if metrics.alert_reasons else [],
            "recommendations": self.monitor._generate_recommendations(metrics),
        }

        logger.info(f"Batch processed: {successes}/{batch_size} successful")
        return summary

    def get_daily_report(self) -> Dict[str, Any]:
        """Get comprehensive daily report."""
        return self.monitor.generate_daily_report()

    def get_status(self) -> Dict[str, Any]:
        """Get current pipeline status."""
        metrics = self.monitor.get_current_metrics()
        return {
            "status": "operational",
            "validation_count": self.validation_count,
            "alert_count": len(self.alert_history),
            "current_metrics": metrics.to_dict(),
            "recent_alerts": self.alert_history[-5:] if self.alert_history else []
        }


def create_example_batch() -> List[Dict[str, Any]]:
    """Create example validation results for testing."""
    from datetime import datetime, timezone, timedelta

    now = datetime.now(timezone.utc)

    return [
        # Successful hypotheses (both gates passed)
        {
            "hypothesis_id": "hypothesis-20251105-001",
            "file": "aican/agents/base.py",
            "generator": "gemini",
            "gate1_passed": True,
            "gate2_passed": True,
            "p_value": 0.00001,
            "effect_size": 0.85,
            "sample_size_baseline": 100,
            "sample_size_experiment": 100,
            "test_type": "welch_ttest",
            "timestamp": (now - timedelta(minutes=15)).isoformat()
        },
        {
            "hypothesis_id": "hypothesis-20251105-002",
            "file": "aican/services/quota_manager.py",
            "generator": "gemini",
            "gate1_passed": True,
            "gate2_passed": True,
            "p_value": 0.0005,
            "effect_size": 0.72,
            "sample_size_baseline": 80,
            "sample_size_experiment": 80,
            "test_type": "mann_whitney_u",
            "timestamp": (now - timedelta(minutes=10)).isoformat()
        },
        # False positive (Gate 1 only)
        {
            "hypothesis_id": "hypothesis-20251105-003",
            "file": "automation/scientific_method/statistical_gate.py",
            "generator": "gemini",
            "gate1_passed": True,
            "gate2_passed": False,
            "p_value": 0.002,
            "effect_size": 0.35,
            "sample_size_baseline": 100,
            "sample_size_experiment": 100,
            "test_type": "welch_ttest",
            "timestamp": (now - timedelta(minutes=5)).isoformat()
        },
        # Failed hypothesis (neither gate)
        {
            "hypothesis_id": "hypothesis-20251105-004",
            "file": "aican/agents/hypothesis_generator.py",
            "generator": "fallback",
            "gate1_passed": False,
            "gate2_passed": False,
            "p_value": 0.15,
            "effect_size": 0.22,
            "sample_size_baseline": 50,
            "sample_size_experiment": 50,
            "test_type": "welch_ttest",
            "timestamp": now.isoformat()
        },
    ]


def main():
    """Example usage of ValidationPipeline."""
    print("=" * 70)
    print("HYPOTHESIS VALIDATION MONITORING PIPELINE - EXAMPLE")
    print("=" * 70)

    # Initialize pipeline
    pipeline = ValidationPipeline()

    # Process example batch
    print("\n📊 Processing example validation results...")
    example_batch = create_example_batch()

    batch_result = pipeline.process_batch(example_batch)

    print("\n✅ Batch Processing Summary:")
    print(json.dumps(batch_result, indent=2))

    # Get daily report
    print("\n📋 Daily Report:")
    report = pipeline.get_daily_report()
    print(json.dumps(report, indent=2))

    # Get pipeline status
    print("\n🔍 Pipeline Status:")
    status = pipeline.get_status()
    print(json.dumps(status, indent=2))

    print("\n" + "=" * 70)
    print("Integration test complete! Metrics stored in:")
    print("  automation/monitoring/hypothesis_metrics.db")
    print("\nStart dashboard with:")
    print("  python3 automation/monitoring/dashboard_server.py")
    print("=" * 70)


if __name__ == "__main__":
    main()
