"""
Production Alerting System for AiCan 2.0

This module provides comprehensive production-ready alerting with escalation
policies, intelligent notification routing, and Tu Agent integration.

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
Tu Agent has primary approval authority for alerting configuration and escalation.
"""

import asyncio
import json
import logging
import smtplib
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

import requests

# Handle Python 3.13 changes to email imports
try:
    from email.mime.multipart import MIMEMultipart as MimeMultipart
    from email.mime.text import MIMEText as MimeText
except ImportError:
    from email.mime.text import MimeText
    from email.mime.multipart import MimeMultipart

import hashlib
import re
import threading
from abc import ABC, abstractmethod
from collections import defaultdict, deque


class AlertSeverity(Enum):
    """Alert severity levels"""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"
    FATAL = "fatal"


class AlertStatus(Enum):
    """Alert status"""

    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    ESCALATED = "escalated"
    SUPPRESSED = "suppressed"


class NotificationChannel(Enum):
    """Notification channels"""

    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    SMS = "sms"
    PAGERDUTY = "pagerduty"
    TU_AGENT = "tu_agent"
    LOG = "log"


@dataclass
class AlertRule:
    """Alert rule definition"""

    rule_id: str
    name: str
    description: str
    condition: str  # e.g., "cpu_usage > 0.8"
    severity: AlertSeverity
    tags: List[str] = field(default_factory=list)
    enabled: bool = True
    duration_seconds: int = 300  # Alert after condition persists
    cooldown_seconds: int = 3600  # Minimum time between same alerts
    evaluation_interval: int = 60  # How often to evaluate
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EscalationPolicy:
    """Escalation policy definition"""

    policy_id: str
    name: str
    description: str
    escalation_steps: List[Dict[str, Any]]  # Each step has delay and channels
    repeat_interval: int = 3600  # Repeat escalation after this time
    max_escalations: int = 5
    tu_agent_escalation: bool = True
    user_escalation_threshold: AlertSeverity = AlertSeverity.CRITICAL


@dataclass
class Alert:
    """Alert instance"""

    alert_id: str
    rule_id: str
    title: str
    description: str
    severity: AlertSeverity
    status: AlertStatus
    triggered_at: datetime
    resolved_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    escalated_at: Optional[datetime] = None
    current_value: Optional[float] = None
    threshold_value: Optional[float] = None
    tags: List[str] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    escalation_level: int = 0
    notification_count: int = 0


@dataclass
class NotificationConfig:
    """Notification configuration"""

    channel: NotificationChannel
    config: Dict[str, Any]
    enabled: bool = True
    severity_filter: List[AlertSeverity] = field(default_factory=list)
    tag_filter: List[str] = field(default_factory=list)


class NotificationChannel_ABC(ABC):
    """Abstract base class for notification channels"""

    @abstractmethod
    async def send_notification(self, alert: Alert, config: Dict[str, Any]) -> bool:
        """Send notification for an alert"""
        pass

    @abstractmethod
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate channel configuration"""
        pass


class EmailNotificationChannel(NotificationChannel_ABC):
    """Email notification channel"""

    async def send_notification(self, alert: Alert, config: Dict[str, Any]) -> bool:
        """Send email notification"""
        try:
            smtp_server = config.get("smtp_server", "localhost")
            smtp_port = config.get("smtp_port", 587)
            username = config.get("username")
            password = config.get("password")
            from_email = config.get("from_email", "alerts@aican.ai")
            to_emails = config.get("to_emails", [])

            if not to_emails:
                return False

            # Create message
            msg = MimeMultipart()
            msg["From"] = from_email
            msg["To"] = ", ".join(to_emails)
            msg["Subject"] = f"[{alert.severity.value.upper()}] {alert.title}"

            # Create email body
            body = f"""
AiCan 2.0 Alert Notification

Alert: {alert.title}
Severity: {alert.severity.value.upper()}
Description: {alert.description}
Triggered: {alert.triggered_at.isoformat()}
Status: {alert.status.value}

