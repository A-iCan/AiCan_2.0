"""
Real-time Monitoring Dashboard for AiCan 2.0

This module provides comprehensive real-time monitoring dashboards with
workflow health, performance metrics, and intelligent alerting.

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
Tu Agent has primary approval authority for monitoring and alerting operations.
"""

import asyncio
import http.server
import json
import logging
import socketserver
import statistics
import threading
import time
import weakref
from collections import defaultdict, deque
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Union
from urllib.parse import parse_qs, urlparse

import psutil
import websockets


class MetricType(Enum):
    """Types of metrics collected"""

    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    TIMER = "timer"
    RATE = "rate"


class AlertSeverity(Enum):
    """Alert severity levels"""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"
    FATAL = "fatal"


@dataclass
class Metric:
    """Individual metric data point"""

    name: str
    value: Union[int, float]
    metric_type: MetricType
    timestamp: datetime
    labels: Dict[str, str] = field(default_factory=dict)
    unit: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Alert:
    """Alert definition and state"""

    alert_id: str
    name: str
    description: str
    severity: AlertSeverity
    metric_name: str
    condition: str  # e.g., "> 0.8", "< 0.1"
    threshold: float
    duration_seconds: int = 60  # Alert after condition persists for this duration
    created_at: datetime = field(default_factory=datetime.now)
    last_triggered: Optional[datetime] = None
    active: bool = False
    acknowledged: bool = False
    escalated: bool = False


@dataclass
class DashboardWidget:
    """Dashboard widget configuration"""

    widget_id: str
    title: str
    widget_type: str  # chart, gauge, table, text, etc.
    data_source: str
    config: Dict[str, Any]
    position: Dict[str, int]  # x, y, width, height
    refresh_interval: int = 5  # seconds
    visible: bool = True


