"""
OperationalMonitoringAgent (H67): P5 Production Health Guardrail.

The final phase of the H59-H67 structural overhaul, implementing centralized
observability for the autonomous monetization system.

Architecture: Production-grade monitoring following industry best practices:
- Google SRE: Four Golden Signals (Latency, Traffic, Errors, Saturation)
- AWS CloudWatch: Multi-window burn rate alerting (1h/6h/24h)
- Prometheus: Pull-based metric exporters with time-series storage
- Meta: Real-time metric federation across multiple agents

This agent ensures the autonomous system (H59-H66) operates safely and
efficiently in production, providing evidence-based health assessment and
proactive alerting.

Experiment ID: H67-OPERATIONAL-MONITORING
Hypothesis: Centralized monitoring reduces MTTR by ≥50% and prevents budget overruns
Target: 99.9% uptime for H59/H63 agents, <1% false positive alert rate

Reference Implementations:
- Google SRE: https://sre.google/sre-book/monitoring-distributed-systems/
- AWS CloudWatch: https://aws.amazon.com/blogs/mt/alarming-on-slos-in-amazon-search-with-cloudwatch-application-signals-part-1/
- Prometheus: https://prometheus.io/docs/instrumenting/writing_exporters/
"""

import time
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

# Handle imports for both module and standalone execution
try:
    from .tools.metric_collector import MetricCollector, GoldenSignal
    from .tools.slo_alerting import SLOAlerting, BurnRateAlert, AlertSeverity
except ImportError:
    # Standalone execution
    sys.path.insert(0, str(Path(__file__).parent / "tools"))
    from metric_collector import MetricCollector, GoldenSignal
    from slo_alerting import SLOAlerting, BurnRateAlert, AlertSeverity


