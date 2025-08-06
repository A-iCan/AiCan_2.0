#!/usr/bin/env python3
"""
Production Alerts and Notifications System for AiCan 2.0

Real-time monitoring with intelligent alerting, escalation, and notification channels.
"""

import asyncio
import json
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass
from enum import Enum
import logging
# Email imports for future implementation
# import smtplib
# from email.mime.text import MimeText
# from email.mime.multipart import MimeMultipart

class AlertSeverity(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"
    EMERGENCY = "emergency"

class AlertStatus(Enum):
    """Alert status tracking"""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    ESCALATED = "escalated"

class NotificationChannel(Enum):
    """Notification delivery channels"""
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    SMS = "sms"
    CONSOLE = "console"

@dataclass
class Alert:
    """Alert definition and tracking"""
    alert_id: str
    title: str
    description: str
    severity: AlertSeverity
    status: AlertStatus
    source_component: str
    metric_name: str
    metric_value: float
    threshold: float
    created_at: datetime
    updated_at: datetime
    acknowledged_at: Optional[datetime]
    resolved_at: Optional[datetime]
    acknowledged_by: Optional[str]
    escalation_level: int
    notification_channels: List[NotificationChannel]
    metadata: Dict[str, Any]

@dataclass
class NotificationRule:
    """Notification rule configuration"""
    rule_id: str
    name: str
    conditions: Dict[str, Any]
    channels: List[NotificationChannel]
    escalation_delay: int  # minutes
    max_escalation_level: int
    suppress_duration: int  # minutes
    enabled: bool

class ProductionAlertsSystem:
    """Comprehensive production alerting and notification system"""
    
    def __init__(self):
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: List[Alert] = []
        self.notification_rules: Dict[str, NotificationRule] = {}
        self.monitoring_active = False
        
        # Alert thresholds
        self.thresholds = {
            "cpu_usage": {"warning": 0.70, "critical": 0.85, "emergency": 0.95},
            "memory_usage": {"warning": 0.75, "critical": 0.90, "emergency": 0.98},
            "response_time": {"warning": 2.0, "critical": 5.0, "emergency": 10.0},
            "error_rate": {"warning": 0.05, "critical": 0.10, "emergency": 0.20},
            "success_rate": {"warning": 0.95, "critical": 0.90, "emergency": 0.80},
            "notion_api_errors": {"warning": 5, "critical": 10, "emergency": 20},
            "workflow_failures": {"warning": 3, "critical": 5, "emergency": 10},
            "disk_usage": {"warning": 0.80, "critical": 0.90, "emergency": 0.95},
            "queue_length": {"warning": 50, "critical": 100, "emergency": 200}
        }
        
        # Notification channels configuration
        self.notification_config = {
            "email": {
                "smtp_server": "smtp.gmail.com",
                "smtp_port": 587,
                "username": "alerts@aican.dev",
                "password": "app_password",
                "recipients": ["admin@company.com", "ops@company.com"]
            },
            "slack": {
                "webhook_url": "https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK",
                "channel": "#aican-alerts",
                "username": "AiCan AlertBot"
            },
            "webhook": {
                "url": "https://your-webhook-endpoint.com/alerts",
                "headers": {"Authorization": "Bearer YOUR_TOKEN"}
            }
        }
        
        # Load notification rules
        self._load_notification_rules()
        
        # Set up logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def _load_notification_rules(self):
        """Load predefined notification rules"""
        
        rules = [
            # Critical System Health Rule
            NotificationRule(
                rule_id="critical_system_health",
                name="Critical System Health Alerts",
                conditions={
                    "severity": [AlertSeverity.CRITICAL, AlertSeverity.EMERGENCY],
                    "components": ["system", "tu_agent", "workflow_engine"]
                },
                channels=[NotificationChannel.EMAIL, NotificationChannel.SLACK, NotificationChannel.SMS],
                escalation_delay=5,  # 5 minutes
                max_escalation_level=3,
                suppress_duration=30,  # 30 minutes
                enabled=True
            ),
            
            # Performance Degradation Rule
            NotificationRule(
                rule_id="performance_degradation",
                name="Performance Degradation Alerts",
                conditions={
                    "severity": [AlertSeverity.WARNING, AlertSeverity.ERROR],
                    "metrics": ["response_time", "cpu_usage", "memory_usage"]
                },
                channels=[NotificationChannel.SLACK, NotificationChannel.WEBHOOK],
                escalation_delay=15,  # 15 minutes
                max_escalation_level=2,
                suppress_duration=60,  # 60 minutes
                enabled=True
            ),
            
            # Notion API Issues Rule
            NotificationRule(
                rule_id="notion_api_issues",
                name="Notion API Integration Alerts",
                conditions={
                    "severity": [AlertSeverity.ERROR, AlertSeverity.CRITICAL],
                    "components": ["notion_api", "notion_sync"]
                },
                channels=[NotificationChannel.EMAIL, NotificationChannel.WEBHOOK],
                escalation_delay=10,  # 10 minutes
                max_escalation_level=2,
                suppress_duration=45,  # 45 minutes
                enabled=True
            ),
            
            # Workflow Failures Rule
            NotificationRule(
                rule_id="workflow_failures",
                name="Workflow Execution Failures",
                conditions={
                    "severity": [AlertSeverity.WARNING, AlertSeverity.ERROR],
                    "components": ["workflow_engine", "tu_agent"]
                },
                channels=[NotificationChannel.SLACK, NotificationChannel.CONSOLE],
                escalation_delay=20,  # 20 minutes
                max_escalation_level=1,
                suppress_duration=90,  # 90 minutes
                enabled=True
            ),
            
            # Security Alerts Rule
            NotificationRule(
                rule_id="security_alerts",
                name="Security and Compliance Alerts",
                conditions={
                    "severity": [AlertSeverity.ERROR, AlertSeverity.CRITICAL, AlertSeverity.EMERGENCY],
                    "components": ["security", "authentication", "authorization"]
                },
                channels=[NotificationChannel.EMAIL, NotificationChannel.SLACK, NotificationChannel.SMS],
                escalation_delay=2,  # 2 minutes - immediate for security
                max_escalation_level=3,
                suppress_duration=15,  # 15 minutes
                enabled=True
            )
        ]
        
        for rule in rules:
            self.notification_rules[rule.rule_id] = rule
    
    async def start_monitoring(self):
        """Start comprehensive production monitoring with alerting"""
        
        print("🚨 STARTING PRODUCTION ALERTS SYSTEM")
        print("=" * 50)
        print(f"⏰ Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📋 Alert Rules: {len(self.notification_rules)}")
        print(f"🔔 Notification Channels: {len(self.notification_config)}")
        print()
        
        self.monitoring_active = True
        
        # Start monitoring tasks
        tasks = [
            asyncio.create_task(self._system_metrics_monitor()),
            asyncio.create_task(self._workflow_health_monitor()),
            asyncio.create_task(self._notion_api_monitor()),
            asyncio.create_task(self._security_monitor()),
            asyncio.create_task(self._alert_processor()),
            asyncio.create_task(self._escalation_manager()),
            asyncio.create_task(self._notification_dispatcher())
        ]
        
        try:
            await asyncio.gather(*tasks)
        except Exception as e:
            self.logger.error(f"Monitoring error: {str(e)}")
        finally:
            self.monitoring_active = False
    
    async def _system_metrics_monitor(self):
        """Monitor system performance metrics"""
        
        while self.monitoring_active:
            try:
                # Simulate system metrics collection
                import random
                import psutil
                
                # Real system metrics
                cpu_usage = psutil.cpu_percent(interval=1) / 100.0
                memory = psutil.virtual_memory()
                memory_usage = memory.percent / 100.0
                
                # Simulated application metrics
                response_time = random.uniform(0.5, 3.0)
                error_rate = random.uniform(0.0, 0.15)
                success_rate = random.uniform(0.85, 1.0)
                
                # Check thresholds and create alerts
                await self._check_metric_threshold("cpu_usage", cpu_usage, "system")
                await self._check_metric_threshold("memory_usage", memory_usage, "system")
                await self._check_metric_threshold("response_time", response_time, "performance")
                await self._check_metric_threshold("error_rate", error_rate, "application")
                await self._check_metric_threshold("success_rate", success_rate, "application", invert=True)
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"System metrics monitor error: {str(e)}")
                await asyncio.sleep(60)
    
    async def _workflow_health_monitor(self):
        """Monitor workflow execution health"""
        
        while self.monitoring_active:
            try:
                # Simulate workflow health metrics
                import random
                
                workflow_failures = random.randint(0, 8)
                queue_length = random.randint(0, 150)
                
                # Check workflow-specific thresholds
                await self._check_metric_threshold("workflow_failures", workflow_failures, "workflow_engine")
                await self._check_metric_threshold("queue_length", queue_length, "workflow_engine")
                
                # Simulate individual workflow monitoring
                if random.random() < 0.1:  # 10% chance of workflow issue
                    await self._create_alert(
                        title="Workflow Execution Timeout",
                        description="Workflow execution exceeded timeout threshold",
                        severity=AlertSeverity.WARNING,
                        component="workflow_engine",
                        metric_name="execution_timeout",
                        metric_value=1,
                        threshold=0
                    )
                
                await asyncio.sleep(45)  # Check every 45 seconds
                
            except Exception as e:
                self.logger.error(f"Workflow health monitor error: {str(e)}")
                await asyncio.sleep(60)
    
    async def _notion_api_monitor(self):
        """Monitor Notion API integration health"""
        
        while self.monitoring_active:
            try:
                # Test Notion API connectivity
                import os
                
                notion_token = os.getenv("NOTION_API_TOKEN")
                if notion_token and notion_token != "demo_token":
                    try:
                        headers = {
                            "Authorization": f"Bearer {notion_token}",
                            "Notion-Version": "2022-06-28"
                        }
                        
                        response = requests.get(
                            "https://api.notion.com/v1/users/me",
                            headers=headers,
                            timeout=10
                        )
                        
                        if response.status_code != 200:
                            await self._create_alert(
                                title="Notion API Connectivity Issue",
                                description=f"Notion API returned status code {response.status_code}",
                                severity=AlertSeverity.ERROR,
                                component="notion_api",
                                metric_name="api_status_code",
                                metric_value=response.status_code,
                                threshold=200
                            )
                    
                    except requests.exceptions.RequestException as e:
                        await self._create_alert(
                            title="Notion API Connection Failed",
                            description=f"Failed to connect to Notion API: {str(e)}",
                            severity=AlertSeverity.CRITICAL,
                            component="notion_api",
                            metric_name="api_connectivity",
                            metric_value=0,
                            threshold=1
                        )
                
                # Simulate Notion-specific metrics
                import random
                notion_api_errors = random.randint(0, 15)
                await self._check_metric_threshold("notion_api_errors", notion_api_errors, "notion_api")
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                self.logger.error(f"Notion API monitor error: {str(e)}")
                await asyncio.sleep(120)
    
    async def _security_monitor(self):
        """Monitor security events and compliance"""
        
        while self.monitoring_active:
            try:
                # Simulate security monitoring
                import random
                
                # Check for security events
                if random.random() < 0.05:  # 5% chance of security event
                    security_events = [
                        ("Failed Authentication Attempts", AlertSeverity.WARNING),
                        ("Suspicious API Access", AlertSeverity.ERROR),
                        ("Credential Exposure Risk", AlertSeverity.CRITICAL),
                        ("Unauthorized Access Attempt", AlertSeverity.EMERGENCY)
                    ]
                    
                    event_title, severity = random.choice(security_events)
                    
                    await self._create_alert(
                        title=event_title,
                        description=f"Security event detected requiring immediate attention",
                        severity=severity,
                        component="security",
                        metric_name="security_event",
                        metric_value=1,
                        threshold=0
                    )
                
                await asyncio.sleep(120)  # Check every 2 minutes
                
            except Exception as e:
                self.logger.error(f"Security monitor error: {str(e)}")
                await asyncio.sleep(180)
    
    async def _check_metric_threshold(self, metric_name: str, value: float, 
                                    component: str, invert: bool = False):
        """Check if metric exceeds threshold and create alert if needed"""
        
        if metric_name not in self.thresholds:
            return
        
        thresholds = self.thresholds[metric_name]
        severity = None
        threshold_value = 0
        
        # Determine severity based on threshold
        if invert:  # For metrics where lower is worse (e.g., success_rate)
            if value < thresholds.get("emergency", 0):
                severity = AlertSeverity.EMERGENCY
                threshold_value = thresholds["emergency"]
            elif value < thresholds.get("critical", 0):
                severity = AlertSeverity.CRITICAL
                threshold_value = thresholds["critical"]
            elif value < thresholds.get("warning", 0):
                severity = AlertSeverity.WARNING
                threshold_value = thresholds["warning"]
        else:  # For metrics where higher is worse (e.g., cpu_usage)
            if value > thresholds.get("emergency", 1):
                severity = AlertSeverity.EMERGENCY
                threshold_value = thresholds["emergency"]
            elif value > thresholds.get("critical", 1):
                severity = AlertSeverity.CRITICAL
                threshold_value = thresholds["critical"]
            elif value > thresholds.get("warning", 1):
                severity = AlertSeverity.WARNING
                threshold_value = thresholds["warning"]
        
        # Create alert if threshold exceeded
        if severity:
            await self._create_alert(
                title=f"{metric_name.replace('_', ' ').title()} Threshold Exceeded",
                description=f"{metric_name} is {value:.2f}, exceeding {severity.value} threshold of {threshold_value:.2f}",
                severity=severity,
                component=component,
                metric_name=metric_name,
                metric_value=value,
                threshold=threshold_value
            )
    
    async def _create_alert(self, title: str, description: str, severity: AlertSeverity,
                          component: str, metric_name: str, metric_value: float, threshold: float):
        """Create a new alert"""
        
        alert_id = f"{component}_{metric_name}_{int(datetime.now().timestamp())}"
        
        # Check if similar alert already exists (suppress duplicates)
        similar_alert_key = f"{component}_{metric_name}_{severity.value}"
        
        # Check suppression
        for existing_alert in self.active_alerts.values():
            if (existing_alert.source_component == component and 
                existing_alert.metric_name == metric_name and
                existing_alert.severity == severity and
                existing_alert.status == AlertStatus.ACTIVE):
                
                # Update existing alert instead of creating duplicate
                existing_alert.updated_at = datetime.now()
                existing_alert.metric_value = metric_value
                return
        
        # Create new alert
        alert = Alert(
            alert_id=alert_id,
            title=title,
            description=description,
            severity=severity,
            status=AlertStatus.ACTIVE,
            source_component=component,
            metric_name=metric_name,
            metric_value=metric_value,
            threshold=threshold,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            acknowledged_at=None,
            resolved_at=None,
            acknowledged_by=None,
            escalation_level=0,
            notification_channels=[],
            metadata={}
        )
        
        self.active_alerts[alert_id] = alert
        
        # Log alert creation
        print(f"🚨 ALERT CREATED: {severity.value.upper()} - {title}")
        print(f"   📍 Component: {component}")
        print(f"   📊 Metric: {metric_name} = {metric_value:.2f} (threshold: {threshold:.2f})")
        print(f"   🕒 Time: {alert.created_at.strftime('%H:%M:%S')}")
    
    async def _alert_processor(self):
        """Process active alerts and apply notification rules"""
        
        while self.monitoring_active:
            try:
                for alert in list(self.active_alerts.values()):
                    if alert.status == AlertStatus.ACTIVE:
                        # Find matching notification rules
                        matching_rules = self._find_matching_rules(alert)
                        
                        for rule in matching_rules:
                            if rule.enabled:
                                # Add notification channels
                                for channel in rule.channels:
                                    if channel not in alert.notification_channels:
                                        alert.notification_channels.append(channel)
                                
                                # Queue for notification
                                await self._queue_notification(alert, rule)
                
                await asyncio.sleep(10)  # Process every 10 seconds
                
            except Exception as e:
                self.logger.error(f"Alert processor error: {str(e)}")
                await asyncio.sleep(30)
    
    async def _escalation_manager(self):
        """Manage alert escalation based on rules"""
        
        while self.monitoring_active:
            try:
                current_time = datetime.now()
                
                for alert in list(self.active_alerts.values()):
                    if alert.status == AlertStatus.ACTIVE:
                        # Check if escalation is needed
                        time_since_created = (current_time - alert.created_at).total_seconds() / 60
                        
                        # Find applicable escalation rules
                        matching_rules = self._find_matching_rules(alert)
                        
                        for rule in matching_rules:
                            escalation_delay = rule.escalation_delay * (alert.escalation_level + 1)
                            
                            if (time_since_created >= escalation_delay and 
                                alert.escalation_level < rule.max_escalation_level):
                                
                                # Escalate alert
                                alert.escalation_level += 1
                                alert.updated_at = current_time
                                
                                print(f"🔺 ALERT ESCALATED: {alert.title}")
                                print(f"   📈 Escalation Level: {alert.escalation_level}")
                                print(f"   ⏰ Time since created: {time_since_created:.1f} minutes")
                                
                                # Queue escalation notification
                                await self._queue_escalation_notification(alert, rule)
                
                await asyncio.sleep(60)  # Check escalation every minute
                
            except Exception as e:
                self.logger.error(f"Escalation manager error: {str(e)}")
                await asyncio.sleep(120)
    
    async def _notification_dispatcher(self):
        """Dispatch notifications through various channels"""
        
        while self.monitoring_active:
            try:
                # This would typically process a notification queue
                # For now, we'll demonstrate the notification methods
                await asyncio.sleep(30)
                
            except Exception as e:
                self.logger.error(f"Notification dispatcher error: {str(e)}")
                await asyncio.sleep(60)
    
    def _find_matching_rules(self, alert: Alert) -> List[NotificationRule]:
        """Find notification rules that match the alert"""
        
        matching_rules = []
        
        for rule in self.notification_rules.values():
            if not rule.enabled:
                continue
            
            # Check severity condition
            if "severity" in rule.conditions:
                if alert.severity not in rule.conditions["severity"]:
                    continue
            
            # Check component condition
            if "components" in rule.conditions:
                if alert.source_component not in rule.conditions["components"]:
                    continue
            
            # Check metric condition
            if "metrics" in rule.conditions:
                if alert.metric_name not in rule.conditions["metrics"]:
                    continue
            
            matching_rules.append(rule)
        
        return matching_rules
    
    async def _queue_notification(self, alert: Alert, rule: NotificationRule):
        """Queue notification for delivery"""
        
        for channel in rule.channels:
            try:
                if channel == NotificationChannel.EMAIL:
                    await self._send_email_notification(alert)
                elif channel == NotificationChannel.SLACK:
                    await self._send_slack_notification(alert)
                elif channel == NotificationChannel.WEBHOOK:
                    await self._send_webhook_notification(alert)
                elif channel == NotificationChannel.CONSOLE:
                    await self._send_console_notification(alert)
                # SMS would require additional service integration
                
            except Exception as e:
                self.logger.error(f"Notification delivery failed for {channel.value}: {str(e)}")
    
    async def _queue_escalation_notification(self, alert: Alert, rule: NotificationRule):
        """Queue escalation notification"""
        
        escalation_alert = Alert(
            alert_id=f"{alert.alert_id}_escalation_{alert.escalation_level}",
            title=f"ESCALATED: {alert.title}",
            description=f"Alert has been escalated to level {alert.escalation_level}. Original: {alert.description}",
            severity=alert.severity,
            status=AlertStatus.ESCALATED,
            source_component=alert.source_component,
            metric_name=alert.metric_name,
            metric_value=alert.metric_value,
            threshold=alert.threshold,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            acknowledged_at=None,
            resolved_at=None,
            acknowledged_by=None,
            escalation_level=alert.escalation_level,
            notification_channels=rule.channels,
            metadata={"original_alert_id": alert.alert_id}
        )
        
        await self._queue_notification(escalation_alert, rule)
    
    # Notification Channel Implementations
    
    async def _send_email_notification(self, alert: Alert):
        """Send email notification"""
        print(f"📧 EMAIL ALERT: {alert.severity.value.upper()} - {alert.title}")
        print(f"   📝 {alert.description}")
        print(f"   📊 {alert.metric_name}: {alert.metric_value} (threshold: {alert.threshold})")
        
        # In production, implement actual email sending
        # msg = MimeMultipart()
        # msg['From'] = self.notification_config['email']['username']
        # msg['To'] = ', '.join(self.notification_config['email']['recipients'])
        # msg['Subject'] = f"AiCan Alert: {alert.title}"
        # ... implement SMTP sending
    
    async def _send_slack_notification(self, alert: Alert):
        """Send Slack notification"""
        print(f"💬 SLACK ALERT: {alert.severity.value.upper()} - {alert.title}")
        
        # Slack message format
        slack_message = {
            "channel": self.notification_config["slack"]["channel"],
            "username": self.notification_config["slack"]["username"],
            "text": f"🚨 *{alert.severity.value.upper()}*: {alert.title}",
            "attachments": [
                {
                    "color": self._get_severity_color(alert.severity),
                    "fields": [
                        {"title": "Component", "value": alert.source_component, "short": True},
                        {"title": "Metric", "value": f"{alert.metric_name}: {alert.metric_value}", "short": True},
                        {"title": "Threshold", "value": str(alert.threshold), "short": True},
                        {"title": "Time", "value": alert.created_at.strftime("%Y-%m-%d %H:%M:%S"), "short": True}
                    ]
                }
            ]
        }
        
        # In production, send to actual Slack webhook
        # requests.post(self.notification_config['slack']['webhook_url'], json=slack_message)
    
    async def _send_webhook_notification(self, alert: Alert):
        """Send webhook notification"""
        print(f"🔗 WEBHOOK ALERT: {alert.severity.value.upper()} - {alert.title}")
        
        webhook_payload = {
            "alert_id": alert.alert_id,
            "title": alert.title,
            "description": alert.description,
            "severity": alert.severity.value,
            "component": alert.source_component,
            "metric": {
                "name": alert.metric_name,
                "value": alert.metric_value,
                "threshold": alert.threshold
            },
            "timestamp": alert.created_at.isoformat(),
            "escalation_level": alert.escalation_level
        }
        
        # In production, send to actual webhook endpoint
        # requests.post(
        #     self.notification_config['webhook']['url'], 
        #     json=webhook_payload,
        #     headers=self.notification_config['webhook']['headers']
        # )
    
    async def _send_console_notification(self, alert: Alert):
        """Send console notification"""
        severity_icon = {
            AlertSeverity.INFO: "ℹ️",
            AlertSeverity.WARNING: "⚠️",
            AlertSeverity.ERROR: "❌",
            AlertSeverity.CRITICAL: "🚨",
            AlertSeverity.EMERGENCY: "🆘"
        }.get(alert.severity, "📢")
        
        print(f"{severity_icon} CONSOLE ALERT: {alert.title}")
        print(f"   📍 Component: {alert.source_component}")
        print(f"   📊 {alert.metric_name}: {alert.metric_value} (threshold: {alert.threshold})")
        print(f"   📝 {alert.description}")
        print(f"   🕒 {alert.created_at.strftime('%H:%M:%S')}")
    
    def _get_severity_color(self, severity: AlertSeverity) -> str:
        """Get color code for severity level"""
        colors = {
            AlertSeverity.INFO: "good",
            AlertSeverity.WARNING: "warning",
            AlertSeverity.ERROR: "danger",
            AlertSeverity.CRITICAL: "danger",
            AlertSeverity.EMERGENCY: "danger"
        }
        return colors.get(severity, "good")
    
    async def acknowledge_alert(self, alert_id: str, acknowledged_by: str):
        """Acknowledge an alert"""
        if alert_id in self.active_alerts:
            alert = self.active_alerts[alert_id]
            alert.status = AlertStatus.ACKNOWLEDGED
            alert.acknowledged_at = datetime.now()
            alert.acknowledged_by = acknowledged_by
            
            print(f"✅ ALERT ACKNOWLEDGED: {alert.title}")
            print(f"   👤 Acknowledged by: {acknowledged_by}")
    
    async def resolve_alert(self, alert_id: str):
        """Resolve an alert"""
        if alert_id in self.active_alerts:
            alert = self.active_alerts[alert_id]
            alert.status = AlertStatus.RESOLVED
            alert.resolved_at = datetime.now()
            
            # Move to history
            self.alert_history.append(alert)
            del self.active_alerts[alert_id]
            
            print(f"✅ ALERT RESOLVED: {alert.title}")
    
    async def generate_alerts_report(self) -> Dict[str, Any]:
        """Generate comprehensive alerts report"""
        
        total_alerts = len(self.alert_history) + len(self.active_alerts)
        active_count = len(self.active_alerts)
        resolved_count = len(self.alert_history)
        
        # Severity distribution
        severity_distribution = {}
        for severity in AlertSeverity:
            severity_distribution[severity.value] = len([
                a for a in list(self.active_alerts.values()) + self.alert_history 
                if a.severity == severity
            ])
        
        # Component distribution
        component_distribution = {}
        for alert in list(self.active_alerts.values()) + self.alert_history:
            component = alert.source_component
            if component not in component_distribution:
                component_distribution[component] = 0
            component_distribution[component] += 1
        
        # Calculate MTTR (Mean Time to Resolution)
        resolved_alerts = [a for a in self.alert_history if a.resolved_at]
        if resolved_alerts:
            resolution_times = [(a.resolved_at - a.created_at).total_seconds() / 60 
                              for a in resolved_alerts]
            mttr = sum(resolution_times) / len(resolution_times)
        else:
            mttr = 0.0
        
        report = {
            "alerts_summary": {
                "total_alerts": total_alerts,
                "active_alerts": active_count,
                "resolved_alerts": resolved_count,
                "resolution_rate": resolved_count / total_alerts if total_alerts > 0 else 1.0,
                "mttr_minutes": mttr
            },
            "severity_distribution": severity_distribution,
            "component_distribution": component_distribution,
            "notification_rules": {
                "total_rules": len(self.notification_rules),
                "enabled_rules": len([r for r in self.notification_rules.values() if r.enabled])
            },
            "active_alerts_details": [
                {
                    "id": alert.alert_id,
                    "title": alert.title,
                    "severity": alert.severity.value,
                    "component": alert.source_component,
                    "created_at": alert.created_at.isoformat(),
                    "escalation_level": alert.escalation_level
                }
                for alert in self.active_alerts.values()
            ],
            "recommendations": self._generate_alert_recommendations()
        }
        
        return report
    
    def _generate_alert_recommendations(self) -> List[str]:
        """Generate alerting system recommendations"""
        
        recommendations = []
        
        # Check for too many active alerts
        if len(self.active_alerts) > 10:
            recommendations.append("High number of active alerts - review and resolve or adjust thresholds")
        
        # Check for escalated alerts
        escalated_alerts = [a for a in self.active_alerts.values() if a.escalation_level > 0]
        if escalated_alerts:
            recommendations.append(f"{len(escalated_alerts)} alerts have escalated - immediate attention required")
        
        # Check for emergency alerts
        emergency_alerts = [a for a in self.active_alerts.values() if a.severity == AlertSeverity.EMERGENCY]
        if emergency_alerts:
            recommendations.append(f"{len(emergency_alerts)} emergency alerts active - critical system issues")
        
        if not recommendations:
            recommendations.append("Alert system operating normally")
        
        return recommendations