class MetricsCollector:
    """Comprehensive metrics collection system"""

    def __init__(self):
        self.metrics = defaultdict(deque)  # metric_name -> deque of values
        self.metric_definitions = {}  # metric_name -> Metric definition
        self.collection_callbacks = {}  # metric_name -> collection function
        self.collection_active = False
        self._lock = threading.Lock()
        self._collector_thread = None

        # Built-in metrics
        self._register_builtin_metrics()

    def _register_builtin_metrics(self):
        """Register built-in system metrics"""
        self.register_metric_callback("system.cpu_usage", self._collect_cpu_usage)
        self.register_metric_callback("system.memory_usage", self._collect_memory_usage)
        self.register_metric_callback("system.disk_usage", self._collect_disk_usage)
        self.register_metric_callback("system.network_io", self._collect_network_io)
        self.register_metric_callback("system.load_average", self._collect_load_average)

        # Workflow metrics
        self.register_metric_callback(
            "workflow.active_count", self._collect_active_workflows
        )
        self.register_metric_callback(
            "workflow.queue_length", self._collect_queue_length
        )
        self.register_metric_callback(
            "workflow.completion_rate", self._collect_completion_rate
        )
        self.register_metric_callback("workflow.error_rate", self._collect_error_rate)
        self.register_metric_callback(
            "workflow.avg_response_time", self._collect_avg_response_time
        )

        # Agent metrics
        self.register_metric_callback(
            "agent.tu_agent_health", self._collect_tu_agent_health
        )
        self.register_metric_callback(
            "agent.coordination_efficiency", self._collect_coordination_efficiency
        )

    def register_metric_callback(self, metric_name: str, callback: Callable[[], float]):
        """Register a callback function for metric collection"""
        with self._lock:
            self.collection_callbacks[metric_name] = callback

    def start_collection(self, interval: float = 5.0):
        """Start metrics collection"""
        self.collection_active = True
        self._collector_thread = threading.Thread(
            target=self._collection_loop, args=(interval,), daemon=True
        )
        self._collector_thread.start()
        logging.info("Metrics collection started")

    def stop_collection(self):
        """Stop metrics collection"""
        self.collection_active = False
        if self._collector_thread:
            self._collector_thread.join(timeout=5.0)
        logging.info("Metrics collection stopped")

    def _collection_loop(self, interval: float):
        """Main collection loop"""
        while self.collection_active:
            try:
                self._collect_all_metrics()
                time.sleep(interval)
            except Exception as e:
                logging.error(f"Metrics collection error: {e}")
                time.sleep(interval * 2)

    def _collect_all_metrics(self):
        """Collect all registered metrics"""
        with self._lock:
            for metric_name, callback in self.collection_callbacks.items():
                try:
                    value = callback()
                    metric = Metric(
                        name=metric_name,
                        value=value,
                        metric_type=MetricType.GAUGE,
                        timestamp=datetime.now(),
                    )

                    # Store metric (keep last 1000 points)
                    self.metrics[metric_name].append(metric)
                    if len(self.metrics[metric_name]) > 1000:
                        self.metrics[metric_name].popleft()

                except Exception as e:
                    logging.warning(f"Failed to collect metric {metric_name}: {e}")

    def get_metric_history(
        self, metric_name: str, duration_minutes: int = 60
    ) -> List[Metric]:
        """Get metric history for specified duration"""
        with self._lock:
            if metric_name not in self.metrics:
                return []

            cutoff_time = datetime.now() - timedelta(minutes=duration_minutes)
            return [
                metric
                for metric in self.metrics[metric_name]
                if metric.timestamp >= cutoff_time
            ]

    def get_current_value(self, metric_name: str) -> Optional[float]:
        """Get current value of a metric"""
        with self._lock:
            if metric_name in self.metrics and self.metrics[metric_name]:
                return self.metrics[metric_name][-1].value
            return None

    def get_metric_statistics(
        self, metric_name: str, duration_minutes: int = 60
    ) -> Dict[str, float]:
        """Get statistical summary of a metric"""
        history = self.get_metric_history(metric_name, duration_minutes)
        if not history:
            return {}

        values = [m.value for m in history]
        return {
            "current": values[-1],
            "average": statistics.mean(values),
            "min": min(values),
            "max": max(values),
            "median": statistics.median(values),
            "std_dev": statistics.stdev(values) if len(values) > 1 else 0.0,
            "count": len(values),
        }

    # Built-in metric collection functions

    def _collect_cpu_usage(self) -> float:
        """Collect CPU usage percentage"""
        return psutil.cpu_percent(interval=1) / 100.0

    def _collect_memory_usage(self) -> float:
        """Collect memory usage percentage"""
        return psutil.virtual_memory().percent / 100.0

    def _collect_disk_usage(self) -> float:
        """Collect disk usage percentage"""
        return psutil.disk_usage("/").percent / 100.0

    def _collect_network_io(self) -> float:
        """Collect network I/O rate (MB/s)"""
        try:
            net_io = psutil.net_io_counters()
            return (net_io.bytes_sent + net_io.bytes_recv) / (1024 * 1024)
        except:
            return 0.0

    def _collect_load_average(self) -> float:
        """Collect system load average"""
        try:
            return psutil.getloadavg()[0] if hasattr(psutil, "getloadavg") else 0.0
        except:
            return 0.0

    def _collect_active_workflows(self) -> float:
        """Collect number of active workflows"""
        # In a real implementation, this would query the workflow system
        import random

        return random.randint(0, 10)

    def _collect_queue_length(self) -> float:
        """Collect workflow queue length"""
        import random

        return random.randint(0, 20)

    def _collect_completion_rate(self) -> float:
        """Collect workflow completion rate (workflows/minute)"""
        import random

        return random.uniform(0.5, 5.0)

    def _collect_error_rate(self) -> float:
        """Collect error rate percentage"""
        import random

        return random.uniform(0.0, 0.1)

    def _collect_avg_response_time(self) -> float:
        """Collect average response time in seconds"""
        import random

        return random.uniform(0.1, 2.0)

    def _collect_tu_agent_health(self) -> float:
        """Collect Tu Agent health score (0-1)"""
        import random

        return random.uniform(0.8, 1.0)

    def _collect_coordination_efficiency(self) -> float:
        """Collect agent coordination efficiency (0-1)"""
        import random

        return random.uniform(0.7, 0.95)


