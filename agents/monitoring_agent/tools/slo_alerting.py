"""
SLOAlerting Tool (H67): Multi-Window Burn Rate Monitoring.

Implements AWS CloudWatch Application Signals burn rate alerting:
- Short window (1 hour): Fast detection of severe issues (10% error budget burn)
- Medium window (6 hours): Detect sustained degradation (5% burn)
- Long window (24 hours): Trend analysis and capacity planning (2% burn)

Architecture Pattern: AWS CloudWatch Application Signals + Google SRE Error Budgets
Reference:
- AWS: https://aws.amazon.com/blogs/mt/alarming-on-slos-in-amazon-search-with-cloudwatch-application-signals-part-1/
- Google SRE: https://sre.google/workbook/alerting-on-slos/

Key Design Decisions (KIO):
- KEEP: Multi-window burn rate, error budget enforcement, severity levels
- INTEGRATE: Agent-specific SLOs, actionable alerts, escalation policies
- OMIT: PagerDuty integration (v1), SMS/phone alerts (use GitHub Issues)
"""

import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum


class AlertSeverity(str, Enum):
    """Alert severity levels."""
    P0 = "critical"  # Immediate action required
    P1 = "warning"   # Action required within hours
    P2 = "info"      # Informational, review when available


@dataclass
class ServiceLevelObjective:
    """
    Service Level Objective (SLO) definition.

    Example:
        SLO("h59_latency", 0.95, "h59_offer_generation_latency_ms < 10000")
        → 95% of offers must be generated within 10 seconds
    """
    name: str
    target: float  # 0.0 to 1.0 (e.g., 0.95 = 95%)
    sli_expression: str  # Human-readable SLI definition
    error_budget: float = None  # Calculated as (1 - target)
    burn_rate_thresholds: Dict[str, float] = None  # Window → burn rate multiplier

    def __post_init__(self):
        """Calculate error budget and default burn rate thresholds."""
        if self.error_budget is None:
            self.error_budget = 1.0 - self.target

        if self.burn_rate_thresholds is None:
            # AWS CloudWatch recommended thresholds
            self.burn_rate_thresholds = {
                "1h": 10.0,   # 10x burn rate → 10% budget consumed in 1 hour
                "6h": 5.0,    # 5x burn rate → 30% budget consumed in 6 hours
                "24h": 2.0,   # 2x burn rate → 48% budget consumed in 24 hours
            }


@dataclass
class BurnRateAlert:
    """Alert triggered by error budget burn rate violation."""
    slo_name: str
    severity: AlertSeverity
    window: str  # "1h", "6h", "24h"
    burn_rate: float  # Actual burn rate
    threshold: float  # Expected burn rate threshold
    error_budget_consumed_percent: float
    remaining_error_budget_percent: float
    message: str
    timestamp: str
    actionable_steps: List[str]
    metadata: Dict[str, Any]