class OperationalMonitoringAgent:
    """
    H67 Operational Monitoring Agent - P5 Production Health Guardrail.

    Orchestrates production health monitoring across all agents:
    1. Collects metrics from H59/H63/H62 agents (Four Golden Signals)
    2. Evaluates SLO compliance with burn rate alerting
    3. Generates health dashboards and reports
    4. Publishes alerts to GitHub Issues for team coordination

    This is the final piece of the autonomous monetization infrastructure,
    ensuring the system operates safely and efficiently.
    """

    VERSION = "1.0.0"

    def __init__(self, storage_path: str = "agents/monitoring_agent/storage"):
        """
        Initialize H67 Operational Monitoring Agent.

        Args:
            storage_path: Directory for persisting metrics and reports
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)

        # Initialize tools
        self.metric_collector = MetricCollector(storage_path=str(self.storage_path))
        self.slo_alerting = SLOAlerting(metric_collector=self.metric_collector)

        # Agent state
        self.last_health_check_time = None
        self.health_check_count = 0

        print(f"\n{'=' * 70}")
        print(f"[H67 Monitoring Agent] Initialized (v{self.VERSION})")
        print(f"{'=' * 70}")
        print(f"Storage: {self.storage_path}")
        print(f"Metrics Collected: {len(self.metric_collector.metrics)}")
        print(f"SLOs Configured: {len(self.slo_alerting.slos)}")
        print("")

    def collect_metrics_from_agent(self, agent_name: str, metrics: Dict[str, Any]):
        """
        Collect metrics from a specific agent.

        This method is called by H59/H63/H62 agents to publish their metrics.

        Args:
            agent_name: Name of the agent (e.g., "h59_product_agent")
            metrics: Dict of metric_name → value
        """
        print(f"[H67 Monitoring] Collecting metrics from {agent_name}...")

        for metric_name, value in metrics.items():
            full_metric_name = f"{agent_name}_{metric_name}"

            # Determine unit based on metric name
            unit = ""
            if "latency" in metric_name or "time" in metric_name:
                unit = "ms"
            elif "cost" in metric_name or "savings" in metric_name:
                unit = "usd"
            elif "percent" in metric_name or "rate" in metric_name:
                unit = "percent"
            elif "count" in metric_name:
                unit = "count"

            self.metric_collector.record_metric(
                name=full_metric_name,
                value=float(value),
                labels={"agent": agent_name},
                unit=unit
            )

        print(f"  Recorded {len(metrics)} metrics from {agent_name}")

    def run_health_check(self, verbose: bool = True) -> Dict[str, Any]:
        """
        Execute comprehensive production health check.

        Workflow:
        1. Collect Four Golden Signals from all agents
        2. Evaluate SLO compliance across time windows
        3. Check for burn rate violations
        4. Generate health report with actionable insights

        Args:
            verbose: Print detailed output (default: True)

        Returns:
            Dict with overall health status and metrics
        """
        self.health_check_count += 1
        start_time = time.time()

        if verbose:
            print(f"\n{'=' * 70}")
            print(f"[H67 Health Check #{self.health_check_count}]")
            print(f"{'=' * 70}")
            print(f"Timestamp: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
            print("")

        # Phase 1: Collect Golden Signals
        if verbose:
            print("[Phase 1] Collecting Four Golden Signals...")

        golden_signals = self.metric_collector.collect_golden_signals()

        if verbose:
            for signal_name, signal in golden_signals.items():
                status_emoji = "✅" if signal.status == "healthy" else "⚠️" if signal.status == "warning" else "🚨"
                print(f"  {status_emoji} {signal_name}: {signal.value:.2f} {signal.unit} ({signal.status})")

        # Phase 2: Collect Agent-Specific Health
        if verbose:
            print("\n[Phase 2] Collecting Agent Health Metrics...")

        agent_health = self.metric_collector.collect_agent_health_metrics()

        if verbose:
            for agent_name, metrics in agent_health.get("agents", {}).items():
                status = metrics.get("status", "unknown")
                status_emoji = "✅" if status in ["healthy", "optimal", "COMPLIANT"] else "⚠️"
                print(f"  {status_emoji} {agent_name}: {status}")

        # Phase 3: Check SLO Violations
        if verbose:
            print("\n[Phase 3] Evaluating SLO Compliance...")

        violations = self.slo_alerting.check_burn_rate_violations()

        if verbose:
            if violations:
                print(f"  🚨 Found {len(violations)} SLO violations:")
                for alert in violations:
                    severity_emoji = "🔴" if alert.severity == AlertSeverity.P0 else "🟡"
                    print(f"    {severity_emoji} [{alert.severity.value.upper()}] {alert.slo_name} ({alert.window} window)")
            else:
                print("  ✅ No SLO violations detected")

        # Phase 4: Calculate Overall Health Score
        overall_health = self._calculate_overall_health(golden_signals, violations)

        execution_time_ms = (time.time() - start_time) * 1000

        if verbose:
            print(f"\n[Health Check Complete]")
            print(f"Overall Health: {overall_health['status']}")
            print(f"Health Score: {overall_health['score']:.1f}/100")
            print(f"Execution Time: {execution_time_ms:.2f}ms")
            print(f"{'=' * 70}\n")

        self.last_health_check_time = datetime.utcnow().isoformat()

        return {
            "timestamp": self.last_health_check_time,
            "execution_time_ms": execution_time_ms,
            "overall_health": overall_health,
            "golden_signals": {
                name: {
                    "type": signal.signal_type,
                    "value": signal.value,
                    "unit": signal.unit,
                    "status": signal.status
                }
                for name, signal in golden_signals.items()
            },
            "agent_health": agent_health.get("agents", {}),
            "slo_violations": [
                {
                    "slo_name": alert.slo_name,
                    "severity": alert.severity.value,
                    "window": alert.window,
                    "burn_rate": alert.burn_rate,
                    "error_budget_consumed_percent": alert.error_budget_consumed_percent,
                    "message": alert.message,
                    "actionable_steps": alert.actionable_steps
                }
                for alert in violations
            ],
            "health_check_count": self.health_check_count,
            "version": self.VERSION
        }

    def _calculate_overall_health(
        self,
        golden_signals: Dict[str, GoldenSignal],
        violations: List[BurnRateAlert]
    ) -> Dict[str, Any]:
        """
        Calculate overall system health score.

        Scoring:
        - Start with 100 points
        - Deduct 10 points per unhealthy Golden Signal
        - Deduct 30 points per P0 violation
        - Deduct 15 points per P1 violation
        - Deduct 5 points per P2 violation

        Returns:
            Dict with status (healthy/degraded/critical) and score (0-100)
        """
        score = 100.0

        # Deduct for unhealthy signals
        for signal in golden_signals.values():
            if signal.status == "warning":
                score -= 5
            elif signal.status == "critical":
                score -= 10

        # Deduct for SLO violations
        for violation in violations:
            if violation.severity == AlertSeverity.P0:
                score -= 30
            elif violation.severity == AlertSeverity.P1:
                score -= 15
            elif violation.severity == AlertSeverity.P2:
                score -= 5

        score = max(score, 0.0)

        # Determine status
        if score >= 90:
            status = "healthy"
        elif score >= 70:
            status = "degraded"
        else:
            status = "critical"

        return {
            "status": status,
            "score": score,
            "total_signals": len(golden_signals),
            "total_violations": len(violations),
            "p0_violations": sum(1 for v in violations if v.severity == AlertSeverity.P0),
            "p1_violations": sum(1 for v in violations if v.severity == AlertSeverity.P1),
            "p2_violations": sum(1 for v in violations if v.severity == AlertSeverity.P2)
        }

    def generate_dashboard_report(self) -> str:
        """
        Generate comprehensive dashboard report for production health.

        Returns:
            Markdown-formatted dashboard suitable for GitHub Issues
        """
        # Run health check to get latest data
        health_data = self.run_health_check(verbose=False)

        report = []
        report.append("# 🟢 AiCan 2.0 Production Health Dashboard (H67)")
        report.append(f"**Generated:** {health_data['timestamp']}")
        report.append(f"**Health Check:** #{health_data['health_check_count']}")
        report.append("")

        # Overall Health
        overall = health_data['overall_health']
        health_emoji = "🟢" if overall['status'] == "healthy" else "🟡" if overall['status'] == "degraded" else "🔴"

        report.append(f"## {health_emoji} Overall Health: {overall['status'].upper()}")
        report.append(f"**Health Score:** {overall['score']:.1f}/100")
        report.append("")

        # Golden Signals
        report.append("## 📊 Four Golden Signals")
        report.append("")

        for signal_name, signal_data in health_data['golden_signals'].items():
            status_emoji = "✅" if signal_data['status'] == "healthy" else "⚠️" if signal_data['status'] == "warning" else "🚨"
            report.append(
                f"- {status_emoji} **{signal_name}** ({signal_data['type']}): "
                f"{signal_data['value']:.2f} {signal_data['unit']}"
            )

        report.append("")

        # Agent Health
        report.append("## 🤖 Agent Health")
        report.append("")

        for agent_name, metrics in health_data['agent_health'].items():
            status = metrics.get('status', 'unknown')
            status_emoji = "✅" if status in ["healthy", "optimal", "COMPLIANT"] else "⚠️"

            report.append(f"### {status_emoji} {agent_name.replace('_', ' ').title()}")

            # Display key metrics
            if agent_name == "h59_product_agent":
                report.append(f"- Offers Generated (24h): {metrics.get('total_offers_generated_24h', 0)}")
                report.append(f"- P95 Latency: {metrics.get('p95_latency_ms', 0):.2f}ms")
                report.append(f"- SLO Compliance: {metrics.get('slo_compliance_percent', 0):.1f}%")
                report.append(f"- Total Cost (24h): ${metrics.get('total_cost_24h_usd', 0):.4f}")
            elif agent_name == "h63_cost_monitoring":
                report.append(f"- Budget Utilization: {metrics.get('current_budget_utilization_percent', 0):.1f}%")
                report.append(f"- Budget Breaches (7d): {metrics.get('budget_breaches_7d', 0)}")
            elif agent_name == "h62_codebase_pruner":
                report.append(f"- Current Redundancy: {metrics.get('current_redundancy_percent', 0):.1f}%")
                report.append(f"- Savings (30d): ${metrics.get('total_savings_30d_usd', 0):.2f}")

            report.append("")

        # SLO Violations
        if health_data['slo_violations']:
            report.append("## 🚨 Active SLO Violations")
            report.append("")

            for violation in health_data['slo_violations']:
                severity_emoji = "🔴" if violation['severity'] == "critical" else "🟡" if violation['severity'] == "warning" else "🔵"

                report.append(f"### {severity_emoji} [{violation['severity'].upper()}] {violation['slo_name']}")
                report.append(f"**Window:** {violation['window']}")
                report.append(f"**Burn Rate:** {violation['burn_rate']:.2f}x")
                report.append(f"**Error Budget Consumed:** {violation['error_budget_consumed_percent']:.2f}%")
                report.append("")
                report.append("**Actionable Steps:**")
                for step in violation['actionable_steps']:
                    report.append(f"  {step}")
                report.append("")
        else:
            report.append("## ✅ No Active SLO Violations")
            report.append("")
            report.append("All SLOs are compliant. System is operating within defined parameters.")
            report.append("")

        # SLO Dashboard
        report.append("---")
        report.append("")
        slo_dashboard = self.slo_alerting.generate_slo_dashboard_report()
        report.append(slo_dashboard)

        return "\n".join(report)

    def export_prometheus_metrics(self) -> str:
        """
        Export metrics in Prometheus text format for /metrics endpoint.

        Returns:
            Prometheus-formatted metrics
        """
        return self.metric_collector.export_prometheus_format()

    def get_agent_status(self) -> Dict[str, Any]:
        """
        Get current agent status (for health check endpoints).

        Returns:
            Dict with agent metadata and status
        """
        return {
            "agent_name": "h67_operational_monitoring",
            "version": self.VERSION,
            "status": "operational",
            "last_health_check": self.last_health_check_time,
            "health_check_count": self.health_check_count,
            "metrics_collected": len(self.metric_collector.metrics),
            "slos_configured": len(self.slo_alerting.slos),
            "storage_path": str(self.storage_path)
        }


if __name__ == "__main__":
    """
    Self-test: Verify H67 monitoring agent operational.

    This test demonstrates the complete monitoring workflow:
    1. Initialize agent
    2. Simulate metrics from H59/H63/H62
    3. Run health check
    4. Generate dashboard report
    5. Export Prometheus metrics
    """
    print("\n" + "=" * 70)
    print("H67 Operational Monitoring Agent - Self-Test")
    print("=" * 70)

    # Initialize agent
    agent = OperationalMonitoringAgent()

    # Simulate metrics from H59 Product Agent
    print("\n[Test] Simulating H59 Product Agent metrics...")
    h59_metrics = {
        "offer_generation_latency_ms": 4500.0,
        "offer_generation_cost_usd": 0.12,
        "total_offers_generated": 25
    }
    agent.collect_metrics_from_agent("h59_product_agent", h59_metrics)

    # Add more samples for statistical significance
    for i in range(40):
        agent.metric_collector.record_metric(
            "h59_product_agent_offer_generation_latency_ms",
            4000 + (i * 100),
            {"agent": "h59_product_agent"},
            "ms"
        )

    # Simulate H63 Cost Monitoring metrics
    print("\n[Test] Simulating H63 Cost Monitoring metrics...")
    h63_metrics = {
        "budget_utilization_percent": 38.5
    }
    agent.collect_metrics_from_agent("h63_cost_monitoring", h63_metrics)

    # Simulate H62 Pruner metrics
    print("\n[Test] Simulating H62 Codebase Pruner metrics...")
    h62_metrics = {
        "redundancy_percent": 4.2,
        "ci_cost_savings_usd": 0.75
    }
    agent.collect_metrics_from_agent("h62_codebase_pruner", h62_metrics)

    # Run health check
    print("\n[Test] Running production health check...")
    health_result = agent.run_health_check(verbose=True)

    # Generate dashboard
    print("\n[Test] Generating dashboard report...")
    dashboard = agent.generate_dashboard_report()

    # Display dashboard
    print("\n" + "=" * 70)
    print("DASHBOARD REPORT")
    print("=" * 70)
    print(dashboard)

    # Export Prometheus metrics
    print("\n[Test] Exporting Prometheus metrics...")
    prometheus_output = agent.export_prometheus_metrics()
    print("\n--- Prometheus Metrics (Sample) ---")
    print("\n".join(prometheus_output.splitlines()[:20]))
    print("...")

    # Agent status
    print("\n[Test] Getting agent status...")
    status = agent.get_agent_status()
    print(f"  Agent: {status['agent_name']}")
    print(f"  Version: {status['version']}")
    print(f"  Status: {status['status']}")
    print(f"  Metrics Collected: {status['metrics_collected']}")
    print(f"  Health Checks Run: {status['health_check_count']}")

    print("\n✅ [H67 Self-Test Complete]")
    print("=" * 70)
