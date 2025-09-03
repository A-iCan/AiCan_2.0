#!/usr/bin/env python3
"""
AMNU Enterprise Monitoring Dashboard

Advanced real-time monitoring dashboard with interactive visualizations,
alerts, and comprehensive system insights.
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
import sqlite3
from dataclasses import dataclass, asdict
import uuid
from aiohttp import web, WSMsgType
import aiohttp_jinja2
import jinja2
import socketio
import plotly.graph_objects as go
import plotly.express as px
from plotly.utils import PlotlyJSONEncoder
import pandas as pd
import numpy as np


@dataclass
class DashboardMetric:
    """Dashboard metric definition"""

    id: str
    name: str
    description: str
    value: float
    unit: str
    threshold_warning: Optional[float]
    threshold_critical: Optional[float]
    trend: str  # up, down, stable
    timestamp: datetime

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AlertRule:
    """Alert rule configuration"""

    id: str
    name: str
    metric: str
    condition: str  # gt, lt, eq
    threshold: float
    severity: str  # info, warning, critical
    enabled: bool
    created_at: datetime


class AmmuEnterpriseDashboard:
    """
    AMNU Enterprise Monitoring Dashboard

    Provides comprehensive real-time monitoring capabilities:
    1. Interactive real-time visualizations
    2. System health and performance metrics
    3. Workflow execution monitoring
    4. Resource utilization tracking
    5. Alert management and notifications
    6. Historical trend analysis
    7. Custom dashboard creation
    8. Multi-tenant views
    """

    def __init__(
        self, host: str = "localhost", port: int = 8090, data_dir: str = "data/amnu"
    ):
        self.host = host
        self.port = port
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # Dashboard components
        self.metrics_store: Dict[str, DashboardMetric] = {}
        self.alert_rules: Dict[str, AlertRule] = {}
        self.active_alerts: List[Dict[str, Any]] = []

        # Real-time data
        self.realtime_data = {
            "system_metrics": [],
            "workflow_metrics": [],
            "resource_metrics": [],
            "performance_metrics": [],
        }

        # Database for historical data
        self.db_path = self.data_dir / "dashboard.db"
        self._initialize_database()

        # Web server
        self.app = None
        self.socketio_server = None

        # Dashboard configuration
        self.dashboard_config = {
            "refresh_interval": 5,  # seconds
            "data_retention_days": 30,
            "max_datapoints": 1000,
            "themes": ["light", "dark"],
            "current_theme": "dark",
        }

        # Visualization cache
        self.visualization_cache = {}
        self.cache_ttl = 30  # seconds

        self.logger = logging.getLogger(__name__)

    def _initialize_database(self):
        """Initialize dashboard database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Metrics history table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS metrics_history (
                    id TEXT PRIMARY KEY,
                    metric_name TEXT NOT NULL,
                    value REAL NOT NULL,
                    unit TEXT,
                    threshold_warning REAL,
                    threshold_critical REAL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    source TEXT
                )
            """
            )

            # Alerts table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS alerts (
                    id TEXT PRIMARY KEY,
                    rule_id TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    message TEXT NOT NULL,
                    acknowledged BOOLEAN DEFAULT FALSE,
                    resolved BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    acknowledged_at TIMESTAMP,
                    resolved_at TIMESTAMP
                )
            """
            )

            # Dashboard configurations table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS dashboard_configs (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    config_data TEXT NOT NULL,
                    user_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            conn.commit()

    async def initialize(self) -> Dict[str, Any]:
        """Initialize enterprise dashboard"""
        self.logger.info("Initializing AMNU Enterprise Dashboard...")

        try:
            # Create web application
            self.app = web.Application()

            # Setup Jinja2 templates
            template_dir = self.data_dir / "templates"
            template_dir.mkdir(exist_ok=True)
            self._create_dashboard_templates(template_dir)

            aiohttp_jinja2.setup(
                self.app, loader=jinja2.FileSystemLoader(str(template_dir))
            )

            # Setup routes
            self._setup_routes()

            # Setup Socket.IO for real-time updates
            self.socketio_server = socketio.AsyncServer(cors_allowed_origins="*")
            self.socketio_server.attach(self.app)
            self._setup_socketio_handlers()

            # Initialize default metrics and alerts
            await self._initialize_default_metrics()
            await self._initialize_default_alerts()

            # Start background tasks
            await self._start_background_tasks()

            # Start web server
            runner = web.AppRunner(self.app)
            await runner.setup()
            site = web.TCPSite(runner, self.host, self.port)
            await site.start()

            self.logger.info(
                f"Enterprise Dashboard started on http://{self.host}:{self.port}"
            )

            return {
                "status": "initialized",
                "dashboard_url": f"http://{self.host}:{self.port}",
                "features": [
                    "real_time_monitoring",
                    "interactive_visualizations",
                    "alert_management",
                    "historical_analysis",
                    "custom_dashboards",
                    "multi_tenant_support",
                ],
                "endpoints": {
                    "dashboard": "/",
                    "api": "/api",
                    "metrics": "/api/metrics",
                    "alerts": "/api/alerts",
                    "socketio": "/socket.io",
                },
            }

        except Exception as e:
            self.logger.error(f"Dashboard initialization failed: {e}")
            raise

    def _setup_routes(self):
        """Setup web routes"""
        # Dashboard pages
        self.app.router.add_get("/", self._handle_dashboard)
        self.app.router.add_get("/dashboard", self._handle_dashboard)
        self.app.router.add_get("/alerts", self._handle_alerts_page)
        self.app.router.add_get("/metrics", self._handle_metrics_page)
        self.app.router.add_get("/workflows", self._handle_workflows_page)

        # API endpoints
        self.app.router.add_get("/api/status", self._handle_api_status)
        self.app.router.add_get("/api/metrics", self._handle_api_metrics)
        self.app.router.add_post("/api/metrics", self._handle_api_post_metrics)
        self.app.router.add_get("/api/alerts", self._handle_api_alerts)
        self.app.router.add_post(
            "/api/alerts/acknowledge", self._handle_api_acknowledge_alert
        )
        self.app.router.add_get(
            "/api/visualizations/{chart_type}", self._handle_api_visualization
        )
        self.app.router.add_get(
            "/api/historical/{metric_name}", self._handle_api_historical
        )

        # Static files
        static_dir = self.data_dir / "static"
        static_dir.mkdir(exist_ok=True)
        self._create_static_files(static_dir)
        self.app.router.add_static("/static/", path=str(static_dir), name="static")

    def _setup_socketio_handlers(self):
        """Setup Socket.IO event handlers"""

        @self.socketio_server.event
        async def connect(sid, environ):
            self.logger.info(f"Dashboard client {sid} connected")
            await self.socketio_server.emit(
                "dashboard_connected",
                {
                    "client_id": sid,
                    "server_time": datetime.now().isoformat(),
                    "refresh_interval": self.dashboard_config["refresh_interval"],
                },
                room=sid,
            )

        @self.socketio_server.event
        async def disconnect(sid):
            self.logger.info(f"Dashboard client {sid} disconnected")

        @self.socketio_server.event
        async def request_metrics(sid, data):
            metrics_data = await self._get_realtime_metrics()
            await self.socketio_server.emit("metrics_update", metrics_data, room=sid)

        @self.socketio_server.event
        async def request_visualization(sid, data):
            chart_type = data.get("chart_type", "overview")
            visualization = await self._generate_visualization(chart_type)
            await self.socketio_server.emit(
                "visualization_update",
                {"chart_type": chart_type, "visualization": visualization},
                room=sid,
            )

        @self.socketio_server.event
        async def acknowledge_alert(sid, data):
            alert_id = data.get("alert_id")
            if alert_id:
                await self._acknowledge_alert(alert_id)
                await self.socketio_server.emit(
                    "alert_acknowledged", {"alert_id": alert_id}, room=sid
                )

    async def _initialize_default_metrics(self):
        """Initialize default system metrics"""
        default_metrics = [
            DashboardMetric(
                id="system_cpu",
                name="CPU Usage",
                description="System CPU utilization percentage",
                value=0.0,
                unit="%",
                threshold_warning=70.0,
                threshold_critical=90.0,
                trend="stable",
                timestamp=datetime.now(),
            ),
            DashboardMetric(
                id="system_memory",
                name="Memory Usage",
                description="System memory utilization percentage",
                value=0.0,
                unit="%",
                threshold_warning=80.0,
                threshold_critical=95.0,
                trend="stable",
                timestamp=datetime.now(),
            ),
            DashboardMetric(
                id="active_workflows",
                name="Active Workflows",
                description="Number of currently executing workflows",
                value=0.0,
                unit="count",
                threshold_warning=50.0,
                threshold_critical=100.0,
                trend="stable",
                timestamp=datetime.now(),
            ),
            DashboardMetric(
                id="workflow_success_rate",
                name="Workflow Success Rate",
                description="Percentage of successfully completed workflows",
                value=100.0,
                unit="%",
                threshold_warning=95.0,
                threshold_critical=90.0,
                trend="stable",
                timestamp=datetime.now(),
            ),
            DashboardMetric(
                id="response_time",
                name="Average Response Time",
                description="Average workflow execution response time",
                value=0.0,
                unit="ms",
                threshold_warning=1000.0,
                threshold_critical=5000.0,
                trend="stable",
                timestamp=datetime.now(),
            ),
        ]

        for metric in default_metrics:
            self.metrics_store[metric.id] = metric

    async def _initialize_default_alerts(self):
        """Initialize default alert rules"""
        default_alerts = [
            AlertRule(
                id="high_cpu_alert",
                name="High CPU Usage Alert",
                metric="system_cpu",
                condition="gt",
                threshold=80.0,
                severity="warning",
                enabled=True,
                created_at=datetime.now(),
            ),
            AlertRule(
                id="critical_memory_alert",
                name="Critical Memory Usage Alert",
                metric="system_memory",
                condition="gt",
                threshold=90.0,
                severity="critical",
                enabled=True,
                created_at=datetime.now(),
            ),
            AlertRule(
                id="workflow_failure_alert",
                name="Workflow Success Rate Alert",
                metric="workflow_success_rate",
                condition="lt",
                threshold=95.0,
                severity="warning",
                enabled=True,
                created_at=datetime.now(),
            ),
        ]

        for alert in default_alerts:
            self.alert_rules[alert.id] = alert

    async def _start_background_tasks(self):
        """Start background monitoring tasks"""
        # Metrics collection task
        asyncio.create_task(self._collect_system_metrics())

        # Real-time data broadcasting
        asyncio.create_task(self._broadcast_realtime_data())

        # Alert processing
        asyncio.create_task(self._process_alerts())

        # Data cleanup
        asyncio.create_task(self._cleanup_old_data())

        self.logger.info("Dashboard background tasks started")

    async def _collect_system_metrics(self):
        """Collect system metrics"""
        while True:
            try:
                import psutil

                # CPU usage
                cpu_usage = psutil.cpu_percent(interval=1)
                await self.update_metric("system_cpu", cpu_usage)

                # Memory usage
                memory = psutil.virtual_memory()
                memory_usage = memory.percent
                await self.update_metric("system_memory", memory_usage)

                # Simulated workflow metrics
                import random

                active_workflows = random.randint(0, 25)
                success_rate = random.uniform(92, 99.5)
                response_time = random.uniform(50, 500)

                await self.update_metric("active_workflows", active_workflows)
                await self.update_metric("workflow_success_rate", success_rate)
                await self.update_metric("response_time", response_time)

                await asyncio.sleep(self.dashboard_config["refresh_interval"])

            except Exception as e:
                self.logger.error(f"Error collecting system metrics: {e}")
                await asyncio.sleep(10)

    async def _broadcast_realtime_data(self):
        """Broadcast real-time data to connected clients"""
        while True:
            try:
                if self.socketio_server:
                    # Get current metrics
                    metrics_data = await self._get_realtime_metrics()

                    # Broadcast to all connected clients
                    await self.socketio_server.emit("metrics_update", metrics_data)

                    # Broadcast alerts if any
                    if self.active_alerts:
                        await self.socketio_server.emit(
                            "alerts_update", {"alerts": self.active_alerts}
                        )

                await asyncio.sleep(self.dashboard_config["refresh_interval"])

            except Exception as e:
                self.logger.error(f"Error broadcasting real-time data: {e}")
                await asyncio.sleep(10)

    async def _process_alerts(self):
        """Process alert rules and generate alerts"""
        while True:
            try:
                for rule_id, rule in self.alert_rules.items():
                    if not rule.enabled:
                        continue

                    if rule.metric in self.metrics_store:
                        metric = self.metrics_store[rule.metric]

                        # Check alert condition
                        triggered = False
                        if rule.condition == "gt" and metric.value > rule.threshold:
                            triggered = True
                        elif rule.condition == "lt" and metric.value < rule.threshold:
                            triggered = True
                        elif rule.condition == "eq" and metric.value == rule.threshold:
                            triggered = True

                        if triggered:
                            # Create alert
                            alert = {
                                "id": str(uuid.uuid4()),
                                "rule_id": rule_id,
                                "rule_name": rule.name,
                                "metric_name": rule.metric,
                                "metric_value": metric.value,
                                "threshold": rule.threshold,
                                "severity": rule.severity,
                                "message": f"{rule.name}: {metric.name} is {metric.value}{metric.unit} (threshold: {rule.threshold}{metric.unit})",
                                "created_at": datetime.now().isoformat(),
                                "acknowledged": False,
                                "resolved": False,
                            }

                            # Check if alert already exists (avoid duplicates)
                            existing = any(
                                a["rule_id"] == rule_id and not a["resolved"]
                                for a in self.active_alerts
                            )
                            if not existing:
                                self.active_alerts.append(alert)
                                await self._store_alert(alert)

                await asyncio.sleep(30)  # Check alerts every 30 seconds

            except Exception as e:
                self.logger.error(f"Error processing alerts: {e}")
                await asyncio.sleep(60)

    async def update_metric(self, metric_id: str, value: float):
        """Update metric value"""
        if metric_id in self.metrics_store:
            metric = self.metrics_store[metric_id]
            old_value = metric.value

            # Update metric
            metric.value = value
            metric.timestamp = datetime.now()

            # Calculate trend
            if value > old_value * 1.05:
                metric.trend = "up"
            elif value < old_value * 0.95:
                metric.trend = "down"
            else:
                metric.trend = "stable"

            # Store in database
            await self._store_metric_history(metric)

    async def _store_metric_history(self, metric: DashboardMetric):
        """Store metric in historical database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO metrics_history 
                (id, metric_name, value, unit, threshold_warning, threshold_critical, timestamp, source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    str(uuid.uuid4()),
                    metric.id,
                    metric.value,
                    metric.unit,
                    metric.threshold_warning,
                    metric.threshold_critical,
                    metric.timestamp,
                    "system",
                ),
            )
            conn.commit()

    async def _store_alert(self, alert: Dict[str, Any]):
        """Store alert in database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO alerts 
                (id, rule_id, metric_name, severity, message, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                (
                    alert["id"],
                    alert["rule_id"],
                    alert["metric_name"],
                    alert["severity"],
                    alert["message"],
                    alert["created_at"],
                ),
            )
            conn.commit()

    async def _get_realtime_metrics(self) -> Dict[str, Any]:
        """Get real-time metrics data"""
        metrics_data = {}
        for metric_id, metric in self.metrics_store.items():
            metrics_data[metric_id] = metric.to_dict()

        return {
            "timestamp": datetime.now().isoformat(),
            "metrics": metrics_data,
            "system_health": self._calculate_system_health(),
            "active_alerts_count": len(
                [a for a in self.active_alerts if not a["resolved"]]
            ),
        }

    def _calculate_system_health(self) -> str:
        """Calculate overall system health"""
        critical_alerts = len(
            [
                a
                for a in self.active_alerts
                if a["severity"] == "critical" and not a["resolved"]
            ]
        )
        warning_alerts = len(
            [
                a
                for a in self.active_alerts
                if a["severity"] == "warning" and not a["resolved"]
            ]
        )

        if critical_alerts > 0:
            return "critical"
        elif warning_alerts > 0:
            return "warning"
        else:
            return "healthy"

    async def _generate_visualization(self, chart_type: str) -> str:
        """Generate visualization for dashboard"""
        # Check cache
        cache_key = f"{chart_type}_{int(time.time() / self.cache_ttl)}"
        if cache_key in self.visualization_cache:
            return self.visualization_cache[cache_key]

        try:
            if chart_type == "overview":
                chart = await self._create_overview_chart()
            elif chart_type == "cpu_history":
                chart = await self._create_cpu_history_chart()
            elif chart_type == "memory_history":
                chart = await self._create_memory_history_chart()
            elif chart_type == "workflow_metrics":
                chart = await self._create_workflow_metrics_chart()
            else:
                chart = await self._create_default_chart()

            # Cache the result
            self.visualization_cache[cache_key] = chart
            return chart

        except Exception as e:
            self.logger.error(f"Error generating visualization {chart_type}: {e}")
            return self._create_error_chart()

    async def _create_overview_chart(self) -> str:
        """Create overview dashboard chart"""
        # Get current metrics
        metrics = list(self.metrics_store.values())

        # Create gauge charts for key metrics
        fig = go.Figure()

        # Add CPU gauge
        if "system_cpu" in self.metrics_store:
            cpu_metric = self.metrics_store["system_cpu"]
            fig.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=cpu_metric.value,
                    domain={"x": [0, 0.5], "y": [0.5, 1]},
                    title={"text": "CPU Usage (%)"},
                    gauge={
                        "axis": {"range": [None, 100]},
                        "bar": {"color": "darkblue"},
                        "steps": [
                            {"range": [0, 70], "color": "lightgray"},
                            {"range": [70, 90], "color": "yellow"},
                            {"range": [90, 100], "color": "red"},
                        ],
                        "threshold": {
                            "line": {"color": "red", "width": 4},
                            "thickness": 0.75,
                            "value": 90,
                        },
                    },
                )
            )

        # Add Memory gauge
        if "system_memory" in self.metrics_store:
            memory_metric = self.metrics_store["system_memory"]
            fig.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=memory_metric.value,
                    domain={"x": [0.5, 1], "y": [0.5, 1]},
                    title={"text": "Memory Usage (%)"},
                    gauge={
                        "axis": {"range": [None, 100]},
                        "bar": {"color": "darkgreen"},
                        "steps": [
                            {"range": [0, 80], "color": "lightgray"},
                            {"range": [80, 95], "color": "yellow"},
                            {"range": [95, 100], "color": "red"},
                        ],
                        "threshold": {
                            "line": {"color": "red", "width": 4},
                            "thickness": 0.75,
                            "value": 95,
                        },
                    },
                )
            )

        fig.update_layout(
            title="System Overview",
            height=400,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )

        return json.dumps(fig, cls=PlotlyJSONEncoder)

    async def _create_cpu_history_chart(self) -> str:
        """Create CPU history chart"""
        # Get historical data
        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query(
                """
                SELECT timestamp, value 
                FROM metrics_history 
                WHERE metric_name = 'system_cpu' 
                ORDER BY timestamp DESC 
                LIMIT 100
            """,
                conn,
            )

        if df.empty:
            return self._create_no_data_chart("CPU History")

        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=pd.to_datetime(df["timestamp"]),
                y=df["value"],
                mode="lines+markers",
                name="CPU Usage",
                line=dict(color="blue", width=2),
            )
        )

        fig.update_layout(
            title="CPU Usage History",
            xaxis_title="Time",
            yaxis_title="CPU Usage (%)",
            height=300,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )

        return json.dumps(fig, cls=PlotlyJSONEncoder)

    async def _create_memory_history_chart(self) -> str:
        """Create memory history chart"""
        # Get historical data
        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query(
                """
                SELECT timestamp, value 
                FROM metrics_history 
                WHERE metric_name = 'system_memory' 
                ORDER BY timestamp DESC 
                LIMIT 100
            """,
                conn,
            )

        if df.empty:
            return self._create_no_data_chart("Memory History")

        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=pd.to_datetime(df["timestamp"]),
                y=df["value"],
                mode="lines+markers",
                name="Memory Usage",
                line=dict(color="green", width=2),
            )
        )

        fig.update_layout(
            title="Memory Usage History",
            xaxis_title="Time",
            yaxis_title="Memory Usage (%)",
            height=300,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )

        return json.dumps(fig, cls=PlotlyJSONEncoder)

    async def _create_workflow_metrics_chart(self) -> str:
        """Create workflow metrics chart"""
        # Create sample workflow data
        categories = ["Completed", "Running", "Failed", "Queued"]
        values = [85, 8, 2, 5]

        fig = go.Figure(
            data=[
                go.Bar(
                    x=categories,
                    y=values,
                    marker_color=["green", "blue", "red", "orange"],
                )
            ]
        )

        fig.update_layout(
            title="Workflow Status Distribution",
            xaxis_title="Status",
            yaxis_title="Count",
            height=300,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )

        return json.dumps(fig, cls=PlotlyJSONEncoder)

    def _create_no_data_chart(self, title: str) -> str:
        """Create chart for no data available"""
        fig = go.Figure()
        fig.add_annotation(
            text="No data available",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            xanchor="center",
            yanchor="middle",
            showarrow=False,
            font=dict(size=20, color="gray"),
        )
        fig.update_layout(
            title=title,
            height=300,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        return json.dumps(fig, cls=PlotlyJSONEncoder)

    def _create_error_chart(self) -> str:
        """Create error chart"""
        fig = go.Figure()
        fig.add_annotation(
            text="Error generating chart",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            xanchor="center",
            yanchor="middle",
            showarrow=False,
            font=dict(size=20, color="red"),
        )
        fig.update_layout(
            title="Chart Error",
            height=300,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        return json.dumps(fig, cls=PlotlyJSONEncoder)

    async def _create_default_chart(self) -> str:
        """Create default chart"""
        return self._create_no_data_chart("Default Chart")

    def _create_dashboard_templates(self, template_dir: Path):
        """Create dashboard HTML templates"""
        # Main dashboard template
        dashboard_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AMNU Enterprise Dashboard</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <script src="https://cdn.socket.io/4.7.2/socket.io.min.js"></script>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        body { background-color: #1a1a1a; color: #ffffff; }
        .metric-card { 
            background: linear-gradient(135deg, #2d3748, #4a5568);
            border: 1px solid #4a5568;
            border-radius: 10px;
            padding: 20px;
            margin: 10px 0;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }
        .metric-value { font-size: 2rem; font-weight: bold; }
        .metric-trend { font-size: 1.2rem; }
        .trend-up { color: #48bb78; }
        .trend-down { color: #f56565; }
        .trend-stable { color: #ed8936; }
        .alert-critical { border-left: 5px solid #f56565; }
        .alert-warning { border-left: 5px solid #ed8936; }
        .alert-info { border-left: 5px solid #4299e1; }
        .navbar-dark { background-color: #2d3748 !important; }
        .chart-container { background: #2d3748; border-radius: 10px; padding: 15px; margin: 10px 0; }
    </style>
</head>
<body>
    <nav class="navbar navbar-dark navbar-expand-lg">
        <div class="container-fluid">
            <a class="navbar-brand" href="#">
                <i class="fas fa-tachometer-alt"></i> AMNU Enterprise Dashboard
            </a>
            <div class="navbar-nav ms-auto">
                <span class="navbar-text me-3">
                    <i class="fas fa-circle text-success"></i> System Health: <span id="system-health">Healthy</span>
                </span>
                <span class="navbar-text">
                    <i class="fas fa-bell"></i> Alerts: <span id="alert-count">0</span>
                </span>
            </div>
        </div>
    </nav>
    
    <div class="container-fluid mt-4">
        <div class="row">
            <!-- System Metrics -->
            <div class="col-md-8">
                <div class="row">
                    <div class="col-md-4">
                        <div class="metric-card">
                            <h6><i class="fas fa-microchip"></i> CPU Usage</h6>
                            <div class="metric-value" id="cpu-value">0%</div>
                            <div class="metric-trend" id="cpu-trend"><i class="fas fa-minus"></i> Stable</div>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="metric-card">
                            <h6><i class="fas fa-memory"></i> Memory Usage</h6>
                            <div class="metric-value" id="memory-value">0%</div>
                            <div class="metric-trend" id="memory-trend"><i class="fas fa-minus"></i> Stable</div>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="metric-card">
                            <h6><i class="fas fa-cogs"></i> Active Workflows</h6>
                            <div class="metric-value" id="workflows-value">0</div>
                            <div class="metric-trend" id="workflows-trend"><i class="fas fa-minus"></i> Stable</div>
                        </div>
                    </div>
                </div>
                
                <!-- Charts -->
                <div class="chart-container">
                    <div id="overview-chart"></div>
                </div>
                
                <div class="row">
                    <div class="col-md-6">
                        <div class="chart-container">
                            <div id="cpu-history-chart"></div>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="chart-container">
                            <div id="memory-history-chart"></div>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- Alerts and Status -->
            <div class="col-md-4">
                <div class="card bg-dark">
                    <div class="card-header">
                        <h6><i class="fas fa-exclamation-triangle"></i> Active Alerts</h6>
                    </div>
                    <div class="card-body" id="alerts-container">
                        <p class="text-muted">No active alerts</p>
                    </div>
                </div>
                
                <div class="card bg-dark mt-3">
                    <div class="card-header">
                        <h6><i class="fas fa-info-circle"></i> System Status</h6>
                    </div>
                    <div class="card-body">
                        <div class="mb-2">
                            <small>Last Update:</small><br>
                            <span id="last-update">--</span>
                        </div>
                        <div class="mb-2">
                            <small>Connected Clients:</small><br>
                            <span id="connected-clients">--</span>
                        </div>
                        <div class="mb-2">
                            <small>Uptime:</small><br>
                            <span id="uptime">--</span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        const socket = io();
        let dashboardData = {};
        
        socket.on('dashboard_connected', (data) => {
            console.log('Connected to dashboard:', data.client_id);
            updateStatus('last-update', new Date().toLocaleString());
        });
        
        socket.on('metrics_update', (data) => {
            dashboardData = data;
            updateMetrics(data);
            updateSystemHealth(data.system_health);
        });
        
        socket.on('alerts_update', (data) => {
            updateAlerts(data.alerts);
        });
        
        socket.on('visualization_update', (data) => {
            updateVisualization(data.chart_type, data.visualization);
        });
        
        function updateMetrics(data) {
            const metrics = data.metrics;
            
            // Update CPU
            if (metrics.system_cpu) {
                updateMetric('cpu', metrics.system_cpu);
            }
            
            // Update Memory
            if (metrics.system_memory) {
                updateMetric('memory', metrics.system_memory);
            }
            
            // Update Workflows
            if (metrics.active_workflows) {
                updateMetric('workflows', metrics.active_workflows);
            }
            
            updateStatus('last-update', new Date().toLocaleString());
        }
        
        function updateMetric(type, metric) {
            const valueEl = document.getElementById(`${type}-value`);
            const trendEl = document.getElementById(`${type}-trend`);
            
            if (valueEl) {
                valueEl.textContent = `${metric.value}${metric.unit}`;
            }
            
            if (trendEl) {
                const iconClass = metric.trend === 'up' ? 'fa-arrow-up trend-up' :
                                metric.trend === 'down' ? 'fa-arrow-down trend-down' :
                                'fa-minus trend-stable';
                trendEl.innerHTML = `<i class="fas ${iconClass}"></i> ${metric.trend}`;
            }
        }
        
        function updateSystemHealth(health) {
            const healthEl = document.getElementById('system-health');
            if (healthEl) {
                healthEl.textContent = health.charAt(0).toUpperCase() + health.slice(1);
                healthEl.className = health === 'critical' ? 'text-danger' :
                                  health === 'warning' ? 'text-warning' : 'text-success';
            }
        }
        
        function updateAlerts(alerts) {
            const container = document.getElementById('alerts-container');
            const countEl = document.getElementById('alert-count');
            
            if (!alerts || alerts.length === 0) {
                container.innerHTML = '<p class="text-muted">No active alerts</p>';
                countEl.textContent = '0';
                return;
            }
            
            countEl.textContent = alerts.length;
            
            const alertsHtml = alerts.map(alert => `
                <div class="alert alert-${alert.severity === 'critical' ? 'danger' : 
                                        alert.severity === 'warning' ? 'warning' : 'info'} alert-dismissible">
                    <h6>${alert.rule_name}</h6>
                    <small>${alert.message}</small>
                    <button type="button" class="btn-close" onclick="acknowledgeAlert('${alert.id}')"></button>
                </div>
            `).join('');
            
            container.innerHTML = alertsHtml;
        }
        
        function updateVisualization(chartType, visualization) {
            const containerId = `${chartType.replace('_', '-')}-chart`;
            const plotData = JSON.parse(visualization);
            Plotly.newPlot(containerId, plotData.data, plotData.layout, {responsive: true});
        }
        
        function updateStatus(elementId, value) {
            const el = document.getElementById(elementId);
            if (el) el.textContent = value;
        }
        
        function acknowledgeAlert(alertId) {
            socket.emit('acknowledge_alert', {alert_id: alertId});
        }
        
        // Request initial data
        socket.emit('request_metrics');
        socket.emit('request_visualization', {chart_type: 'overview'});
        socket.emit('request_visualization', {chart_type: 'cpu_history'});
        socket.emit('request_visualization', {chart_type: 'memory_history'});
        
        // Auto-refresh
        setInterval(() => {
            socket.emit('request_metrics');
            socket.emit('request_visualization', {chart_type: 'overview'});
        }, 5000);
    </script>
</body>
</html>
        """

        with open(template_dir / "dashboard.html", "w") as f:
            f.write(dashboard_template)

    def _create_static_files(self, static_dir: Path):
        """Create static files for dashboard"""
        # Create a simple CSS file
        css_content = """
        /* Custom dashboard styles */
        .dashboard-container {
            padding: 20px;
        }
        """

        with open(static_dir / "dashboard.css", "w") as f:
            f.write(css_content)

    # HTTP handlers
    @aiohttp_jinja2.template("dashboard.html")
    async def _handle_dashboard(self, request):
        """Handle dashboard page"""
        return {}

    async def _handle_alerts_page(self, request):
        """Handle alerts page"""
        return web.Response(text="Alerts page - coming soon!", content_type="text/html")

    async def _handle_metrics_page(self, request):
        """Handle metrics page"""
        return web.Response(
            text="Metrics page - coming soon!", content_type="text/html"
        )

    async def _handle_workflows_page(self, request):
        """Handle workflows page"""
        return web.Response(
            text="Workflows page - coming soon!", content_type="text/html"
        )

    async def _handle_api_status(self, request):
        """Handle API status request"""
        status = {
            "system": "AMNU Enterprise Dashboard",
            "status": "operational",
            "metrics_count": len(self.metrics_store),
            "active_alerts": len([a for a in self.active_alerts if not a["resolved"]]),
            "system_health": self._calculate_system_health(),
            "uptime": "operational",
        }
        return web.json_response(status)

    async def _handle_api_metrics(self, request):
        """Handle API metrics request"""
        metrics_data = await self._get_realtime_metrics()
        return web.json_response(metrics_data)

    async def _handle_api_post_metrics(self, request):
        """Handle POST metrics request"""
        data = await request.json()

        for metric_data in data.get("metrics", []):
            await self.update_metric(metric_data["id"], metric_data["value"])

        return web.json_response({"status": "success"})

    async def _handle_api_alerts(self, request):
        """Handle API alerts request"""
        return web.json_response({"alerts": self.active_alerts})

    async def _handle_api_acknowledge_alert(self, request):
        """Handle alert acknowledgment"""
        data = await request.json()
        alert_id = data.get("alert_id")

        if alert_id:
            await self._acknowledge_alert(alert_id)
            return web.json_response({"status": "success"})

        return web.json_response({"status": "error", "message": "Alert ID required"})

    async def _handle_api_visualization(self, request):
        """Handle visualization request"""
        chart_type = request.match_info["chart_type"]
        visualization = await self._generate_visualization(chart_type)
        return web.Response(text=visualization, content_type="application/json")

    async def _handle_api_historical(self, request):
        """Handle historical data request"""
        metric_name = request.match_info["metric_name"]

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT timestamp, value FROM metrics_history 
                WHERE metric_name = ? 
                ORDER BY timestamp DESC 
                LIMIT 1000
            """,
                (metric_name,),
            )

            data = [{"timestamp": row[0], "value": row[1]} for row in cursor.fetchall()]

        return web.json_response({"metric": metric_name, "data": data})

    async def _acknowledge_alert(self, alert_id: str):
        """Acknowledge an alert"""
        for alert in self.active_alerts:
            if alert["id"] == alert_id:
                alert["acknowledged"] = True
                alert["acknowledged_at"] = datetime.now().isoformat()

                # Update in database
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        """
                        UPDATE alerts 
                        SET acknowledged = TRUE, acknowledged_at = CURRENT_TIMESTAMP 
                        WHERE id = ?
                    """,
                        (alert_id,),
                    )
                    conn.commit()
                break

    async def _cleanup_old_data(self):
        """Clean up old data"""
        while True:
            try:
                cutoff_date = datetime.now() - timedelta(
                    days=self.dashboard_config["data_retention_days"]
                )

                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()

                    # Clean old metrics
                    cursor.execute(
                        """
                        DELETE FROM metrics_history 
                        WHERE timestamp < ?
                    """,
                        (cutoff_date,),
                    )

                    # Clean old alerts
                    cursor.execute(
                        """
                        DELETE FROM alerts 
                        WHERE created_at < ? AND resolved = TRUE
                    """,
                        (cutoff_date,),
                    )

                    conn.commit()

                # Clean visualization cache
                self.visualization_cache.clear()

                await asyncio.sleep(3600)  # Clean every hour

            except Exception as e:
                self.logger.error(f"Error cleaning old data: {e}")
                await asyncio.sleep(3600)

    async def get_status(self) -> Dict[str, Any]:
        """Get dashboard status"""
        return {
            "system": "AMNU Enterprise Dashboard",
            "url": f"http://{self.host}:{self.port}",
            "metrics_count": len(self.metrics_store),
            "active_alerts": len([a for a in self.active_alerts if not a["resolved"]]),
            "system_health": self._calculate_system_health(),
            "features": [
                "real_time_monitoring",
                "interactive_charts",
                "alert_management",
                "historical_analysis",
            ],
        }


async def demo_enterprise_dashboard():
    """Demo the enterprise dashboard"""
    print("📊 AMNU Enterprise Dashboard Demo")
    print("=" * 40)

    # Initialize dashboard
    dashboard = AmmuEnterpriseDashboard()

    print("🚀 Initializing enterprise dashboard...")
    init_result = await dashboard.initialize()

    print(f"✅ Dashboard initialized:")
    print(f"   • URL: {init_result['dashboard_url']}")
    print(f"   • Status: {init_result['status']}")

    print(f"\n🎯 Available Features:")
    for feature in init_result["features"]:
        print(f"   • {feature.replace('_', ' ').title()}")

    print(f"\n🌐 API Endpoints:")
    for endpoint, path in init_result["endpoints"].items():
        print(f"   • {endpoint.title()}: {init_result['dashboard_url']}{path}")

    # Simulate some metrics updates
    print(f"\n📈 Simulating metrics updates...")

    import random

    for i in range(5):
        await dashboard.update_metric("system_cpu", random.uniform(20, 80))
        await dashboard.update_metric("system_memory", random.uniform(40, 90))
        await dashboard.update_metric("active_workflows", random.randint(0, 20))
        await asyncio.sleep(1)

    # Get status
    status = await dashboard.get_status()

    print(f"\n📊 Dashboard Status:")
    print(f"   • System: {status['system']}")
    print(f"   • URL: {status['url']}")
    print(f"   • Metrics Count: {status['metrics_count']}")
    print(f"   • Active Alerts: {status['active_alerts']}")
    print(f"   • System Health: {status['system_health']}")

    print(f"\n💡 Access the dashboard at: {init_result['dashboard_url']}")
    print(f"   The dashboard will continue running with real-time updates!")

    print(f"\n⏱️  Dashboard will run for 10 seconds for demonstration...")
    await asyncio.sleep(10)

    print(f"\n✨ Enterprise Dashboard Demo Complete!")
    return status


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(demo_enterprise_dashboard())
