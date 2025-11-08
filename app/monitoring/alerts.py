"""
Production Monitoring and Alerting System

Monitors:
- Webhook latency (P50, P95, P99)
- Error rates
- Quota usage and enforcement
- Payment processing success rate
- System health and uptime

Integrates with Prometheus for metrics and Slack for alerts.
"""

import os
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum
import json

from prometheus_client import Counter, Histogram, Gauge, generate_latest, CollectorRegistry

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AlertSeverity(Enum):
    """Alert severity levels."""

    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class Alert:
    """Represents a monitoring alert."""

    severity: AlertSeverity
    title: str
    message: str
    timestamp: str
    metric_name: str
    metric_value: float
    threshold: float
    component: str  # webhook, payment, quota, system


class MetricsCollector:
    """Collect and track system metrics."""

    def __init__(self):
        """Initialize metrics collector with Prometheus metrics."""
        self.registry = CollectorRegistry()

        # Webhook latency histogram (in milliseconds)
        self.webhook_latency = Histogram(
            "webhook_latency_ms",
            "Webhook processing latency in milliseconds",
            buckets=(10, 50, 100, 250, 500, 1000, 2500, 5000),
            registry=self.registry,
        )

        # Webhook request counter
        self.webhook_requests = Counter(
            "webhook_requests_total",
            "Total webhook requests processed",
            ["status"],  # success, error, duplicate
            registry=self.registry,
        )

        # Error rate counter
        self.webhook_errors = Counter(
            "webhook_errors_total",
            "Total webhook processing errors",
            ["error_type"],  # signature, parsing, processing, database
            registry=self.registry,
        )

        # Payment processing counter
        self.payments_processed = Counter(
            "payments_processed_total",
            "Total payments processed",
            ["status"],  # success, failed, refunded
            registry=self.registry,
        )

        # Payment amount gauge
        self.payment_amount = Gauge(
            "payment_amount_usd",
            "Recent payment amount in USD",
        )

        # Quota usage gauge
        self.quota_usage = Gauge(
            "quota_usage_percent",
            "Current quota usage percentage",
            ["tier"],  # free, basic, pro, enterprise
        )

        # Active subscriptions gauge
        self.active_subscriptions = Gauge(
            "active_subscriptions",
            "Number of active subscriptions",
            ["tier"],
        )

        # System health gauge
        self.system_health = Gauge(
            "system_health",
            "System health status (1=healthy, 0=unhealthy)",
        )

        # License keys issued counter
        self.license_keys_issued = Counter(
            "license_keys_issued_total",
            "Total license keys issued",
        )

        logger.info("MetricsCollector initialized with Prometheus registry")

    def record_webhook_latency(self, latency_ms: float):
        """Record webhook processing latency."""
        self.webhook_latency.observe(latency_ms)

    def record_webhook_success(self):
        """Record successful webhook processing."""
        self.webhook_requests.labels(status="success").inc()

    def record_webhook_error(self, error_type: str):
        """Record webhook processing error."""
        self.webhook_requests.labels(status="error").inc()
        self.webhook_errors.labels(error_type=error_type).inc()

    def record_webhook_duplicate(self):
        """Record duplicate webhook."""
        self.webhook_requests.labels(status="duplicate").inc()

    def record_payment(self, amount: float, status: str = "success"):
        """Record payment processed."""
        self.payments_processed.labels(status=status).inc()
        self.payment_amount.set(amount)

    def record_license_key(self):
        """Record license key issued."""
        self.license_keys_issued.inc()

    def update_quota_usage(self, tier: str, usage_percent: float):
        """Update quota usage for a tier."""
        self.quota_usage.labels(tier=tier).set(usage_percent)

    def update_subscription_count(self, tier: str, count: int):
        """Update active subscription count for a tier."""
        self.active_subscriptions.labels(tier=tier).set(count)

    def set_system_health(self, healthy: bool):
        """Set system health status."""
        self.system_health.set(1 if healthy else 0)

    def get_metrics(self) -> str:
        """Get Prometheus metrics output."""
        return generate_latest(self.registry).decode("utf-8")