"""
            if alert.current_value is not None:
                body += f"Current Value: {alert.current_value}\
"
            if alert.threshold_value is not None:
                body += f"Threshold: {alert.threshold_value}\
"

            if alert.context:
                body += "\
Context:\
"
                for key, value in alert.context.items():
                    body += f"  {key}: {value}\
"

            body += f"\
Alert ID: {alert.alert_id}\
"
            body += f"Rule ID: {alert.rule_id}\
"

            msg.attach(MimeText(body, "plain"))

            # Send email
            if username and password:
                server = smtplib.SMTP(smtp_server, smtp_port)
                server.starttls()
                server.login(username, password)
                server.send_message(msg)
                server.quit()
            else:
                # No auth required
                server = smtplib.SMTP(smtp_server, smtp_port)
                server.send_message(msg)
                server.quit()

            return True

        except Exception as e:
            logging.error(f"Failed to send email notification: {e}")
            return False

    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate email configuration"""
        required_fields = ["smtp_server", "to_emails"]
        return all(field in config for field in required_fields)


class SlackNotificationChannel(NotificationChannel_ABC):
    """Slack notification channel"""

    async def send_notification(self, alert: Alert, config: Dict[str, Any]) -> bool:
        """Send Slack notification"""
        try:
            webhook_url = config.get("webhook_url")
            channel = config.get("channel", "#alerts")
            username = config.get("username", "AiCan Alerts")

            if not webhook_url:
                return False

            # Create Slack message
            color = self._get_severity_color(alert.severity)

            payload = {
                "channel": channel,
                "username": username,
                "icon_emoji": ":warning:",
                "attachments": [
                    {
                        "color": color,
                        "title": f"[{alert.severity.value.upper()}] {alert.title}",
                        "text": alert.description,
                        "fields": [
                            {
                                "title": "Severity",
                                "value": alert.severity.value.upper(),
                                "short": True,
                            },
                            {
                                "title": "Status",
                                "value": alert.status.value,
                                "short": True,
                            },
                            {
                                "title": "Triggered",
                                "value": alert.triggered_at.strftime(
                                    "%Y-%m-%d %H:%M:%S"
                                ),
                                "short": True,
                            },
                            {
                                "title": "Alert ID",
                                "value": alert.alert_id,
                                "short": True,
                            },
                        ],
                        "footer": "AiCan 2.0 Monitoring",
                        "ts": int(alert.triggered_at.timestamp()),
                    }
                ],
            }

            if alert.current_value is not None:
                payload["attachments"][0]["fields"].append(
                    {
                        "title": "Current Value",
                        "value": str(alert.current_value),
                        "short": True,
                    }
                )

            # Send webhook
            response = requests.post(webhook_url, json=payload, timeout=10)
            return response.status_code == 200

        except Exception as e:
            logging.error(f"Failed to send Slack notification: {e}")
            return False

    def _get_severity_color(self, severity: AlertSeverity) -> str:
        """Get color for severity level"""
        colors = {
            AlertSeverity.INFO: "#36a64f",  # Green
            AlertSeverity.WARNING: "#ffaa00",  # Orange
            AlertSeverity.ERROR: "#ff0000",  # Red
            AlertSeverity.CRITICAL: "#aa0000",  # Dark Red
            AlertSeverity.FATAL: "#000000",  # Black
        }
        return colors.get(severity, "#808080")

    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate Slack configuration"""
        return "webhook_url" in config


class WebhookNotificationChannel(NotificationChannel_ABC):
    """Generic webhook notification channel"""

    async def send_notification(self, alert: Alert, config: Dict[str, Any]) -> bool:
        """Send webhook notification"""
        try:
            url = config.get("url")
            method = config.get("method", "POST")
            headers = config.get("headers", {"Content-Type": "application/json"})
            auth = config.get("auth")

            if not url:
                return False

            # Create payload
            payload = {
                "alert_id": alert.alert_id,
                "rule_id": alert.rule_id,
                "title": alert.title,
                "description": alert.description,
                "severity": alert.severity.value,
                "status": alert.status.value,
                "triggered_at": alert.triggered_at.isoformat(),
                "current_value": alert.current_value,
                "threshold_value": alert.threshold_value,
                "tags": alert.tags,
                "context": alert.context,
            }

            # Send request
            if method.upper() == "POST":
                response = requests.post(
                    url, json=payload, headers=headers, auth=auth, timeout=10
                )
            elif method.upper() == "PUT":
                response = requests.put(
                    url, json=payload, headers=headers, auth=auth, timeout=10
                )
            else:
                return False

            return response.status_code in [200, 201, 202]

        except Exception as e:
            logging.error(f"Failed to send webhook notification: {e}")
            return False

    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate webhook configuration"""
        return "url" in config