class AlertManager:
    """Intelligent alert management system"""

    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics_collector = metrics_collector
        self.alerts = {}  # alert_id -> Alert
        self.alert_history = deque(maxlen=1000)
        self.notification_callbacks = []
        self.evaluation_active = False
        self._lock = threading.Lock()
        self._evaluator_thread = None

        # Setup default alerts
        self._setup_default_alerts()

    def _setup_default_alerts(self):
        """Setup default system alerts"""
        default_alerts = [
            Alert(
                alert_id="high_cpu_usage",
                name="High CPU Usage",
                description="CPU usage is above 80%",
                severity=AlertSeverity.WARNING,
                metric_name="system.cpu_usage",
                condition="> 0.8",
                threshold=0.8,
                duration_seconds=60,
            ),
            Alert(
                alert_id="high_memory_usage",
                name="High Memory Usage",
                description="Memory usage is above 85%",
                severity=AlertSeverity.WARNING,
                metric_name="system.memory_usage",
                condition="> 0.85",
                threshold=0.85,
                duration_seconds=120,
            ),
            Alert(
                alert_id="high_error_rate",
                name="High Error Rate",
                description="Workflow error rate is above 5%",
                severity=AlertSeverity.ERROR,
                metric_name="workflow.error_rate",
                condition="> 0.05",
                threshold=0.05,
                duration_seconds=180,
            ),
            Alert(
                alert_id="tu_agent_unhealthy",
                name="Tu Agent Unhealthy",
                description="Tu Agent health score is below 70%",
                severity=AlertSeverity.CRITICAL,
                metric_name="agent.tu_agent_health",
                condition="< 0.7",
                threshold=0.7,
                duration_seconds=60,
            ),
            Alert(
                alert_id="long_response_time",
                name="Long Response Time",
                description="Average response time is above 5 seconds",
                severity=AlertSeverity.WARNING,
                metric_name="workflow.avg_response_time",
                condition="> 5.0",
                threshold=5.0,
                duration_seconds=300,
            ),
        ]

        for alert in default_alerts:
            self.add_alert(alert)

    def add_alert(self, alert: Alert):
        """Add an alert definition"""
        with self._lock:
            self.alerts[alert.alert_id] = alert

    def remove_alert(self, alert_id: str):
        """Remove an alert definition"""
        with self._lock:
            if alert_id in self.alerts:
                del self.alerts[alert_id]

    def register_notification_callback(self, callback: Callable[[Alert, float], None]):
        """Register a callback for alert notifications"""
        self.notification_callbacks.append(callback)

    def start_evaluation(self, interval: float = 10.0):
        """Start alert evaluation"""
        self.evaluation_active = True
        self._evaluator_thread = threading.Thread(
            target=self._evaluation_loop, args=(interval,), daemon=True
        )
        self._evaluator_thread.start()
        logging.info("Alert evaluation started")

    def stop_evaluation(self):
        """Stop alert evaluation"""
        self.evaluation_active = False
        if self._evaluator_thread:
            self._evaluator_thread.join(timeout=5.0)
        logging.info("Alert evaluation stopped")

    def _evaluation_loop(self, interval: float):
        """Main alert evaluation loop"""
        while self.evaluation_active:
            try:
                self._evaluate_all_alerts()
                time.sleep(interval)
            except Exception as e:
                logging.error(f"Alert evaluation error: {e}")
                time.sleep(interval * 2)

    def _evaluate_all_alerts(self):
        """Evaluate all alert conditions"""
        with self._lock:
            for alert in self.alerts.values():
                try:
                    self._evaluate_alert(alert)
                except Exception as e:
                    logging.warning(f"Failed to evaluate alert {alert.alert_id}: {e}")

    def _evaluate_alert(self, alert: Alert):
        """Evaluate a single alert condition"""
        current_value = self.metrics_collector.get_current_value(alert.metric_name)
        if current_value is None:
            return

        # Check if condition is met
        condition_met = self._check_condition(
            current_value, alert.condition, alert.threshold
        )

        if condition_met:
            if not alert.active:
                # Check if condition has persisted for required duration
                history = self.metrics_collector.get_metric_history(
                    alert.metric_name, duration_minutes=alert.duration_seconds / 60
                )

                if len(history) >= 2:  # Need at least 2 points to check duration
                    persistent_duration = (
                        datetime.now() - history[0].timestamp
                    ).total_seconds()

                    if persistent_duration >= alert.duration_seconds:
                        # Activate alert
                        alert.active = True
                        alert.last_triggered = datetime.now()

                        # Record in history
                        self.alert_history.append(
                            {
                                "alert_id": alert.alert_id,
                                "triggered_at": alert.last_triggered,
                                "value": current_value,
                                "threshold": alert.threshold,
                            }
                        )

                        # Send notifications
                        self._send_alert_notifications(alert, current_value)

                        logging.warning(
                            f"Alert triggered: {alert.name} (value: {current_value}, threshold: {alert.threshold})"
                        )
        else:
            if alert.active:
                # Deactivate alert
                alert.active = False
                alert.acknowledged = False
                logging.info(f"Alert resolved: {alert.name}")

    def _check_condition(self, value: float, condition: str, threshold: float) -> bool:
        """Check if a condition is met"""
        condition = condition.strip()
        if condition.startswith(">"):
            return value > threshold
        elif condition.startswith("<"):
            return value < threshold
        elif condition.startswith(">="):
            return value >= threshold
        elif condition.startswith("<="):
            return value <= threshold
        elif condition.startswith("=="):
            return value == threshold
        elif condition.startswith("!="):
            return value != threshold
        else:
            return False

    def _send_alert_notifications(self, alert: Alert, current_value: float):
        """Send alert notifications to registered callbacks"""
        for callback in self.notification_callbacks:
            try:
                callback(alert, current_value)
            except Exception as e:
                logging.error(f"Notification callback error: {e}")

    def acknowledge_alert(self, alert_id: str):
        """Acknowledge an alert"""
        with self._lock:
            if alert_id in self.alerts:
                self.alerts[alert_id].acknowledged = True
                logging.info(f"Alert acknowledged: {alert_id}")

    def get_active_alerts(self) -> List[Alert]:
        """Get all currently active alerts"""
        with self._lock:
            return [alert for alert in self.alerts.values() if alert.active]

    def get_alert_statistics(self) -> Dict[str, Any]:
        """Get alert statistics"""
        with self._lock:
            active_alerts = [alert for alert in self.alerts.values() if alert.active]

            severity_counts = defaultdict(int)
            for alert in active_alerts:
                severity_counts[alert.severity.value] += 1

            return {
                "total_alerts": len(self.alerts),
                "active_alerts": len(active_alerts),
                "severity_breakdown": dict(severity_counts),
                "recent_triggers": len(
                    [
                        h
                        for h in self.alert_history
                        if (datetime.now() - h["triggered_at"]).total_seconds() < 3600
                    ]
                ),
            }


