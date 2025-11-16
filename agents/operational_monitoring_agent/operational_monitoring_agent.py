"""
OperationalMonitoringAgent (H67): P5 Production Health Guardrail.

This agent provides comprehensive operational monitoring for the AiCan 2.0
autonomous system, monitoring all H59-H66 guardrails using SLI/SLO framework.

Implements production-grade monitoring following industry best practices:
- Google SRE: SLI/SLO framework, multi-burn-rate alerting, Four Golden Signals
- OpenTelemetry: Standardized metrics collection and export
- AWS CloudWatch: Operational dashboards and AI-powered insights
- Salesforce: Domain-specific KPIs and multi-channel alerting
- PagerDuty: Severity-based alert routing and escalation

Architecture Pattern: Observability as Code (o11y)
Reference:
- Google SRE Book: https://sre.google/workbook/monitoring/
- OpenTelemetry Python: https://opentelemetry.io/docs/languages/python/
- AWS Observability Best Practices: https://aws.amazon.com/cloudwatch/

Key Design Decisions (KIO Analysis):
- KEEP: SLI/SLO framework, multi-burn-rate alerts, Four Golden Signals
- INTEGRATE: Existing monitoring metrics from H59-H66 agents
- OMIT: ML-based predictions (v1), complex network graphs, multi-region configs

Experiment ID: H67-OPERATIONAL-MONITORING
Hypothesis: Comprehensive SLI/SLO monitoring reduces MTTR by ≥50%
Target Impact: <2 min detection time, <15 min MTTR for P0 incidents
"""

import json
import os
import time
from dataclasses import asdict
from datetime import datetime
from typing import Dict, Any, List, Optional

try:
    from .tools.sli_collector import SLICollector, ServiceLevelIndicator
    from .tools.slo_evaluator import SLOEvaluator, SLOEvaluation, ErrorBudgetStatus, SLOStatus
    from .tools.alert_manager import AlertManager, Alert, AlertSeverity
except ImportError:
    # Allow direct execution
    import sys
    sys.path.insert(0, '/home/user/AiCan_2.0')
    from agents.operational_monitoring_agent.tools.sli_collector import SLICollector, ServiceLevelIndicator
    from agents.operational_monitoring_agent.tools.slo_evaluator import SLOEvaluator, SLOEvaluation, ErrorBudgetStatus, SLOStatus
    from agents.operational_monitoring_agent.tools.alert_manager import AlertManager, Alert, AlertSeverity