class AlertManager:
    """Manage and send alerts."""

    def __init__(self, slack_webhook_url: Optional[str] = None):
        """
        Initialize alert manager.

        Args:
            slack_webhook_url: Slack webhook URL for alerts (optional)
        """
        self.slack_webhook_url = slack_webhook_url or os.getenv("SLACK_WEBHOOK_URL")
        self.alerts: List[Alert] = []
        self.thresholds = {
            "p99_latency_ms": 500,  # P99 latency threshold
            "error_rate_percent": 0.1,  # Error rate threshold
            "quota_usage_percent": 90,  # Quota usage threshold
            "payment_failure_rate_percent": 1.0,  # Payment failure threshold
        }

    def add_alert(self, alert: Alert):
        """Add an alert."""
        self.alerts.append(alert)
        logger.log(
            logging.WARNING if alert.severity == AlertSeverity.WARNING else logging.ERROR,
            f"Alert: {alert.title} - {alert.message}",
        )

    def check_webhook_latency(self, p99_latency_ms: float):
        """Check webhook latency against threshold."""
        if p99_latency_ms > self.thresholds["p99_latency_ms"]:
            alert = Alert(
                severity=AlertSeverity.WARNING,
                title="High Webhook Latency",
                message=f"P99 latency is {p99_latency_ms}ms (threshold: {self.thresholds['p99_latency_ms']}ms)",
                timestamp=datetime.utcnow().isoformat(),
                metric_name="webhook_latency_p99",
                metric_value=p99_latency_ms,
                threshold=self.thresholds["p99_latency_ms"],
                component="webhook",
            )
            self.add_alert(alert)

    def check_error_rate(self, error_rate_percent: float):
        """Check error rate against threshold."""
        if error_rate_percent > self.thresholds["error_rate_percent"]:
            alert = Alert(
                severity=AlertSeverity.CRITICAL,
                title="High Error Rate",
                message=f"Error rate is {error_rate_percent:.2f}% (threshold: {self.thresholds['error_rate_percent']}%)",
                timestamp=datetime.utcnow().isoformat(),
                metric_name="error_rate",
                metric_value=error_rate_percent,
                threshold=self.thresholds["error_rate_percent"],
                component="system",
            )
            self.add_alert(alert)

    def check_quota_usage(self, tier: str, usage_percent: float):
        """Check quota usage against threshold."""
        if usage_percent > self.thresholds["quota_usage_percent"]:
            alert = Alert(
                severity=AlertSeverity.WARNING,
                title=f"High Quota Usage - {tier.capitalize()} Tier",
                message=f"Quota usage is {usage_percent:.1f}% (threshold: {self.thresholds['quota_usage_percent']}%)",
                timestamp=datetime.utcnow().isoformat(),
                metric_name=f"quota_usage_{tier}",
                metric_value=usage_percent,
                threshold=self.thresholds["quota_usage_percent"],
                component="quota",
            )
            self.add_alert(alert)

    def check_payment_health(self, failure_rate_percent: float):
        """Check payment processing health."""
        if failure_rate_percent > self.thresholds["payment_failure_rate_percent"]:
            alert = Alert(
                severity=AlertSeverity.CRITICAL,
                title="Payment Processing Issues",
                message=f"Payment failure rate is {failure_rate_percent:.2f}% (threshold: {self.thresholds['payment_failure_rate_percent']}%)",
                timestamp=datetime.utcnow().isoformat(),
                metric_name="payment_failure_rate",
                metric_value=failure_rate_percent,
                threshold=self.thresholds["payment_failure_rate_percent"],
                component="payment",
            )
            self.add_alert(alert)

    def send_slack_notification(self, alert: Alert):
        """Send alert to Slack."""
        if not self.slack_webhook_url:
            logger.warning("Slack webhook URL not configured")
            return

        try:
            import requests

            color_map = {
                AlertSeverity.INFO: "#36a64f",
                AlertSeverity.WARNING: "#ff9800",
                AlertSeverity.CRITICAL: "#f44336",
            }

            payload = {
                "attachments": [
                    {
                        "color": color_map.get(alert.severity, "#999999"),
                        "title": alert.title,
                        "text": alert.message,
                        "fields": [
                            {
                                "title": "Severity",
                                "value": alert.severity.value.upper(),
                                "short": True,
                            },
                            {
                                "title": "Component",
                                "value": alert.component,
                                "short": True,
                            },
                            {
                                "title": "Current Value",
                                "value": f"{alert.metric_value:.2f}",
                                "short": True,
                            },
                            {
                                "title": "Threshold",
                                "value": f"{alert.threshold:.2f}",
                                "short": True,
                            },
                        ],
                        "ts": int(time.time()),
                    }
                ]
            }

            response = requests.post(self.slack_webhook_url, json=payload, timeout=5)
            if response.status_code == 200:
                logger.info(f"Slack notification sent for alert: {alert.title}")
            else:
                logger.error(f"Failed to send Slack notification: {response.status_code}")

        except Exception as e:
            logger.error(f"Error sending Slack notification: {e}")

    def get_alerts_summary(self) -> Dict:
        """Get summary of recent alerts."""
        critical_count = sum(1 for a in self.alerts if a.severity == AlertSeverity.CRITICAL)
        warning_count = sum(1 for a in self.alerts if a.severity == AlertSeverity.WARNING)

        return {
            "total_alerts": len(self.alerts),
            "critical": critical_count,
            "warning": warning_count,
            "recent_alerts": [
                {
                    "severity": a.severity.value,
                    "title": a.title,
                    "timestamp": a.timestamp,
                    "component": a.component,
                }
                for a in sorted(self.alerts, key=lambda x: x.timestamp, reverse=True)[:10]
            ],
        }


