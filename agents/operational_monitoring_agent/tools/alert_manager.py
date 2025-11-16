"""
AlertManager Tool (H67): Manages alerts for SLO violations and system health.

Implements industry-standard alerting patterns:
- Google SRE: Multi-window, multi-burn-rate alerting
- AWS CloudWatch: Severity-based routing
- PagerDuty: On-call escalation policies
- Salesforce: Multi-channel notification (Slack, email, SMS)

Alert Severity Levels:
- P0 (Critical): SLO breach, immediate action required
- P1 (High): Fast burn rate, action needed within 1 hour
- P2 (Medium): Warning threshold, action needed within 24 hours
- P3 (Low): Informational, no immediate action required
"""

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional

try:
    from .slo_evaluator import SLOEvaluation, SLOStatus, ErrorBudgetStatus
except ImportError:
    # Allow direct execution
    import sys
    sys.path.insert(0, '/home/user/AiCan_2.0')
    from agents.operational_monitoring_agent.tools.slo_evaluator import SLOEvaluation, SLOStatus, ErrorBudgetStatus


class AlertSeverity(str, Enum):
    """Alert severity levels following industry standards"""
    P0_CRITICAL = "P0_critical"  # SLO breach
    P1_HIGH = "P1_high"  # Fast burn rate
    P2_MEDIUM = "P2_medium"  # Warning threshold
    P3_LOW = "P3_low"  # Informational


class AlertChannel(str, Enum):
    """Alert notification channels"""
    SLACK = "slack"
    EMAIL = "email"
    PAGERDUTY = "pagerduty"
    CONSOLE = "console"  # Stdout for testing


@dataclass
class Alert:
    """
    Alert object following PagerDuty/AWS CloudWatch pattern.

    Reference:
    - PagerDuty: https://support.pagerduty.com/docs/alerts
    - AWS CloudWatch Alarms: https://docs.aws.amazon.com/AmazonCloudWatch/
    """
    alert_id: str = field(default_factory=lambda: f"alert_{datetime.utcnow().timestamp()}")
    severity: AlertSeverity = AlertSeverity.P3_LOW
    title: str = ""
    description: str = ""
    slo_name: str = ""
    current_value: float = 0.0
    target_value: float = 0.0
    error_budget_remaining: float = 100.0
    burn_rate: Optional[float] = None
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    channels: List[AlertChannel] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    acknowledged: bool = False
    resolved: bool = False