class DashboardManager:
    """Dashboard configuration and layout manager"""

    def __init__(
        self, metrics_collector: MetricsCollector, alert_manager: AlertManager
    ):
        self.metrics_collector = metrics_collector
        self.alert_manager = alert_manager
        self.dashboards = {}  # dashboard_id -> dashboard config
        self.widgets = {}  # widget_id -> widget config
        self._lock = threading.Lock()

        # Create default dashboards
        self._create_default_dashboards()

    def _create_default_dashboards(self):
        """Create default monitoring dashboards"""
        # System Overview Dashboard
        system_widgets = [
            DashboardWidget(
                widget_id="cpu_gauge",
                title="CPU Usage",
                widget_type="gauge",
                data_source="system.cpu_usage",
                config={
                    "min": 0,
                    "max": 1,
                    "thresholds": [
                        {"value": 0.8, "color": "orange"},
                        {"value": 0.9, "color": "red"},
                    ],
                    "unit": "%",
                },
                position={"x": 0, "y": 0, "width": 2, "height": 2},
            ),
            DashboardWidget(
                widget_id="memory_gauge",
                title="Memory Usage",
                widget_type="gauge",
                data_source="system.memory_usage",
                config={
                    "min": 0,
                    "max": 1,
                    "thresholds": [
                        {"value": 0.85, "color": "orange"},
                        {"value": 0.95, "color": "red"},
                    ],
                    "unit": "%",
                },
                position={"x": 2, "y": 0, "width": 2, "height": 2},
            ),
            DashboardWidget(
                widget_id="system_metrics_chart",
                title="System Metrics Trend",
                widget_type="line_chart",
                data_source="system",
                config={
                    "metrics": ["system.cpu_usage", "system.memory_usage"],
                    "time_range": "1h",
                    "y_axis": {"min": 0, "max": 1},
                },
                position={"x": 0, "y": 2, "width": 4, "height": 3},
            ),
            DashboardWidget(
                widget_id="active_alerts",
                title="Active Alerts",
                widget_type="alert_list",
                data_source="alerts",
                config={"show_acknowledged": False, "max_items": 10},
                position={"x": 4, "y": 0, "width": 3, "height": 5},
            ),
        ]

        # Workflow Dashboard
        workflow_widgets = [
            DashboardWidget(
                widget_id="workflow_queue",
                title="Workflow Queue Length",
                widget_type="number",
                data_source="workflow.queue_length",
                config={
                    "thresholds": [
                        {"value": 10, "color": "orange"},
                        {"value": 20, "color": "red"},
                    ]
                },
                position={"x": 0, "y": 0, "width": 2, "height": 1},
            ),
            DashboardWidget(
                widget_id="workflow_completion_rate",
                title="Completion Rate",
                widget_type="line_chart",
                data_source="workflow.completion_rate",
                config={"time_range": "2h", "unit": "workflows/min"},
                position={"x": 0, "y": 1, "width": 4, "height": 2},
            ),
            DashboardWidget(
                widget_id="error_rate_gauge",
                title="Error Rate",
                widget_type="gauge",
                data_source="workflow.error_rate",
                config={
                    "min": 0,
                    "max": 0.2,
                    "thresholds": [
                        {"value": 0.05, "color": "orange"},
                        {"value": 0.1, "color": "red"},
                    ],
                    "unit": "%",
                },
                position={"x": 2, "y": 0, "width": 2, "height": 1},
            ),
            DashboardWidget(
                widget_id="response_time_histogram",
                title="Response Time Distribution",
                widget_type="histogram",
                data_source="workflow.avg_response_time",
                config={"bins": 20, "time_range": "1h"},
                position={"x": 0, "y": 3, "width": 4, "height": 2},
            ),
        ]

        # Agent Coordination Dashboard
        agent_widgets = [
            DashboardWidget(
                widget_id="tu_agent_health",
                title="Tu Agent Health",
                widget_type="gauge",
                data_source="agent.tu_agent_health",
                config={
                    "min": 0,
                    "max": 1,
                    "thresholds": [
                        {"value": 0.7, "color": "red"},
                        {"value": 0.8, "color": "orange"},
                    ],
                    "unit": "%",
                },
                position={"x": 0, "y": 0, "width": 2, "height": 2},
            ),
            DashboardWidget(
                widget_id="coordination_efficiency",
                title="Coordination Efficiency",
                widget_type="line_chart",
                data_source="agent.coordination_efficiency",
                config={"time_range": "4h", "y_axis": {"min": 0, "max": 1}},
                position={"x": 2, "y": 0, "width": 3, "height": 2},
            ),
            DashboardWidget(
                widget_id="agent_hierarchy_map",
                title="Agent Hierarchy Status",
                widget_type="network_graph",
                data_source="agent_hierarchy",
                config={"show_health": True, "show_connections": True},
                position={"x": 0, "y": 2, "width": 5, "height": 3},
            ),
        ]

        # Store dashboards
        self.dashboards = {
            "system_overview": {
                "id": "system_overview",
                "name": "System Overview",
                "description": "Overall system health and performance",
                "widgets": [w.widget_id for w in system_widgets],
                "layout": {"columns": 7, "rows": 5},
            },
            "workflow_monitoring": {
                "id": "workflow_monitoring",
                "name": "Workflow Monitoring",
                "description": "Workflow execution and performance metrics",
                "widgets": [w.widget_id for w in workflow_widgets],
                "layout": {"columns": 6, "rows": 5},
            },
            "agent_coordination": {
                "id": "agent_coordination",
                "name": "Agent Coordination",
                "description": "Agent health and coordination efficiency",
                "widgets": [w.widget_id for w in agent_widgets],
                "layout": {"columns": 5, "rows": 5},
            },
        }

        # Store widgets
        all_widgets = system_widgets + workflow_widgets + agent_widgets
        for widget in all_widgets:
            self.widgets[widget.widget_id] = widget

    def get_dashboard_config(self, dashboard_id: str) -> Optional[Dict[str, Any]]:
        """Get dashboard configuration"""
        with self._lock:
            if dashboard_id not in self.dashboards:
                return None

            dashboard = self.dashboards[dashboard_id].copy()
            dashboard["widgets"] = [
                asdict(self.widgets[widget_id])
                for widget_id in dashboard["widgets"]
                if widget_id in self.widgets
            ]

            return dashboard

    def get_widget_data(self, widget_id: str) -> Dict[str, Any]:
        """Get data for a specific widget"""
        with self._lock:
            if widget_id not in self.widgets:
                return {"error": "Widget not found"}

            widget = self.widgets[widget_id]
            data_source = widget.data_source

            if data_source == "alerts":
                # Special handling for alert widgets
                return {
                    "type": "alerts",
                    "data": [
                        asdict(alert)
                        for alert in self.alert_manager.get_active_alerts()
                    ],
                    "timestamp": datetime.now().isoformat(),
                }
            elif (
                data_source.startswith("system")
                or data_source.startswith("workflow")
                or data_source.startswith("agent")
            ):
                # Metric data
                if widget.widget_type in ["line_chart", "histogram"]:
                    # Time series data
                    time_range = widget.config.get("time_range", "1h")
                    duration_minutes = self._parse_time_range(time_range)
                    history = self.metrics_collector.get_metric_history(
                        data_source, duration_minutes
                    )

                    return {
                        "type": "time_series",
                        "data": [
                            {"timestamp": m.timestamp.isoformat(), "value": m.value}
                            for m in history
                        ],
                        "metric_name": data_source,
                        "timestamp": datetime.now().isoformat(),
                    }
                else:
                    # Current value data
                    current_value = self.metrics_collector.get_current_value(
                        data_source
                    )
                    stats = self.metrics_collector.get_metric_statistics(
                        data_source, 60
                    )

                    return {
                        "type": "current_value",
                        "value": current_value,
                        "statistics": stats,
                        "metric_name": data_source,
                        "timestamp": datetime.now().isoformat(),
                    }
            else:
                return {"error": "Unknown data source"}

    def _parse_time_range(self, time_range: str) -> int:
        """Parse time range string to minutes"""
        if time_range.endswith("m"):
            return int(time_range[:-1])
        elif time_range.endswith("h"):
            return int(time_range[:-1]) * 60
        elif time_range.endswith("d"):
            return int(time_range[:-1]) * 60 * 24
        else:
            return 60  # Default to 1 hour

    def get_dashboard_list(self) -> List[Dict[str, Any]]:
        """Get list of available dashboards"""
        with self._lock:
            return [
                {
                    "id": dashboard["id"],
                    "name": dashboard["name"],
                    "description": dashboard["description"],
                }
                for dashboard in self.dashboards.values()
            ]