async def main():
    """Main alerts system demonstration"""
    
    alerts_system = ProductionAlertsSystem()
    
    print("🚨 PRODUCTION ALERTS SYSTEM")
    print("=" * 40)
    
    # Show loaded notification rules
    print(f"\n📋 Loaded {len(alerts_system.notification_rules)} notification rules:")
    for rule in alerts_system.notification_rules.values():
        print(f"  • {rule.name} ({len(rule.channels)} channels)")
    
    # Run monitoring for demo period
    try:
        await asyncio.wait_for(alerts_system.start_monitoring(), timeout=45)
    except asyncio.TimeoutError:
        print("\n⏰ Monitoring demo completed")
    
    # Generate alerts report
    print("\n📊 GENERATING ALERTS REPORT")
    print("=" * 40)
    
    report = await alerts_system.generate_alerts_report()
    
    print(f"🎯 Total Alerts: {report['alerts_summary']['total_alerts']}")
    print(f"🚨 Active Alerts: {report['alerts_summary']['active_alerts']}")
    print(f"✅ Resolution Rate: {report['alerts_summary']['resolution_rate']:.1%}")
    print(f"⏱️ MTTR: {report['alerts_summary']['mttr_minutes']:.1f} minutes")
    
    # Show active alerts
    if report['active_alerts_details']:
        print(f"\n🚨 Active Alerts:")
        for alert in report['active_alerts_details']:
            print(f"  • {alert['severity'].upper()}: {alert['title']} ({alert['component']})")
    
    # Save detailed report
    with open("/Users/nguythe/AiCan_2.0/alerts_report.json", "w") as f:
        json.dump(report, f, indent=2, default=str)
    
    print("📄 Detailed report saved: alerts_report.json")
    
    return True

if __name__ == "__main__":
    asyncio.run(main())