class TuAgentNotificationChannel(NotificationChannel_ABC):
    """Tu Agent notification channel for escalation"""

    async def send_notification(self, alert: Alert, config: Dict[str, Any]) -> bool:
        """Send notification to Tu Agent"""
        try:
            # In a real implementation, this would integrate with Tu Agent's API
            logging.info(f"🤖 Escalating to Tu Agent: {alert.title}")
            logging.info(f"   Severity: {alert.severity.value}")
            logging.info(f"   Description: {alert.description}")

            # Simulate Tu Agent processing
            await asyncio.sleep(1)

            # Tu Agent would analyze and potentially take action
            if alert.severity in [AlertSeverity.CRITICAL, AlertSeverity.FATAL]:
                logging.warning("🚨 Tu Agent recommends immediate attention")

                # Could trigger automated remediation
                if alert.rule_id.startswith("system."):
                    logging.info("🔧 Tu Agent initiated system health check")

            return True

        except Exception as e:
            logging.error(f"Failed to notify Tu Agent: {e}")
            return False

    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate Tu Agent configuration"""
        return True  # Always valid for Tu Agent


class AlertEvaluator:
    """Evaluates alert rules against metrics"""

    def __init__(self):
        self.active_alerts = {}  # rule_id -> Alert
        self.alert_history = deque(maxlen=10000)
        self.rule_states = {}  # rule_id -> state info
        self._lock = threading.Lock()

    def evaluate_rule(
        self, rule: AlertRule, current_metrics: Dict[str, float]
    ) -> Optional[Alert]:
        """Evaluate a single alert rule"""
        try:
            # Parse and evaluate condition
            condition_result, current_value = self._evaluate_condition(
                rule.condition, current_metrics
            )

            with self._lock:
                rule_state = self.rule_states.get(
                    rule.rule_id,
                    {
                        "condition_start_time": None,
                        "last_triggered": None,
                        "escalation_count": 0,
                    },
                )

                now = datetime.now()

                if condition_result:
                    # Condition is true
                    if rule_state["condition_start_time"] is None:
                        # First time condition is true
                        rule_state["condition_start_time"] = now
                        self.rule_states[rule.rule_id] = rule_state
                        return None  # Don't alert yet

                    # Check if condition has persisted long enough
                    duration = (
                        now - rule_state["condition_start_time"]
                    ).total_seconds()
                    if duration >= rule.duration_seconds:
                        # Check cooldown period
                        if (
                            rule_state["last_triggered"] is None
                            or (now - rule_state["last_triggered"]).total_seconds()
                            >= rule.cooldown_seconds
                        ):
                            # Create new alert
                            alert = self._create_alert(rule, current_value)

                            # Update rule state
                            rule_state["last_triggered"] = now
                            rule_state[
                                "condition_start_time"
                            ] = None  # Reset for next occurrence
                            self.rule_states[rule.rule_id] = rule_state

                            # Store active alert
                            self.active_alerts[rule.rule_id] = alert
                            self.alert_history.append(alert)

                            return alert
                else:
                    # Condition is false
                    if rule_state["condition_start_time"] is not None:
                        # Reset condition start time
                        rule_state["condition_start_time"] = None
                        self.rule_states[rule.rule_id] = rule_state

                    # Check if we should resolve an active alert
                    if rule.rule_id in self.active_alerts:
                        alert = self.active_alerts[rule.rule_id]
                        if alert.status == AlertStatus.ACTIVE:
                            alert.status = AlertStatus.RESOLVED
                            alert.resolved_at = now
                            del self.active_alerts[rule.rule_id]
                            return alert  # Return resolved alert for notification

                return None

        except Exception as e:
            logging.error(f"Error evaluating rule {rule.rule_id}: {e}")
            return None

    def _evaluate_condition(
        self, condition: str, metrics: Dict[str, float]
    ) -> Tuple[bool, Optional[float]]:
        """Evaluate alert condition"""
        # Simple condition parser
        # Format: "metric_name operator threshold"
        # Example: "cpu_usage > 0.8"

        condition = condition.strip()

        # Find operator
        operators = [">=", "<=", "!=", "==", ">", "<"]
        operator = None
        metric_name = None
        threshold = None

        for op in operators:
            if op in condition:
                parts = condition.split(op)
                if len(parts) == 2:
                    metric_name = parts[0].strip()
                    threshold = float(parts[1].strip())
                    operator = op
                    break

        if not operator or metric_name not in metrics:
            return False, None

        current_value = metrics[metric_name]

        # Evaluate condition
        if operator == ">":
            result = current_value > threshold
        elif operator == ">=":
            result = current_value >= threshold
        elif operator == "<":
            result = current_value < threshold
        elif operator == "<=":
            result = current_value <= threshold
        elif operator == "==":
            result = current_value == threshold
        elif operator == "!=":
            result = current_value != threshold
        else:
            result = False

        return result, current_value

    def _create_alert(self, rule: AlertRule, current_value: Optional[float]) -> Alert:
        """Create new alert instance"""
        alert_id = hashlib.sha256(f"{rule.rule_id}_{time.time()}".encode()).hexdigest()[
            :16
        ]

        # Extract threshold from condition for display
        threshold_value = None
        try:
            # Simple extraction - assumes format "metric operator threshold"
            condition_parts = rule.condition.strip().split()
            if len(condition_parts) >= 3:
                threshold_value = float(condition_parts[-1])
        except:
            pass

        return Alert(
            alert_id=alert_id,
            rule_id=rule.rule_id,
            title=rule.name,
            description=rule.description,
            severity=rule.severity,
            status=AlertStatus.ACTIVE,
            triggered_at=datetime.now(),
            current_value=current_value,
            threshold_value=threshold_value,
            tags=rule.tags.copy(),
            context={"rule_condition": rule.condition},
        )

    def acknowledge_alert(self, alert_id: str, acknowledged_by: str) -> bool:
        """Acknowledge an alert"""
        with self._lock:
            for alert in self.active_alerts.values():
                if alert.alert_id == alert_id:
                    alert.status = AlertStatus.ACKNOWLEDGED
                    alert.acknowledged_at = datetime.now()
                    alert.acknowledged_by = acknowledged_by
                    return True
            return False

    def get_active_alerts(self) -> List[Alert]:
        """Get all active alerts"""
        with self._lock:
            return [
                alert
                for alert in self.active_alerts.values()
                if alert.status in [AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED]
            ]


class ProductionAlertingSystem:
    """Main production alerting system"""

    def __init__(self):
        self.alert_rules = {}  # rule_id -> AlertRule
        self.escalation_policies = {}  # policy_id -> EscalationPolicy
        self.notification_configs = {}  # channel_name -> NotificationConfig
        self.evaluator = AlertEvaluator()

        # Notification channels
        self.notification_channels = {
            NotificationChannel.EMAIL: EmailNotificationChannel(),
            NotificationChannel.SLACK: SlackNotificationChannel(),
            NotificationChannel.WEBHOOK: WebhookNotificationChannel(),
            NotificationChannel.TU_AGENT: TuAgentNotificationChannel(),
            NotificationChannel.LOG: self._log_notification_channel(),
        }

        # Evaluation state
        self.evaluation_active = False
        self._evaluator_thread = None
        self._lock = threading.Lock()

        # Setup default configuration
        self._setup_default_configuration()

    def _setup_default_configuration(self):
        """Setup default alerting configuration"""
        # Default alert rules
        default_rules = [
            AlertRule(
                rule_id="system.high_cpu",
                name="High CPU Usage",
                description="System CPU usage is above 85%",
                condition="cpu_usage > 0.85",
                severity=AlertSeverity.WARNING,
                duration_seconds=300,
                cooldown_seconds=1800,
                tags=["system", "performance"],
            ),
            AlertRule(
                rule_id="system.critical_cpu",
                name="Critical CPU Usage",
                description="System CPU usage is above 95%",
                condition="cpu_usage > 0.95",
                severity=AlertSeverity.CRITICAL,
                duration_seconds=120,
                cooldown_seconds=900,
                tags=["system", "critical"],
            ),
            AlertRule(
                rule_id="system.high_memory",
                name="High Memory Usage",
                description="System memory usage is above 90%",
                condition="memory_usage > 0.90",
                severity=AlertSeverity.WARNING,
                duration_seconds=300,
                cooldown_seconds=1800,
                tags=["system", "memory"],
            ),
            AlertRule(
                rule_id="workflow.high_error_rate",
                name="High Workflow Error Rate",
                description="Workflow error rate is above 10%",
                condition="error_rate > 0.10",
                severity=AlertSeverity.ERROR,
                duration_seconds=180,
                cooldown_seconds=1200,
                tags=["workflow", "reliability"],
            ),
            AlertRule(
                rule_id="agent.tu_agent_unhealthy",
                name="Tu Agent Unhealthy",
                description="Tu Agent health score is below 70%",
                condition="tu_agent_health < 0.70",
                severity=AlertSeverity.CRITICAL,
                duration_seconds=60,
                cooldown_seconds=600,
                tags=["agent", "tu_agent", "critical"],
            ),
        ]

        for rule in default_rules:
            self.alert_rules[rule.rule_id] = rule

        # Default escalation policy
        default_escalation = EscalationPolicy(
            policy_id="default",
            name="Default Escalation Policy",
            description="Standard escalation for all alerts",
            escalation_steps=[
                {"delay_seconds": 0, "channels": ["log", "slack"]},
                {"delay_seconds": 300, "channels": ["email", "tu_agent"]},
                {"delay_seconds": 900, "channels": ["webhook", "tu_agent"]},
                {
                    "delay_seconds": 1800,
                    "channels": ["email", "tu_agent"],
                    "escalate_to_user": True,
                },
            ],
            tu_agent_escalation=True,
            user_escalation_threshold=AlertSeverity.CRITICAL,
        )

        self.escalation_policies["default"] = default_escalation

        # Default notification configurations
        self.notification_configs["log"] = NotificationConfig(
            channel=NotificationChannel.LOG, config={}, enabled=True
        )

        self.notification_configs["tu_agent"] = NotificationConfig(
            channel=NotificationChannel.TU_AGENT,
            config={},
            enabled=True,
            severity_filter=[
                AlertSeverity.ERROR,
                AlertSeverity.CRITICAL,
                AlertSeverity.FATAL,
            ],
        )

    def add_alert_rule(self, rule: AlertRule):
        """Add an alert rule"""
        with self._lock:
            self.alert_rules[rule.rule_id] = rule

    def add_escalation_policy(self, policy: EscalationPolicy):
        """Add an escalation policy"""
        with self._lock:
            self.escalation_policies[policy.policy_id] = policy

    def add_notification_config(self, name: str, config: NotificationConfig):
        """Add a notification configuration"""
        with self._lock:
            self.notification_configs[name] = config

    def start_monitoring(self, evaluation_interval: int = 60):
        """Start alert monitoring"""
        self.evaluation_active = True
        self._evaluator_thread = threading.Thread(
            target=self._evaluation_loop, args=(evaluation_interval,), daemon=True
        )
        self._evaluator_thread.start()
        logging.info("Production alerting system started")

    def stop_monitoring(self):
        """Stop alert monitoring"""
        self.evaluation_active = False
        if self._evaluator_thread:
            self._evaluator_thread.join(timeout=5.0)
        logging.info("Production alerting system stopped")

    def _evaluation_loop(self, interval: int):
        """Main alert evaluation loop"""
        while self.evaluation_active:
            try:
                # Get current metrics (in real implementation, this would come from metrics collector)
                current_metrics = self._get_current_metrics()

                # Evaluate all rules
                with self._lock:
                    for rule in self.alert_rules.values():
                        if rule.enabled:
                            alert = self.evaluator.evaluate_rule(rule, current_metrics)
                            if alert:
                                asyncio.run(self._handle_alert(alert))

                time.sleep(interval)

            except Exception as e:
                logging.error(f"Alert evaluation error: {e}")
                time.sleep(interval)

    def _get_current_metrics(self) -> Dict[str, float]:
        """Get current system metrics"""
        # Simulate metrics - in real implementation, this would integrate with metrics collector
        import random

        return {
            "cpu_usage": random.uniform(0.3, 0.9),
            "memory_usage": random.uniform(0.4, 0.95),
            "disk_usage": random.uniform(0.2, 0.8),
            "error_rate": random.uniform(0.0, 0.15),
            "response_time": random.uniform(0.1, 3.0),
            "tu_agent_health": random.uniform(0.6, 1.0),
        }

    async def _handle_alert(self, alert: Alert):
        """Handle a new or resolved alert"""
        try:
            logging.info(f"Handling alert: {alert.title} ({alert.status.value})")

            # Get escalation policy
            escalation_policy = self.escalation_policies.get(
                "default"
            )  # Could be rule-specific

            if alert.status == AlertStatus.ACTIVE:
                # New alert - start escalation
                await self._start_escalation(alert, escalation_policy)
            elif alert.status == AlertStatus.RESOLVED:
                # Resolved alert - send resolution notification
                await self._send_resolution_notification(alert)

        except Exception as e:
            logging.error(f"Error handling alert {alert.alert_id}: {e}")

    async def _start_escalation(self, alert: Alert, policy: EscalationPolicy):
        """Start alert escalation process"""
        if not policy:
            # Send to default channels
            await self._send_notifications(alert, ["log"])
            return

        # Execute escalation steps
        for step_index, step in enumerate(policy.escalation_steps):
            if alert.escalation_level > step_index:
                continue  # Already escalated past this step

            # Wait for delay
            delay = step.get("delay_seconds", 0)
            if delay > 0:
                await asyncio.sleep(delay)

            # Check if alert was resolved or acknowledged
            current_alert = self.evaluator.active_alerts.get(alert.rule_id)
            if not current_alert or current_alert.status in [
                AlertStatus.RESOLVED,
                AlertStatus.ACKNOWLEDGED,
            ]:
                break

            # Send notifications
            channels = step.get("channels", [])
            await self._send_notifications(alert, channels)

            # Update escalation level
            alert.escalation_level = step_index + 1
            alert.notification_count += len(channels)

            # Check if we should escalate to user
            if step.get("escalate_to_user", False) and alert.severity.value in [
                "critical",
                "fatal",
            ]:
                logging.critical(f"🚨 ESCALATING TO USER: {alert.title}")
                logging.critical(f"   Alert requires immediate user attention")
                logging.critical(f"   Alert ID: {alert.alert_id}")
                alert.status = AlertStatus.ESCALATED
                alert.escalated_at = datetime.now()
                break

            # Tu Agent escalation
            if policy.tu_agent_escalation and "tu_agent" in channels:
                logging.warning(f"🤖 Tu Agent engaged for alert: {alert.title}")

    async def _send_notifications(self, alert: Alert, channel_names: List[str]):
        """Send notifications to specified channels"""
        tasks = []

        for channel_name in channel_names:
            if channel_name in self.notification_configs:
                config = self.notification_configs[channel_name]

                # Check if notification should be sent
                if not self._should_send_notification(alert, config):
                    continue

                # Create notification task
                channel = self.notification_channels.get(config.channel)
                if channel:
                    task = asyncio.create_task(
                        channel.send_notification(alert, config.config)
                    )
                    tasks.append((channel_name, task))

        # Execute notifications in parallel
        if tasks:
            for channel_name, task in tasks:
                try:
                    success = await task
                    if success:
                        logging.info(f"Notification sent via {channel_name}")
                    else:
                        logging.warning(
                            f"Failed to send notification via {channel_name}"
                        )
                except Exception as e:
                    logging.error(f"Error sending notification via {channel_name}: {e}")

    def _should_send_notification(
        self, alert: Alert, config: NotificationConfig
    ) -> bool:
        """Check if notification should be sent based on filters"""
        if not config.enabled:
            return False

        # Check severity filter
        if config.severity_filter and alert.severity not in config.severity_filter:
            return False

        # Check tag filter
        if config.tag_filter:
            if not any(tag in alert.tags for tag in config.tag_filter):
                return False

        return True

    async def _send_resolution_notification(self, alert: Alert):
        """Send notification when alert is resolved"""
        # Send to same channels that received the original alert
        await self._send_notifications(alert, ["log", "slack"])

    def _log_notification_channel(self):
        """Create log notification channel"""

        class LogChannel(NotificationChannel_ABC):
            async def send_notification(
                self, alert: Alert, config: Dict[str, Any]
            ) -> bool:
                level = (
                    logging.WARNING
                    if alert.severity in [AlertSeverity.WARNING, AlertSeverity.ERROR]
                    else logging.CRITICAL
                )
                logging.log(
                    level,
                    f"ALERT [{alert.severity.value.upper()}]: {alert.title} - {alert.description}",
                )
                return True

            def validate_config(self, config: Dict[str, Any]) -> bool:
                return True

        return LogChannel()

    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive alerting system status"""
        active_alerts = self.evaluator.get_active_alerts()

        severity_counts = defaultdict(int)
        for alert in active_alerts:
            severity_counts[alert.severity.value] += 1

        return {
            "monitoring_active": self.evaluation_active,
            "total_rules": len(self.alert_rules),
            "enabled_rules": sum(
                1 for rule in self.alert_rules.values() if rule.enabled
            ),
            "active_alerts": len(active_alerts),
            "severity_breakdown": dict(severity_counts),
            "escalation_policies": len(self.escalation_policies),
            "notification_channels": len(self.notification_configs),
            "recent_alerts": len(
                [
                    a
                    for a in self.evaluator.alert_history
                    if (datetime.now() - a.triggered_at).total_seconds() < 3600
                ]
            ),
        }