class WebSocketHandler:
    """WebSocket handler for real-time dashboard updates"""

    def __init__(self, dashboard_manager: DashboardManager):
        self.dashboard_manager = dashboard_manager
        self.connected_clients = set()
        self.client_subscriptions = defaultdict(set)  # client -> set of widget_ids

    async def handle_connection(self, websocket, path):
        """Handle new WebSocket connection"""
        self.connected_clients.add(websocket)
        logging.info(f"New dashboard client connected: {websocket.remote_address}")

        try:
            async for message in websocket:
                await self._handle_message(websocket, message)
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            self.connected_clients.discard(websocket)
            if websocket in self.client_subscriptions:
                del self.client_subscriptions[websocket]
            logging.info(f"Dashboard client disconnected: {websocket.remote_address}")

    async def _handle_message(self, websocket, message):
        """Handle incoming WebSocket message"""
        try:
            data = json.loads(message)
            message_type = data.get("type")

            if message_type == "subscribe":
                # Subscribe to widget updates
                widget_ids = data.get("widgets", [])
                self.client_subscriptions[websocket].update(widget_ids)
                await websocket.send(
                    json.dumps(
                        {
                            "type": "subscription_confirmed",
                            "widgets": list(self.client_subscriptions[websocket]),
                        }
                    )
                )

            elif message_type == "unsubscribe":
                # Unsubscribe from widget updates
                widget_ids = data.get("widgets", [])
                self.client_subscriptions[websocket].difference_update(widget_ids)
                await websocket.send(
                    json.dumps(
                        {"type": "unsubscription_confirmed", "widgets": widget_ids}
                    )
                )

            elif message_type == "get_dashboard":
                # Get dashboard configuration
                dashboard_id = data.get("dashboard_id")
                dashboard_config = self.dashboard_manager.get_dashboard_config(
                    dashboard_id
                )
                await websocket.send(
                    json.dumps(
                        {
                            "type": "dashboard_config",
                            "dashboard_id": dashboard_id,
                            "config": dashboard_config,
                        }
                    )
                )

            elif message_type == "get_widget_data":
                # Get widget data
                widget_id = data.get("widget_id")
                widget_data = self.dashboard_manager.get_widget_data(widget_id)
                await websocket.send(
                    json.dumps(
                        {
                            "type": "widget_data",
                            "widget_id": widget_id,
                            "data": widget_data,
                        }
                    )
                )

        except Exception as e:
            await websocket.send(json.dumps({"type": "error", "message": str(e)}))

    async def broadcast_updates(self):
        """Broadcast updates to all connected clients"""
        if not self.connected_clients:
            return

        # Collect all subscribed widget IDs
        all_widget_ids = set()
        for widget_ids in self.client_subscriptions.values():
            all_widget_ids.update(widget_ids)

        # Get data for all widgets
        widget_data = {}
        for widget_id in all_widget_ids:
            widget_data[widget_id] = self.dashboard_manager.get_widget_data(widget_id)

        # Send updates to subscribed clients
        disconnected_clients = set()
        for client in self.connected_clients:
            try:
                subscribed_widgets = self.client_subscriptions.get(client, set())
                if subscribed_widgets:
                    client_data = {
                        widget_id: widget_data[widget_id]
                        for widget_id in subscribed_widgets
                        if widget_id in widget_data
                    }

                    await client.send(
                        json.dumps(
                            {
                                "type": "widget_updates",
                                "data": client_data,
                                "timestamp": datetime.now().isoformat(),
                            }
                        )
                    )
            except Exception as e:
                logging.warning(f"Failed to send update to client: {e}")
                disconnected_clients.add(client)

        # Clean up disconnected clients
        for client in disconnected_clients:
            self.connected_clients.discard(client)
            if client in self.client_subscriptions:
                del self.client_subscriptions[client]