class AlertManager:
    """
    Manages alerts following Google SRE multi-burn-rate methodology.

    Design Pattern: Multi-window, Multi-burn-rate Alerting
    Reference: https://sre.google/workbook/alerting-on-slos/

    Key Concept:
    - Fast burn (2% budget in 1 hour) → P0 alert
    - Slow burn (5% budget in 6 hours) → P1 alert
    - Warning (approaching SLO) → P2 alert
    - Informational → P3 alert
    """

    def __init__(self, service_name: str = "aican_autonomous_system"):
        """
        Initialize alert manager.

        Args:
            service_name: Name of service being monitored
        """
        self.service_name = service_name
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: List[Alert] = []

        # Alert routing configuration
        self.alert_routing = {
            AlertSeverity.P0_CRITICAL: [AlertChannel.PAGERDUTY, AlertChannel.SLACK, AlertChannel.EMAIL],
            AlertSeverity.P1_HIGH: [AlertChannel.SLACK, AlertChannel.EMAIL],
            AlertSeverity.P2_MEDIUM: [AlertChannel.SLACK],
            AlertSeverity.P3_LOW: [AlertChannel.CONSOLE],
        }

        print(f"[AlertManager] Initialized for {service_name}")

    def generate_alerts(
        self,
        evaluations: Dict[str, SLOEvaluation],
        error_budgets: Dict[str, ErrorBudgetStatus]
    ) -> List[Alert]:
        """
        Generate alerts based on SLO evaluations and error budgets.

        Implements multi-burn-rate alerting:
        - Burn rate >2.0 → P0 (fast burn)
        - Burn rate 1.0-2.0 → P1 (slow burn)
        - SLO warning → P2
        - Informational → P3

        Args:
            evaluations: SLO evaluation results
            error_budgets: Error budget status

        Returns:
            List of generated alerts
        """
        print("\n[AlertManager] Generating alerts...")

        alerts = []

        for slo_name, evaluation in evaluations.items():
            error_budget = error_budgets.get(slo_name)

            # Determine alert severity
            if evaluation.status == SLOStatus.BREACHED:
                # P0: SLO breach
                severity = AlertSeverity.P0_CRITICAL
                title = f"🚨 SLO BREACH: {slo_name}"
                description = (
                    f"SLO {slo_name} is in breach. "
                    f"Current value: {evaluation.current_value:.4f}, "
                    f"Target: {evaluation.target_value:.4f}. "
                    f"Immediate action required!"
                )
            elif error_budget and error_budget.burn_rate > 2.0:
                # P0: Fast burn rate
                severity = AlertSeverity.P0_CRITICAL
                title = f"🚨 FAST BURN: {slo_name}"
                description = (
                    f"Error budget for {slo_name} is burning at {error_budget.burn_rate:.2f}x rate. "
                    f"Budget remaining: {error_budget.remaining_percent:.1f}%. "
                    f"{error_budget.recommendation}"
                )
            elif error_budget and error_budget.burn_rate > 1.0:
                # P1: Slow burn rate
                severity = AlertSeverity.P1_HIGH
                title = f"⚠️  SLOW BURN: {slo_name}"
                description = (
                    f"Error budget for {slo_name} is burning at {error_budget.burn_rate:.2f}x rate. "
                    f"Budget remaining: {error_budget.remaining_percent:.1f}%."
                )
            elif evaluation.status == SLOStatus.WARNING:
                # P2: Warning threshold
                severity = AlertSeverity.P2_MEDIUM
                title = f"⚠️  WARNING: {slo_name}"
                description = (
                    f"SLO {slo_name} is approaching limit. "
                    f"Current value: {evaluation.current_value:.4f}, "
                    f"Target: {evaluation.target_value:.4f}."
                )
            else:
                # P3: Informational (compliant)
                severity = AlertSeverity.P3_LOW
                title = f"✅ COMPLIANT: {slo_name}"
                description = (
                    f"SLO {slo_name} is compliant. "
                    f"Current value: {evaluation.current_value:.4f}, "
                    f"Target: {evaluation.target_value:.4f}."
                )

            # Create alert
            alert = Alert(
                severity=severity,
                title=title,
                description=description,
                slo_name=slo_name,
                current_value=evaluation.current_value,
                target_value=evaluation.target_value,
                error_budget_remaining=evaluation.error_budget_remaining,
                burn_rate=error_budget.burn_rate if error_budget else None,
                channels=self.alert_routing[severity],
                metadata={
                    "service": self.service_name,
                    "slo_status": evaluation.status.value,
                    "compliance_percent": evaluation.compliance_percent,
                }
            )

            alerts.append(alert)

            # Only publish high-severity alerts
            if severity in [AlertSeverity.P0_CRITICAL, AlertSeverity.P1_HIGH, AlertSeverity.P2_MEDIUM]:
                self._publish_alert(alert)

        return alerts

    def _publish_alert(self, alert: Alert):
        """
        Publish alert to configured channels.

        In production: Integrate with Slack API, PagerDuty API, email service
        For now: Log to console
        """
        # Add to active alerts
        self.active_alerts[alert.alert_id] = alert
        self.alert_history.append(alert)

        # Publish to channels
        for channel in alert.channels:
            if channel == AlertChannel.CONSOLE:
                print(f"\n[ALERT {alert.severity.value}] {alert.title}")
                print(f"  └─ {alert.description}")
            elif channel == AlertChannel.SLACK:
                # In production: Post to Slack webhook
                print(f"[ALERT] Would send to Slack: {alert.title}")
            elif channel == AlertChannel.EMAIL:
                # In production: Send email via SendGrid/SES
                print(f"[ALERT] Would send email: {alert.title}")
            elif channel == AlertChannel.PAGERDUTY:
                # In production: Create PagerDuty incident
                print(f"[ALERT] Would page on-call: {alert.title}")

    def get_active_alerts(self, min_severity: Optional[AlertSeverity] = None) -> List[Alert]:
        """
        Get active alerts, optionally filtered by minimum severity.

        Args:
            min_severity: Minimum severity level to include

        Returns:
            List of active alerts
        """
        if min_severity is None:
            return list(self.active_alerts.values())

        severity_order = {
            AlertSeverity.P0_CRITICAL: 0,
            AlertSeverity.P1_HIGH: 1,
            AlertSeverity.P2_MEDIUM: 2,
            AlertSeverity.P3_LOW: 3,
        }

        min_level = severity_order[min_severity]

        return [
            alert for alert in self.active_alerts.values()
            if severity_order[alert.severity] <= min_level
        ]

    def acknowledge_alert(self, alert_id: str, acknowledged_by: str = "system"):
        """Acknowledge an active alert."""
        if alert_id in self.active_alerts:
            self.active_alerts[alert_id].acknowledged = True
            print(f"[AlertManager] Alert {alert_id} acknowledged by {acknowledged_by}")

    def resolve_alert(self, alert_id: str):
        """Resolve an active alert."""
        if alert_id in self.active_alerts:
            alert = self.active_alerts.pop(alert_id)
            alert.resolved = True
            print(f"[AlertManager] Alert {alert_id} resolved")

    def get_alert_summary(self) -> str:
        """Generate human-readable alert summary."""
        summary_lines = [
            "╔═══════════════════════════════════════════════════════════╗",
            "║                    ALERT SUMMARY                          ║",
            "╚═══════════════════════════════════════════════════════════╝",
            ""
        ]

        # Count by severity
        severity_counts = {
            AlertSeverity.P0_CRITICAL: 0,
            AlertSeverity.P1_HIGH: 0,
            AlertSeverity.P2_MEDIUM: 0,
            AlertSeverity.P3_LOW: 0,
        }

        for alert in self.active_alerts.values():
            severity_counts[alert.severity] += 1

        summary_lines.append(f"Total Active Alerts: {len(self.active_alerts)}")
        summary_lines.append(f"  P0 (Critical): {severity_counts[AlertSeverity.P0_CRITICAL]}")
        summary_lines.append(f"  P1 (High):     {severity_counts[AlertSeverity.P1_HIGH]}")
        summary_lines.append(f"  P2 (Medium):   {severity_counts[AlertSeverity.P2_MEDIUM]}")
        summary_lines.append(f"  P3 (Low):      {severity_counts[AlertSeverity.P3_LOW]}")
        summary_lines.append("")

        # Show critical and high alerts
        critical_alerts = self.get_active_alerts(min_severity=AlertSeverity.P1_HIGH)
        if critical_alerts:
            summary_lines.append("Critical/High Alerts:")
            for alert in critical_alerts:
                summary_lines.append(f"  [{alert.severity.value}] {alert.title}")
                summary_lines.append(f"    └─ {alert.description[:80]}...")
                summary_lines.append("")

        return "\n".join(summary_lines)

    def export_alerts_json(self, alerts: List[Alert]) -> str:
        """Export alerts in JSON format for external systems."""
        return json.dumps([asdict(alert) for alert in alerts], indent=2, default=str)


if __name__ == "__main__":
    """Self-test: Verify alert generation works"""
    import sys
    sys.path.insert(0, '/home/user/AiCan_2.0')
    from agents.operational_monitoring_agent.tools.sli_collector import SLICollector
    from agents.operational_monitoring_agent.tools.slo_evaluator import SLOEvaluator

    print("\n" + "=" * 60)
    print("AlertManager Self-Test")
    print("=" * 60)

    # Collect SLIs
    collector = SLICollector(lookback_minutes=60)
    slis = collector.collect_all_slis()

    # Evaluate SLOs
    evaluator = SLOEvaluator()
    evaluations = evaluator.evaluate_all_slos(slis)
    error_budgets = evaluator.calculate_error_budgets(evaluations)

    # Generate alerts
    alert_manager = AlertManager(service_name="aican_test")
    alerts = alert_manager.generate_alerts(evaluations, error_budgets)

    print(f"\n[Self-Test] Generated {len(alerts)} alerts")
    print("\n" + alert_manager.get_alert_summary())

    print("\n✅ [Self-Test Complete]")