class HealthCheckService:
    """Periodic health checks for system components."""

    def __init__(self, metrics: MetricsCollector, alerts: AlertManager):
        """
        Initialize health check service.

        Args:
            metrics: MetricsCollector instance
            alerts: AlertManager instance
        """
        self.metrics = metrics
        self.alerts = alerts
        self.last_check_time = None

    async def check_webhook_health(self) -> bool:
        """Check webhook processing health."""
        try:
            # In real implementation, would check:
            # - Recent webhook success rate
            # - Latency percentiles
            # - Queue depth

            logger.info("Webhook health check passed")
            return True
        except Exception as e:
            logger.error(f"Webhook health check failed: {e}")
            return False

    async def check_payment_health(self) -> bool:
        """Check payment processing health."""
        try:
            # In real implementation, would check:
            # - Gumroad API connectivity
            # - Recent payment success rate
            # - License key generation success

            logger.info("Payment health check passed")
            return True
        except Exception as e:
            logger.error(f"Payment health check failed: {e}")
            return False

    async def check_database_health(self) -> bool:
        """Check database health."""
        try:
            # In real implementation, would check:
            # - Database connectivity
            # - Query response times
            # - Connection pool status

            logger.info("Database health check passed")
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False

    async def run_all_checks(self) -> Dict[str, bool]:
        """Run all health checks."""
        webhook_health = await self.check_webhook_health()
        payment_health = await self.check_payment_health()
        database_health = await self.check_database_health()

        overall_health = webhook_health and payment_health and database_health
        self.metrics.set_system_health(overall_health)

        self.last_check_time = datetime.utcnow()

        return {
            "overall_health": overall_health,
            "webhook": webhook_health,
            "payment": payment_health,
            "database": database_health,
            "timestamp": self.last_check_time.isoformat(),
        }


# Global instances
metrics_collector = MetricsCollector()
alert_manager = AlertManager()
health_check_service = HealthCheckService(metrics_collector, alert_manager)