class OperationalMonitoringAgent:
    """
    H67 Operational Monitoring Agent - P5 Production Health Guardrail.

    Production Features (Industry Best Practices):
    ✅ SLI/SLO Framework (Google SRE pattern)
    ✅ Multi-burn-rate Alerting (Google SRE pattern)
    ✅ Four Golden Signals (Latency, Traffic, Errors, Saturation)
    ✅ OpenTelemetry Standards (Industry standard)
    ✅ Error Budget Tracking (Google SRE pattern)
    ✅ Multi-channel Alerting (PagerDuty/Slack/Email)
    ✅ Prometheus Export Format (CNCF standard)

    Guardrails Monitored (H59-H66):
    - H59: Product Agent Performance (offer generation metrics)
    - H60: Sales Agent Performance (conversion metrics)
    - H62: Pruning Efficiency (cost savings per run)
    - H63: Cost Compliance (budget utilization)
    - H64: Data Quality (GIGO prevention)
    - H65: MLOps Persistence (scheduler reliability)
    - H66: Deployment Health (rollout success rate)
    """

    # Production SLOs (Google SRE 99.9% standard for non-critical services)
    PRODUCTION_SLOS = {
        "availability": 0.999,  # 99.9% (3 nines)
        "latency_p95_ms": 5000,  # 5 seconds
        "error_rate": 0.02,  # 2% max
        "cost_compliance": 0.40,  # 40% of budget
    }

    def __init__(
        self,
        service_name: str = "aican_autonomous_system",
        lookback_minutes: int = 60,
        enable_prometheus_export: bool = True,
    ):
        """
        Initialize H67 Operational Monitoring Agent.

        Args:
            service_name: Name of service being monitored
            lookback_minutes: Time window for SLI calculation (default: 1 hour)
            enable_prometheus_export: Enable Prometheus/OpenTelemetry export
        """
        self.service_name = service_name
        self.lookback_minutes = lookback_minutes
        self.enable_prometheus_export = enable_prometheus_export

        print(f"[H67 Monitoring Agent] Initializing...")
        print(f"  Service: {service_name}")
        print(f"  SLI Lookback: {lookback_minutes} minutes")
        print(f"  Prometheus Export: {'Enabled' if enable_prometheus_export else 'Disabled'}")

        # Initialize monitoring tools
        self.sli_collector = SLICollector(lookback_minutes=lookback_minutes)
        self.slo_evaluator = SLOEvaluator()
        self.alert_manager = AlertManager(service_name=service_name)

        # Monitoring state
        self.last_check_time: Optional[datetime] = None
        self.check_count = 0

        print(f"[H67 Monitoring Agent] ✅ Initialized successfully")

    def run_health_check(self) -> Dict[str, Any]:
        """
        Execute comprehensive operational health check.

        This is the main entry point that orchestrates:
        1. SLI Collection (metrics gathering)
        2. SLO Evaluation (compliance checking)
        3. Error Budget Calculation (burn rate analysis)
        4. Alert Generation (multi-severity alerting)
        5. Dashboard Export (Prometheus format)

        Returns:
            Dict with comprehensive health status and metrics
        """
        start_time = time.time()
        self.check_count += 1

        print("\n" + "=" * 70)
        print(f"[H67 Health Check #{self.check_count}] Starting Operational Assessment")
        print(f"[H67 Health Check] Timestamp: {datetime.utcnow().isoformat()}Z")
        print("=" * 70)

        try:
            # Step 1: Collect SLIs
            print("\n[Step 1/5] Collecting Service Level Indicators...")
            slis = self.sli_collector.collect_all_slis()
            print(f"  ✅ Collected {len(slis)} SLIs")

            # Step 2: Evaluate SLOs
            print("\n[Step 2/5] Evaluating Service Level Objectives...")
            evaluations = self.slo_evaluator.evaluate_all_slos(slis)
            print(f"  ✅ Evaluated {len(evaluations)} SLOs")

            # Step 3: Calculate Error Budgets
            print("\n[Step 3/5] Calculating Error Budgets...")
            error_budgets = self.slo_evaluator.calculate_error_budgets(evaluations)
            print(f"  ✅ Calculated {len(error_budgets)} error budgets")

            # Step 4: Generate Alerts
            print("\n[Step 4/5] Generating Alerts...")
            alerts = self.alert_manager.generate_alerts(evaluations, error_budgets)
            print(f"  ✅ Generated {len(alerts)} alerts")

            # Step 5: Export Metrics
            print("\n[Step 5/5] Exporting Metrics...")
            prometheus_metrics = None
            if self.enable_prometheus_export:
                prometheus_metrics = self.sli_collector.export_prometheus_format(slis)
                print(f"  ✅ Exported Prometheus metrics")

            # Calculate overall health
            overall_health = self._calculate_overall_health(evaluations, alerts)

            # Measure execution time
            execution_time_ms = (time.time() - start_time) * 1000

            # Update state
            self.last_check_time = datetime.utcnow()

            # Build comprehensive result
            result = {
                "status": "SUCCESS",
                "overall_health": overall_health,
                "timestamp": self.last_check_time.isoformat(),
                "execution_time_ms": execution_time_ms,
                "sli_count": len(slis),
                "slo_evaluations": {
                    name: asdict(eval) for name, eval in evaluations.items()
                },
                "error_budgets": {
                    name: asdict(budget) for name, budget in error_budgets.items()
                },
                "alerts": {
                    "total": len(alerts),
                    "active": len(self.alert_manager.active_alerts),
                    "by_severity": {
                        "P0_critical": len([a for a in alerts if a.severity == AlertSeverity.P0_CRITICAL]),
                        "P1_high": len([a for a in alerts if a.severity == AlertSeverity.P1_HIGH]),
                        "P2_medium": len([a for a in alerts if a.severity == AlertSeverity.P2_MEDIUM]),
                        "P3_low": len([a for a in alerts if a.severity == AlertSeverity.P3_LOW]),
                    },
                },
                "prometheus_metrics": prometheus_metrics,
                "metadata": {
                    "service": self.service_name,
                    "experiment_id": "H67-OPERATIONAL-MONITORING",
                    "check_number": self.check_count,
                    "lookback_minutes": self.lookback_minutes,
                },
            }

            # Print summary
            self._print_health_summary(overall_health, evaluations, alerts, execution_time_ms)

            print("\n" + "=" * 70)
            print(f"[H67 Health Check] ✅ Completed in {execution_time_ms:.2f}ms")
            print("=" * 70)

            return result

        except Exception as e:
            error_time_ms = (time.time() - start_time) * 1000
            print(f"\n[H67 Health Check] ❌ FAILED after {error_time_ms:.2f}ms: {str(e)}")
            return {
                "status": "FAILED",
                "error": str(e),
                "execution_time_ms": error_time_ms,
                "timestamp": datetime.utcnow().isoformat(),
            }

    def _calculate_overall_health(
        self,
        evaluations: Dict[str, SLOEvaluation],
        alerts: List[Alert]
    ) -> str:
        """
        Calculate overall system health based on SLO evaluations and alerts.

        Health Levels:
        - HEALTHY: All SLOs compliant, no P0/P1 alerts
        - DEGRADED: Some warnings or P2 alerts
        - CRITICAL: SLO breaches or P0/P1 alerts
        """
        # Count critical alerts
        critical_alerts = [
            a for a in alerts
            if a.severity in [AlertSeverity.P0_CRITICAL, AlertSeverity.P1_HIGH]
        ]

        # Count SLO breaches (SLOStatus imported at module level)
        breached_slos = [
            e for e in evaluations.values()
            if e.status == SLOStatus.BREACHED
        ]

        # Determine health
        if breached_slos or critical_alerts:
            return "CRITICAL"
        elif any(e.status == SLOStatus.WARNING for e in evaluations.values()):
            return "DEGRADED"
        else:
            return "HEALTHY"

    def _print_health_summary(
        self,
        overall_health: str,
        evaluations: Dict[str, SLOEvaluation],
        alerts: List[Alert],
        execution_time_ms: float
    ):
        """Print human-readable health summary."""
        print("\n" + "╔" + "═" * 68 + "╗")
        print("║" + " " * 20 + "HEALTH CHECK SUMMARY" + " " * 28 + "║")
        print("╚" + "═" * 68 + "╝")

        # Overall health
        health_icon = {
            "HEALTHY": "🟢",
            "DEGRADED": "🟡",
            "CRITICAL": "🔴",
        }.get(overall_health, "⚪")

        print(f"\n{health_icon} Overall Health: {overall_health}")

        # SLO compliance (SLOStatus imported at module level)
        compliant = len([e for e in evaluations.values() if e.status == SLOStatus.COMPLIANT])
        total = len(evaluations)
        print(f"📊 SLO Compliance: {compliant}/{total} ({(compliant/total)*100:.1f}%)")

        # Critical alerts
        critical_count = len([
            a for a in alerts
            if a.severity in [AlertSeverity.P0_CRITICAL, AlertSeverity.P1_HIGH]
        ])
        if critical_count > 0:
            print(f"🚨 Critical Alerts: {critical_count}")

        # Performance
        print(f"⚡ Execution Time: {execution_time_ms:.2f}ms")

    def get_dashboard_data(self) -> Dict[str, Any]:
        """
        Generate dashboard-friendly data export.

        Format compatible with Grafana, CloudWatch, DataDog, etc.
        """
        if not self.last_check_time:
            return {"error": "No health check run yet"}

        # Run fresh health check
        result = self.run_health_check()

        # Format for dashboard
        return {
            "timestamp": result["timestamp"],
            "service": self.service_name,
            "overall_health": result["overall_health"],
            "slo_summary": {
                "total_slos": result["sli_count"],
                "compliant_slos": len([
                    e for e in result["slo_evaluations"].values()
                    if e["status"] == "compliant"
                ]),
            },
            "alert_summary": result["alerts"],
            "performance": {
                "execution_time_ms": result["execution_time_ms"],
                "last_check": result["timestamp"],
            },
            "experiment_metadata": result["metadata"],
        }

    def export_metrics_file(self, output_path: str = "/tmp/h67_metrics.json"):
        """
        Export comprehensive metrics to file.

        Args:
            output_path: Path to write metrics JSON
        """
        result = self.run_health_check()

        with open(output_path, "w") as f:
            json.dump(result, f, indent=2, default=str)

        print(f"\n[H67 Export] ✅ Metrics exported to {output_path}")
        return output_path