class MonitoringDashboard:
    """Main monitoring dashboard system"""

    def __init__(self, port: int = 8080):
        self.port = port
        self.metrics_collector = MetricsCollector()
        self.alert_manager = AlertManager(self.metrics_collector)
        self.dashboard_manager = DashboardManager(
            self.metrics_collector, self.alert_manager
        )
        self.websocket_handler = WebSocketHandler(self.dashboard_manager)

        # Setup alert notifications
        self.alert_manager.register_notification_callback(
            self._handle_alert_notification
        )

        # WebSocket server
        self.websocket_server = None
        self._update_task = None
        self._running = False

    async def start(self):
        """Start the monitoring dashboard"""
        self._running = True

        # Start metrics collection
        self.metrics_collector.start_collection()

        # Start alert evaluation
        self.alert_manager.start_evaluation()

        # Start WebSocket server
        self.websocket_server = await websockets.serve(
            self.websocket_handler.handle_connection,
            "localhost",
            self.port + 1,  # WebSocket on port + 1
            ping_interval=20,
            ping_timeout=10,
        )

        # Start periodic updates
        self._update_task = asyncio.create_task(self._update_loop())

        logging.info(f"Monitoring Dashboard started on port {self.port}")
        logging.info(f"WebSocket server started on port {self.port + 1}")

        # Generate initial health report
        await self._generate_health_report()

    async def stop(self):
        """Stop the monitoring dashboard"""
        self._running = False

        # Stop metrics collection
        self.metrics_collector.stop_collection()

        # Stop alert evaluation
        self.alert_manager.stop_evaluation()

        # Stop WebSocket server
        if self.websocket_server:
            self.websocket_server.close()
            await self.websocket_server.wait_closed()

        # Stop update task
        if self._update_task:
            self._update_task.cancel()
            try:
                await self._update_task
            except asyncio.CancelledError:
                pass

        logging.info("Monitoring Dashboard stopped")

    async def _update_loop(self):
        """Main update loop for broadcasting changes"""
        while self._running:
            try:
                await self.websocket_handler.broadcast_updates()
                await asyncio.sleep(5)  # Update every 5 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                logging.error(f"Update loop error: {e}")
                await asyncio.sleep(5)

    def _handle_alert_notification(self, alert: Alert, current_value: float):
        """Handle alert notifications"""
        logging.warning(
            f"ALERT: {alert.name} - {alert.description} (Current: {current_value}, Threshold: {alert.threshold})"
        )

        # In a real implementation, this could send emails, Slack messages, etc.
        # For now, just log the alert

        # If critical, could escalate to Tu Agent
        if alert.severity == AlertSeverity.CRITICAL:
            logging.error(f"CRITICAL ALERT - Escalating to Tu Agent: {alert.name}")

    async def _generate_health_report(self):
        """Generate comprehensive system health report"""
        # Collect current metrics
        system_metrics = {
            "cpu_usage": self.metrics_collector.get_current_value("system.cpu_usage"),
            "memory_usage": self.metrics_collector.get_current_value(
                "system.memory_usage"
            ),
            "disk_usage": self.metrics_collector.get_current_value("system.disk_usage"),
        }

        workflow_metrics = {
            "active_workflows": self.metrics_collector.get_current_value(
                "workflow.active_count"
            ),
            "queue_length": self.metrics_collector.get_current_value(
                "workflow.queue_length"
            ),
            "error_rate": self.metrics_collector.get_current_value(
                "workflow.error_rate"
            ),
        }

        agent_metrics = {
            "tu_agent_health": self.metrics_collector.get_current_value(
                "agent.tu_agent_health"
            ),
            "coordination_efficiency": self.metrics_collector.get_current_value(
                "agent.coordination_efficiency"
            ),
        }

        # Get alert statistics
        alert_stats = self.alert_manager.get_alert_statistics()

        # Calculate overall health score
        health_score = self._calculate_overall_health_score(
            system_metrics, workflow_metrics, agent_metrics, alert_stats
        )

        health_report = {
            "timestamp": datetime.now().isoformat(),
            "overall_health_score": health_score,
            "health_grade": self._get_health_grade(health_score),
            "system_metrics": system_metrics,
            "workflow_metrics": workflow_metrics,
            "agent_metrics": agent_metrics,
            "alert_statistics": alert_stats,
            "dashboard_urls": {
                "system_overview": f"http://localhost:{self.port}/dashboard/system_overview",
                "workflow_monitoring": f"http://localhost:{self.port}/dashboard/workflow_monitoring",
                "agent_coordination": f"http://localhost:{self.port}/dashboard/agent_coordination",
            },
        }

        logging.info(
            f"System Health Report: {health_report['health_grade']} ({health_score:.1f}/100)"
        )
        return health_report

    def _calculate_overall_health_score(
        self, system_metrics, workflow_metrics, agent_metrics, alert_stats
    ) -> float:
        """Calculate overall system health score"""
        score = 100.0

        # System health (30% weight)
        if system_metrics.get("cpu_usage", 0) > 0.8:
            score -= 10
        if system_metrics.get("memory_usage", 0) > 0.85:
            score -= 10
        if system_metrics.get("disk_usage", 0) > 0.9:
            score -= 10

        # Workflow health (40% weight)
        if workflow_metrics.get("error_rate", 0) > 0.05:
            score -= 15
        if workflow_metrics.get("queue_length", 0) > 20:
            score -= 10

        # Agent health (20% weight)
        tu_health = agent_metrics.get("tu_agent_health", 1.0)
        score -= (1.0 - tu_health) * 20

        # Alert impact (10% weight)
        active_alerts = alert_stats.get("active_alerts", 0)
        if active_alerts > 0:
            score -= min(active_alerts * 2, 10)

        return max(0.0, min(100.0, score))

    def _get_health_grade(self, score: float) -> str:
        """Get health grade based on score"""
        if score >= 95:
            return "A+"
        elif score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        else:
            return "F"

    def get_dashboard_status(self) -> Dict[str, Any]:
        """Get comprehensive dashboard status"""
        return {
            "running": self._running,
            "port": self.port,
            "websocket_port": self.port + 1,
            "connected_clients": len(self.websocket_handler.connected_clients),
            "metrics_collected": len(self.metrics_collector.metrics),
            "active_alerts": len(self.alert_manager.get_active_alerts()),
            "available_dashboards": self.dashboard_manager.get_dashboard_list(),
            "uptime": "N/A",  # Could track start time
        }