class SLOAlerting:
    """
    Production-grade SLO alerting with multi-window burn rate monitoring.

    Implements error budget burn rate alerting:
    - 1-hour window: Detect immediate incidents (P0)
    - 6-hour window: Detect sustained degradation (P1)
    - 24-hour window: Detect trending issues (P2)
    """

    # Pre-defined SLOs for AiCan agents
    DEFAULT_SLOS = [
        ServiceLevelObjective(
            name="h59_latency_slo",
            target=0.95,
            sli_expression="P95(h59_offer_generation_latency_ms) < 10000ms"
        ),
        ServiceLevelObjective(
            name="h59_cost_slo",
            target=0.99,
            sli_expression="h59_offer_generation_cost_usd < $0.50"
        ),
        ServiceLevelObjective(
            name="h59_error_rate_slo",
            target=0.98,
            sli_expression="h59_offer_generation_error_rate < 2%"
        ),
        ServiceLevelObjective(
            name="h63_budget_compliance_slo",
            target=1.00,  # 100% compliance required
            sli_expression="h63_budget_utilization_percent <= 100%"
        ),
        ServiceLevelObjective(
            name="h62_redundancy_slo",
            target=0.95,
            sli_expression="h62_redundancy_percent < 5%"
        ),
    ]

    def __init__(self, metric_collector, custom_slos: List[ServiceLevelObjective] = None):
        """
        Initialize SLOAlerting.

        Args:
            metric_collector: MetricCollector instance for querying metrics
            custom_slos: Optional custom SLOs (defaults to DEFAULT_SLOS)
        """
        self.metric_collector = metric_collector
        self.slos = custom_slos or self.DEFAULT_SLOS

        # Alert history (for deduplication and trending)
        self.alert_history: List[BurnRateAlert] = []

        print("[H67 SLOAlerting] Initialized")
        print(f"  SLOs configured: {len(self.slos)}")
        for slo in self.slos:
            print(f"    - {slo.name}: {slo.target * 100:.1f}% target, {slo.error_budget * 100:.1f}% error budget")

    def evaluate_slo(self, slo: ServiceLevelObjective, window_seconds: int) -> Optional[float]:
        """
        Evaluate SLO compliance for a given time window.

        Args:
            slo: ServiceLevelObjective to evaluate
            window_seconds: Time window in seconds

        Returns:
            Actual SLI value (0.0 to 1.0) or None if insufficient data
        """
        # Parse SLO name to determine which metrics to query
        if slo.name.startswith("h59_latency"):
            # Check P95 latency
            p95_latency = self.metric_collector.calculate_percentile(
                "h59_offer_generation_latency_ms",
                percentile=95,
                window_seconds=window_seconds
            )

            if p95_latency is None:
                return None

            # SLI: percentage of time P95 < 10s
            return 1.0 if p95_latency < 10000 else 0.0

        elif slo.name.startswith("h59_cost"):
            # Check cost per offer
            cost_samples = self.metric_collector.query_metrics(
                "h59_offer_generation_cost_usd",
                window_seconds=window_seconds
            )

            if not cost_samples or len(cost_samples) < 10:
                return None

            # SLI: percentage of offers within $0.50
            within_budget = sum(1 for s in cost_samples if s.value <= 0.50)
            return within_budget / len(cost_samples)

        elif slo.name.startswith("h59_error_rate"):
            # Check error rate
            total_requests = len(self.metric_collector.query_metrics(
                "h59_offer_generation_latency_ms",
                window_seconds=window_seconds
            ))

            errors = len(self.metric_collector.query_metrics(
                "h59_offer_generation_errors",
                window_seconds=window_seconds
            ))

            if total_requests == 0:
                return None

            error_rate = errors / total_requests
            return 1.0 - error_rate  # SLI is success rate

        elif slo.name.startswith("h63_budget"):
            # Check budget compliance
            utilization_samples = self.metric_collector.query_metrics(
                "h63_budget_utilization_percent",
                window_seconds=window_seconds
            )

            if not utilization_samples:
                return None

            # SLI: percentage of time utilization <= 100%
            compliant = sum(1 for s in utilization_samples if s.value <= 100)
            return compliant / len(utilization_samples)

        elif slo.name.startswith("h62_redundancy"):
            # Check redundancy level
            redundancy_samples = self.metric_collector.query_metrics(
                "h62_redundancy_percent",
                window_seconds=window_seconds
            )

            if not redundancy_samples:
                return None

            # SLI: percentage of time redundancy < 5%
            optimal = sum(1 for s in redundancy_samples if s.value < 5.0)
            return optimal / len(redundancy_samples)

        return None

    def calculate_burn_rate(self, slo: ServiceLevelObjective, window_seconds: int) -> Optional[float]:
        """
        Calculate error budget burn rate for a time window.

        Burn rate = (error_budget_consumed / window_duration) / (total_error_budget / 30_days)

        Example:
            If 10% of error budget is consumed in 1 hour:
            burn_rate = (0.10 / 1h) / (error_budget / 30d) = 72x

        Args:
            slo: ServiceLevelObjective to evaluate
            window_seconds: Time window

        Returns:
            Burn rate multiplier or None if insufficient data
        """
        actual_sli = self.evaluate_slo(slo, window_seconds)

        if actual_sli is None:
            return None

        # Calculate error rate in this window
        error_rate = 1.0 - actual_sli

        # Calculate expected error rate (error budget spread over 30 days)
        expected_error_rate = slo.error_budget

        # Burn rate = actual / expected
        if expected_error_rate == 0:
            return 0.0

        burn_rate = error_rate / expected_error_rate

        return burn_rate

    def check_burn_rate_violations(self) -> List[BurnRateAlert]:
        """
        Check all SLOs for burn rate violations across all time windows.

        Returns:
            List of BurnRateAlert objects for violations
        """
        alerts = []

        for slo in self.slos:
            # Check each time window
            for window_name, threshold in slo.burn_rate_thresholds.items():
                window_seconds = self._parse_window(window_name)

                burn_rate = self.calculate_burn_rate(slo, window_seconds)

                if burn_rate is None:
                    continue  # Insufficient data

                if burn_rate >= threshold:
                    # Violation detected
                    severity = self._determine_severity(window_name)

                    error_budget_consumed = burn_rate * slo.error_budget * 100
                    remaining_error_budget = (1.0 - (burn_rate * slo.error_budget)) * 100

                    alert = BurnRateAlert(
                        slo_name=slo.name,
                        severity=severity,
                        window=window_name,
                        burn_rate=burn_rate,
                        threshold=threshold,
                        error_budget_consumed_percent=error_budget_consumed,
                        remaining_error_budget_percent=remaining_error_budget,
                        message=self._generate_alert_message(slo, window_name, burn_rate, threshold),
                        timestamp=datetime.utcnow().isoformat(),
                        actionable_steps=self._generate_actionable_steps(slo),
                        metadata={
                            "sli_expression": slo.sli_expression,
                            "target": slo.target,
                            "error_budget": slo.error_budget
                        }
                    )

                    alerts.append(alert)
                    self.alert_history.append(alert)

        return alerts

    def _parse_window(self, window_name: str) -> int:
        """Convert window name (e.g., '1h', '6h', '24h') to seconds."""
        window_map = {
            "1h": 3600,
            "6h": 21600,
            "24h": 86400,
        }
        return window_map.get(window_name, 3600)

    def _determine_severity(self, window_name: str) -> AlertSeverity:
        """Determine alert severity based on time window."""
        if window_name == "1h":
            return AlertSeverity.P0  # Critical - immediate action
        elif window_name == "6h":
            return AlertSeverity.P1  # Warning - action within hours
        else:
            return AlertSeverity.P2  # Info - review when available

    def _generate_alert_message(
        self,
        slo: ServiceLevelObjective,
        window: str,
        burn_rate: float,
        threshold: float
    ) -> str:
        """Generate human-readable alert message."""
        return (
            f"🚨 SLO VIOLATION: {slo.name}\n"
            f"Error budget burn rate exceeded in {window} window.\n"
            f"Burn rate: {burn_rate:.2f}x (threshold: {threshold:.2f}x)\n"
            f"SLI: {slo.sli_expression}\n"
            f"At this rate, error budget will be exhausted in {self._calculate_time_to_exhaustion(burn_rate, slo.error_budget)}"
        )

    def _calculate_time_to_exhaustion(self, burn_rate: float, error_budget: float) -> str:
        """Calculate time until error budget is exhausted."""
        if burn_rate == 0:
            return "never"

        # Assume 30-day error budget period
        days_remaining = (error_budget / burn_rate) * 30

        if days_remaining < 1:
            hours = days_remaining * 24
            return f"{hours:.1f} hours"
        else:
            return f"{days_remaining:.1f} days"

    def _generate_actionable_steps(self, slo: ServiceLevelObjective) -> List[str]:
        """Generate actionable remediation steps for SLO violation."""
        steps = []

        if slo.name.startswith("h59_latency"):
            steps = [
                "1. Check H59 Product Agent logs for slow Gemini API calls",
                "2. Verify intelligent routing is enabled (use Flash model for low-value leads)",
                "3. Review prompt caching effectiveness",
                "4. Consider scaling H59 agent instances or adding rate limiting"
            ]
        elif slo.name.startswith("h59_cost"):
            steps = [
                "1. Audit recent offers for high token usage",
                "2. Check if prompt template has increased in size",
                "3. Verify intelligent routing is working (Flash vs Pro model selection)",
                "4. Review caching hit rate"
            ]
        elif slo.name.startswith("h63_budget"):
            steps = [
                "1. IMMEDIATE: Block all LLM calls until next budget cycle",
                "2. Review H59 usage logs for anomalies",
                "3. Verify H63 Cost Monitoring Agent is blocking requests",
                "4. Escalate to Lead Strategist (GG) for budget adjustment approval"
            ]
        elif slo.name.startswith("h62_redundancy"):
            steps = [
                "1. Run H62 CodebasePrunerAgent workflow",
                "2. Review top redundancy targets",
                "3. Create refactoring PR for high-value targets",
                "4. Schedule regular pruning runs (weekly)"
            ]

        return steps

    def generate_slo_dashboard_report(self) -> str:
        """
        Generate human-readable SLO dashboard report.

        Returns:
            Markdown-formatted dashboard
        """
        report = []
        report.append("# 🟢 AiCan 2.0 SLO Dashboard (H67)")
        report.append(f"**Generated:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
        report.append("")
        report.append("## Service Level Objectives")
        report.append("")

        for slo in self.slos:
            report.append(f"### {slo.name}")
            report.append(f"- **Target:** {slo.target * 100:.1f}%")
            report.append(f"- **Error Budget:** {slo.error_budget * 100:.1f}%")
            report.append(f"- **SLI:** {slo.sli_expression}")
            report.append("")

            # Evaluate SLO across all windows
            for window_name in ["1h", "6h", "24h"]:
                window_seconds = self._parse_window(window_name)
                actual_sli = self.evaluate_slo(slo, window_seconds)
                burn_rate = self.calculate_burn_rate(slo, window_seconds)

                if actual_sli is not None:
                    status_emoji = "✅" if actual_sli >= slo.target else "⚠️"
                    report.append(
                        f"  - **{window_name} window:** {status_emoji} "
                        f"SLI: {actual_sli * 100:.2f}% (burn rate: {burn_rate:.2f}x)"
                    )
                else:
                    report.append(f"  - **{window_name} window:** ⏸️ Insufficient data")

            report.append("")

        # Active alerts
        active_alerts = self.check_burn_rate_violations()

        if active_alerts:
            report.append("## 🚨 Active Alerts")
            report.append("")

            for alert in active_alerts:
                severity_emoji = "🔴" if alert.severity == AlertSeverity.P0 else "🟡" if alert.severity == AlertSeverity.P1 else "🔵"
                report.append(f"### {severity_emoji} [{alert.severity.value.upper()}] {alert.slo_name}")
                report.append(f"**Window:** {alert.window}")
                report.append(f"**Burn Rate:** {alert.burn_rate:.2f}x (threshold: {alert.threshold:.2f}x)")
                report.append(f"**Error Budget Consumed:** {alert.error_budget_consumed_percent:.2f}%")
                report.append("")
                report.append("**Actionable Steps:**")
                for step in alert.actionable_steps:
                    report.append(f"  {step}")
                report.append("")
        else:
            report.append("## ✅ No Active Alerts")
            report.append("")
            report.append("All SLOs are compliant. System is healthy.")
            report.append("")

        return "\n".join(report)


if __name__ == "__main__":
    """Self-test: Verify SLO alerting works."""
    print("\n" + "=" * 70)
    print("SLOAlerting Self-Test")
    print("=" * 70)

    # Import MetricCollector for testing
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from metric_collector import MetricCollector

    collector = MetricCollector()

    # Simulate metrics
    print("\n[Test] Simulating metrics...")

    # H59: Good performance (within SLO)
    for i in range(50):
        collector.record_metric("h59_offer_generation_latency_ms", 5000 + (i * 50), {}, "ms")
        collector.record_metric("h59_offer_generation_cost_usd", 0.10, {}, "usd")

    # H63: Good budget compliance
    collector.record_metric("h63_budget_utilization_percent", 35.0, {}, "percent")

    # H62: Optimal redundancy
    collector.record_metric("h62_redundancy_percent", 3.5, {}, "percent")

    print(f"  Recorded {len(collector.metrics)} metrics")

    # Initialize alerting
    print("\n[Test] Initializing SLOAlerting...")
    alerting = SLOAlerting(collector)

    # Check for violations
    print("\n[Test] Checking for SLO violations...")
    alerts = alerting.check_burn_rate_violations()

    if alerts:
        print(f"  🚨 Found {len(alerts)} violations:")
        for alert in alerts:
            print(f"    - {alert.slo_name}: {alert.severity.value} (burn rate: {alert.burn_rate:.2f}x)")
    else:
        print("  ✅ No violations detected")

    # Generate dashboard
    print("\n[Test] Generating SLO Dashboard...")
    dashboard = alerting.generate_slo_dashboard_report()
    print("\n" + dashboard)

    print("\n✅ [SLOAlerting Self-Test Complete]")