if __name__ == "__main__":
    """Self-test: Verify H67 agent can execute full health check."""
    print("\n" + "=" * 70)
    print("H67 Operational Monitoring Agent - Self-Test")
    print("=" * 70)

    # Initialize agent
    agent = OperationalMonitoringAgent(
        service_name="aican_autonomous_system_test",
        lookback_minutes=60,
        enable_prometheus_export=True,
    )

    # Run health check
    result = agent.run_health_check()

    # Validate result structure
    print("\n[Self-Test] Validating result structure...")
    assert result["status"] == "SUCCESS", "Health check should succeed"
    assert "overall_health" in result, "Should include overall health"
    assert "slo_evaluations" in result, "Should include SLO evaluations"
    assert "error_budgets" in result, "Should include error budgets"
    assert "alerts" in result, "Should include alerts"
    assert "prometheus_metrics" in result, "Should include Prometheus metrics"

    print(f"  ✅ Status: {result['status']}")
    print(f"  ✅ Overall Health: {result['overall_health']}")
    print(f"  ✅ SLOs Evaluated: {result['sli_count']}")
    print(f"  ✅ Alerts Generated: {result['alerts']['total']}")
    print(f"  ✅ Execution Time: {result['execution_time_ms']:.2f}ms")

    # Export metrics
    print("\n[Self-Test] Exporting metrics to file...")
    output_file = agent.export_metrics_file("/tmp/h67_test_metrics.json")
    print(f"  ✅ Metrics exported to {output_file}")

    print("\n" + "=" * 70)
    print("✅ H67 Agent Self-Test PASSED")
    print("=" * 70)