# Example usage and demonstration
async def demonstration():
    """Demonstrate production alerting system"""
    print("\ud83d\udea8 AiCan 2.0 Production Alerting System Demo")
    print("=" * 50)

    # Initialize alerting system
    alerting = ProductionAlertingSystem()

    # Add custom notification config (example)
    slack_config = NotificationConfig(
        channel=NotificationChannel.SLACK,
        config={
            "webhook_url": "https://hooks.slack.com/services/YOUR/WEBHOOK/URL",
            "channel": "#aican-alerts",
            "username": "AiCan Monitor",
        },
        enabled=True,
        severity_filter=[
            AlertSeverity.WARNING,
            AlertSeverity.ERROR,
            AlertSeverity.CRITICAL,
        ],
    )
    alerting.add_notification_config("slack", slack_config)

    # Start monitoring
    print("\ud83d\udd0d Starting alert monitoring...")
    alerting.start_monitoring(evaluation_interval=10)  # Check every 10 seconds for demo

    try:
        # Let it run and detect alerts
        print("\u23f1\ufe0f Monitoring for alerts... (30 seconds)")
        await asyncio.sleep(30)

        # Get system status
        status = alerting.get_system_status()
        print(
            f"\
\ud83d\udcca System Status:"
        )
        print(f"  Active Alerts: {status['active_alerts']}")
        print(f"  Total Rules: {status['total_rules']}")
        print(f"  Enabled Rules: {status['enabled_rules']}")
        print(f"  Recent Alerts (1h): {status['recent_alerts']}")

        if status["severity_breakdown"]:
            print(f"  Severity Breakdown:")
            for severity, count in status["severity_breakdown"].items():
                print(f"    {severity}: {count}")

        # Show active alerts
        active_alerts = alerting.evaluator.get_active_alerts()
        if active_alerts:
            print(
                f"\
\ud83d\udea8 Active Alerts:"
            )
            for alert in active_alerts[:5]:  # Show first 5
                print(f"  - [{alert.severity.value.upper()}] {alert.title}")
                print(f"    Status: {alert.status.value}")
                print(f"    Triggered: {alert.triggered_at.strftime('%H:%M:%S')}")
                if alert.current_value is not None:
                    print(f"    Current Value: {alert.current_value:.3f}")
        else:
            print(
                "\
\u2705 No active alerts"
            )

        print(
            f"\
\ud83d\udd14 Notification Channels: {status['notification_channels']}"
        )
        print(f"\ud83d\udcc8 Escalation Policies: {status['escalation_policies']}")

    except KeyboardInterrupt:
        print(
            "\
\ud83d\udeab Stopping monitoring..."
        )
    finally:
        alerting.stop_monitoring()
        print("\u2705 Alerting system stopped")

    return status


if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
    )

    asyncio.run(demonstration())