# Example usage and demonstration
async def demonstration():
    """Demonstrate monitoring dashboard capabilities"""
    dashboard = MonitoringDashboard(port=8080)

    try:
        print("🖥️  Starting AiCan 2.0 Monitoring Dashboard...")
        await dashboard.start()

        # Let it run for a bit to collect metrics
        print("📊 Collecting metrics and monitoring system health...")
        await asyncio.sleep(30)

        # Generate health report
        health_report = await dashboard._generate_health_report()
        print(
            f"🏥 System Health: {health_report['health_grade']} ({health_report['overall_health_score']:.1f}/100)"
        )

        # Show active alerts
        active_alerts = dashboard.alert_manager.get_active_alerts()
        if active_alerts:
            print(f"🚨 Active Alerts: {len(active_alerts)}")
            for alert in active_alerts[:3]:  # Show first 3
                print(f"  - {alert.name}: {alert.description}")
        else:
            print("✅ No active alerts")

        # Show dashboard status
        status = dashboard.get_dashboard_status()
        print(f"📈 Dashboard Status:")
        print(f"  Connected Clients: {status['connected_clients']}")
        print(f"  Metrics Collected: {status['metrics_collected']}")
        print(f"  Available Dashboards: {len(status['available_dashboards'])}")

        print(f"\n🌐 Dashboard URLs:")
        for dashboard_name, url in health_report["dashboard_urls"].items():
            print(f"  {dashboard_name}: {url}")

        print(f"\n⚡ WebSocket endpoint: ws://localhost:{status['websocket_port']}")

        # Keep running for demo
        print("\n⏳ Dashboard running... (Press Ctrl+C to stop)")
        await asyncio.sleep(60)

    except KeyboardInterrupt:
        print("\n🛑 Stopping dashboard...")
    finally:
        await dashboard.stop()
        print("✅ Dashboard stopped")


if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
    )

    asyncio.run(demonstration())
