#!/usr/bin/env python3
"""
Unified Agent Monitoring Dashboard
Consolidates all agent monitoring, health checking, and dashboard functionality
"""

import asyncio
import json
import logging
import sys
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

try:
    import numpy as np
    import pandas as pd
    import plotly.express as px
    import plotly.graph_objects as go
    import streamlit as st
    from plotly.subplots import make_subplots
except ImportError:
    print("Installing required packages...")
    import subprocess

    subprocess.check_call(
        [sys.executable, "-m", "pip", "install", "streamlit", "plotly", "pandas", "numpy"]
    )
    import numpy as np
    import pandas as pd
    import plotly.express as px
    import plotly.graph_objects as go
    import streamlit as st
    from plotly.subplots import make_subplots

# Import Prometheus integration for Golden Signals
try:
    from tools.prometheus_integration import DashboardMetricsProvider
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    DashboardMetricsProvider = None

logger = logging.getLogger(__name__)


class UnifiedAgentMonitor:
    """Unified monitoring system for all agents"""

    def __init__(self):
        self.agents = {}
        self.activity_log = deque(maxlen=1000)  # Keep last 1000 activities
        self.performance_metrics = defaultdict(list)
        self.system_metrics = {}
        self.workflow_history = deque(maxlen=100)  # Keep last 100 workflows
        self.health_status = {}
        self.alerts = deque(maxlen=50)  # Keep last 50 alerts
        self.metrics_history = defaultdict(lambda: deque(maxlen=100))

        # Start background monitoring
        self.monitoring_active = True
        self.monitor_thread = threading.Thread(target=self._background_monitor, daemon=True)
        self.monitor_thread.start()

    def _background_monitor(self):
        """Background monitoring thread"""
        while self.monitoring_active:
            try:
                self._collect_system_metrics()
                self._check_agent_health()
                self._log_activity("metrics_collected", {"timestamp": datetime.now().isoformat()})
                time.sleep(5)  # Collect metrics every 5 seconds
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                self._log_activity("monitoring_error", {"error": str(e)})
                time.sleep(10)

    def _collect_system_metrics(self):
        """Collect system-wide metrics"""
        try:
            import psutil

            # System metrics
            cpu_percent = psutil.cpu_percent()
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage("/")

            timestamp = datetime.now()

            self.system_metrics = {
                "timestamp": timestamp,
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "disk_percent": disk.percent,
                "active_agents": len(
                    [a for a in self.agents.values() if a.get("status") == "active"]
                ),
            }

            # Store historical data
            self.metrics_history["cpu"].append((timestamp, cpu_percent))
            self.metrics_history["memory"].append((timestamp, memory.percent))
            self.metrics_history["active_agents"].append(
                (timestamp, self.system_metrics["active_agents"])
            )

        except ImportError:
            # Fallback metrics if psutil not available
            self.system_metrics = {
                "timestamp": datetime.now(),
                "cpu_percent": 0,
                "memory_percent": 0,
                "memory_available_gb": 0,
                "disk_percent": 0,
                "active_agents": len(self.agents),
            }

    def _check_agent_health(self):
        """Check health of all registered agents"""
        for agent_id, agent_info in self.agents.items():
            try:
                # Simulate health check
                # In production, this would make actual HTTP requests to agent endpoints
                health_status = {
                    "status": "healthy",
                    "last_seen": datetime.now(),
                    "response_time": np.random.uniform(10, 100),  # Simulated response time
                    "error_rate": np.random.uniform(0, 0.05),  # Simulated error rate
                    "throughput": np.random.uniform(10, 50),  # Simulated throughput
                }

                self.health_status[agent_id] = health_status

                # Check for alerts
                if health_status["response_time"] > 500:
                    self._add_alert(
                        f"High response time for agent {agent_id}: {health_status['response_time']:.1f}ms",
                        "warning",
                    )

                if health_status["error_rate"] > 0.1:
                    self._add_alert(
                        f"High error rate for agent {agent_id}: {health_status['error_rate']:.1%}",
                        "error",
                    )

            except Exception as e:
                self.health_status[agent_id] = {
                    "status": "unhealthy",
                    "last_seen": datetime.now(),
                    "error": str(e),
                }
                self._add_alert(f"Agent {agent_id} health check failed: {str(e)}", "error")

    def _add_alert(self, message: str, level: str = "info"):
        """Add an alert to the alert queue"""
        alert = {"timestamp": datetime.now(), "message": message, "level": level}
        self.alerts.append(alert)

    def _log_activity(self, activity_type: str, metadata: Dict = None):
        """Internal method to log system activities"""
        activity_entry = {
            "timestamp": datetime.now().isoformat(),
            "type": activity_type,
            "metadata": metadata or {},
        }
        self.activity_log.append(activity_entry)

    def register_agent(self, agent_id: str, agent_info: Dict):
        """Register an agent for monitoring"""
        self.agents[agent_id] = {**agent_info, "registered_at": datetime.now(), "status": "active"}
        self._add_alert(f"Agent {agent_id} registered", "info")

    def log_activity(self, agent_id: str, activity: str, metadata: Dict = None):
        """Log agent activity"""
        activity_entry = {
            "timestamp": datetime.now(),
            "agent_id": agent_id,
            "activity": activity,
            "metadata": metadata or {},
        }
        self.activity_log.append(activity_entry)

    def log_workflow(self, workflow_id: str, status: str, metadata: Dict = None):
        """Log workflow execution"""
        workflow_entry = {
            "timestamp": datetime.now(),
            "workflow_id": workflow_id,
            "status": status,
            "metadata": metadata or {},
        }
        self.workflow_history.append(workflow_entry)

    def get_dashboard_data(self) -> Dict:
        """Get comprehensive dashboard data"""
        return {
            "system_metrics": self.system_metrics,
            "agents": self.agents,
            "health_status": self.health_status,
            "recent_activities": list(self.activity_log)[-20:],  # Last 20 activities
            "recent_workflows": list(self.workflow_history)[-10:],  # Last 10 workflows
            "alerts": list(self.alerts)[-10:],  # Last 10 alerts
            "metrics_history": {k: list(v) for k, v in self.metrics_history.items()},
        }

    def shutdown(self):
        """Shutdown the monitoring system"""
        self.monitoring_active = False
        if self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)


# Global monitor instance
monitor = UnifiedAgentMonitor()


class StreamlitDashboard:
    """Streamlit-based dashboard interface"""

    def __init__(self, monitor: UnifiedAgentMonitor):
        self.monitor = monitor

    def run(self):
        """Run the Streamlit dashboard"""
        st.set_page_config(
            page_title="AiCan Agent Monitoring Dashboard",
            page_icon="🤖",
            layout="wide",
            initial_sidebar_state="expanded",
        )

        st.title("🤖 AiCan Agent Monitoring Dashboard")
        st.markdown("---")

        # Sidebar navigation
        st.sidebar.title("Navigation")
        page = st.sidebar.selectbox(
            "Choose a page",
            [
                "Overview",
                "Agent Health",
                "Activity Monitor",
                "Performance Metrics",
                "Workflow Tracking",
                "System Metrics",
                "Alerts",
            ],
        )

        # Auto-refresh controls
        auto_refresh = st.sidebar.checkbox("Auto-refresh", value=False)
        if auto_refresh:
            refresh_interval = st.sidebar.slider("Refresh interval (seconds)", 5, 60, 10)
        else:
            refresh_interval = None

        # Get dashboard data
        data = self.monitor.get_dashboard_data()

        # Route to appropriate page
        if page == "Overview":
            self._render_overview(data)
        elif page == "Agent Health":
            self._render_agent_health(data)
        elif page == "Activity Monitor":
            self._render_activity_monitor(data)
        elif page == "Performance Metrics":
            self._render_performance_metrics(data)
        elif page == "Workflow Tracking":
            self._render_workflow_tracking(data)
        elif page == "System Metrics":
            self._render_system_metrics(data)
        elif page == "Alerts":
            self._render_alerts(data)

    def _render_overview(self, data: Dict):
        """Render overview page"""
        st.header("System Overview")

        # Key metrics
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Active Agents", len(data["agents"]))

        with col2:
            healthy_agents = len(
                [a for a in data["health_status"].values() if a.get("status") == "healthy"]
            )
            st.metric("Healthy Agents", healthy_agents)

        with col3:
            st.metric("Recent Activities", len(data["recent_activities"]))

        with col4:
            active_workflows = len(
                [w for w in data["recent_workflows"] if w.get("status") == "running"]
            )
            st.metric("Active Workflows", active_workflows)

        # System health chart
        if data["metrics_history"]["cpu"]:
            st.subheader("System Health Trends")

            # Create time series chart
            timestamps, cpu_values = (
                zip(*data["metrics_history"]["cpu"]) if data["metrics_history"]["cpu"] else ([], [])
            )

            fig = go.Figure()
            fig.add_trace(
                go.Scatter(
                    x=timestamps,
                    y=cpu_values,
                    mode="lines",
                    name="CPU Usage %",
                    line=dict(color="#ff7f0e"),
                )
            )

            fig.update_layout(
                title="CPU Usage Over Time", xaxis_title="Time", yaxis_title="CPU %", height=300
            )

            st.plotly_chart(fig, use_container_width=True)

        # Recent alerts
        if data["alerts"]:
            st.subheader("Recent Alerts")
            for alert in data["alerts"][-5:]:
                level_color = {"info": "blue", "warning": "orange", "error": "red"}.get(
                    alert["level"], "gray"
                )
                st.markdown(
                    f":{level_color}[{alert['level'].upper()}] {alert['message']} ({alert['timestamp'].strftime('%H:%M:%S')})"
                )

    def _render_agent_health(self, data: Dict):
        """Render agent health page"""
        st.header("Agent Health Status")

        if not data["agents"]:
            st.warning("No agents registered")
            return

        # Create health status table
        health_data = []
        for agent_id, agent_info in data["agents"].items():
            health = data["health_status"].get(agent_id, {})
            health_data.append(
                {
                    "Agent ID": agent_id,
                    "Status": health.get("status", "unknown"),
                    "Response Time (ms)": f"{health.get('response_time', 0):.1f}",
                    "Error Rate": f"{health.get('error_rate', 0):.1%}",
                    "Last Seen": (
                        health.get("last_seen", "Never").strftime("%H:%M:%S")
                        if isinstance(health.get("last_seen"), datetime)
                        else "Never"
                    ),
                }
            )

        df = pd.DataFrame(health_data)
        st.dataframe(df, use_container_width=True)

        # Health status distribution
        status_counts = df["Status"].value_counts()
        if not status_counts.empty:
            fig = px.pie(
                values=status_counts.values,
                names=status_counts.index,
                title="Agent Health Distribution",
            )
            st.plotly_chart(fig, use_container_width=True)

    def _render_activity_monitor(self, data: Dict):
        """Render activity monitor page"""
        st.header("Agent Activity Monitor")

        if not data["recent_activities"]:
            st.info("No recent activities")
            return

        # Activities table
        activities_data = []
        for activity in data["recent_activities"]:
            activities_data.append(
                {
                    "Timestamp": activity["timestamp"].strftime("%H:%M:%S"),
                    "Agent": activity["agent_id"],
                    "Activity": activity["activity"],
                    "Metadata": str(activity.get("metadata", {})),
                }
            )

        df = pd.DataFrame(activities_data)
        st.dataframe(df, use_container_width=True)

        # Activity timeline
        st.subheader("Activity Timeline")

        timestamps = [a["timestamp"] for a in data["recent_activities"]]
        agent_ids = [a["agent_id"] for a in data["recent_activities"]]

        fig = px.scatter(
            x=timestamps,
            y=agent_ids,
            title="Agent Activity Timeline",
            labels={"x": "Time", "y": "Agent ID"},
        )

        st.plotly_chart(fig, use_container_width=True)

    def _render_performance_metrics(self, data: Dict):
        """Render performance metrics page with Golden Signals"""
        st.header("Performance Metrics - Golden Signals")

        # Try to load Prometheus metrics if available
        prometheus_data = None
        if PROMETHEUS_AVAILABLE and DashboardMetricsProvider:
            try:
                provider = DashboardMetricsProvider()
                prometheus_data = provider.get_agent_metrics_summary()
            except Exception as e:
                st.warning(f"Could not connect to Prometheus: {e}")

        # Display Prometheus Golden Signals if available
        if prometheus_data and prometheus_data.get("total_agents", 0) > 0:
            st.subheader("Real-time Golden Signals from Prometheus")

            agents = prometheus_data.get("agents", {})

            for agent_id, agent_data in agents.items():
                st.subheader(f"Agent: {agent_id}")

                # Health score gauge
                health_score = agent_data.get("health_score", 0)
                col1, col2, col3, col4, col5 = st.columns(5)

                # Calculate color based on health score
                if health_score >= 80:
                    color = "🟢"
                    status = "Healthy"
                elif health_score >= 60:
                    color = "🟡"
                    status = "Degraded"
                else:
                    color = "🔴"
                    status = "Unhealthy"

                with col1:
                    st.metric(
                        "Health Score",
                        f"{health_score:.1f}/100",
                        delta=f"{status}",
                    )

                # Display individual signals
                signals = agent_data.get("signals", {})

                with col2:
                    latency_data = signals.get("latency", {})
                    signal_status = latency_data.get("status", "gray")
                    signal_emoji = "🟢" if signal_status == "green" else ("🟡" if signal_status == "yellow" else "🔴" if signal_status == "red" else "⚪")
                    st.metric(
                        f"{signal_emoji} Latency (P95)",
                        f"{latency_data.get('value', 0):.3f}s",
                    )

                with col3:
                    error_data = signals.get("error_rate", {})
                    signal_status = error_data.get("status", "gray")
                    signal_emoji = "🟢" if signal_status == "green" else ("🟡" if signal_status == "yellow" else "🔴" if signal_status == "red" else "⚪")
                    st.metric(
                        f"{signal_emoji} Error Rate",
                        f"{error_data.get('value', 0):.2f}%",
                    )

                with col4:
                    throughput_data = signals.get("throughput", {})
                    signal_status = throughput_data.get("status", "gray")
                    signal_emoji = "🟢" if signal_status == "green" else ("🟡" if signal_status == "yellow" else "🔴" if signal_status == "red" else "⚪")
                    st.metric(
                        f"{signal_emoji} Throughput (QPS)",
                        f"{throughput_data.get('value', 0):.2f}",
                    )

                with col5:
                    saturation_data = signals.get("saturation", {})
                    signal_status = saturation_data.get("status", "gray")
                    signal_emoji = "🟢" if signal_status == "green" else ("🟡" if signal_status == "yellow" else "🔴" if signal_status == "red" else "⚪")
                    st.metric(
                        f"{signal_emoji} Saturation",
                        f"{saturation_data.get('value', 0):.1f}%",
                    )

                st.markdown("---")
        else:
            st.info("Prometheus metrics not available. Showing fallback metrics.")

        # Fallback: Display traditional metrics if Prometheus not available
        if not data["health_status"]:
            st.info("No performance data available")
            return

        # Response time metrics
        response_times = [h.get("response_time", 0) for h in data["health_status"].values()]
        error_rates = [h.get("error_rate", 0) for h in data["health_status"].values()]
        agent_names = list(data["health_status"].keys())

        st.subheader("Legacy Metrics")
        col1, col2 = st.columns(2)

        with col1:
            fig = px.bar(x=agent_names, y=response_times, title="Response Times by Agent")
            fig.update_layout(xaxis_title="Agent", yaxis_title="Response Time (ms)")
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            fig = px.bar(
                x=agent_names, y=[r * 100 for r in error_rates], title="Error Rates by Agent"
            )
            fig.update_layout(xaxis_title="Agent", yaxis_title="Error Rate (%)")
            st.plotly_chart(fig, use_container_width=True)

    def _render_workflow_tracking(self, data: Dict):
        """Render workflow tracking page"""
        st.header("Workflow Tracking")

        if not data["recent_workflows"]:
            st.info("No recent workflows")
            return

        # Workflows table
        workflow_data = []
        for workflow in data["recent_workflows"]:
            workflow_data.append(
                {
                    "Timestamp": workflow["timestamp"].strftime("%H:%M:%S"),
                    "Workflow ID": workflow["workflow_id"],
                    "Status": workflow["status"],
                    "Metadata": str(workflow.get("metadata", {})),
                }
            )

        df = pd.DataFrame(workflow_data)
        st.dataframe(df, use_container_width=True)

        # Workflow status distribution
        status_counts = df["Status"].value_counts()
        if not status_counts.empty:
            fig = px.pie(
                values=status_counts.values,
                names=status_counts.index,
                title="Workflow Status Distribution",
            )
            st.plotly_chart(fig, use_container_width=True)

    def _render_system_metrics(self, data: Dict):
        """Render system metrics page"""
        st.header("System Metrics")

        system = data["system_metrics"]

        # Current system status
        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("CPU Usage", f"{system.get('cpu_percent', 0):.1f}%")

        with col2:
            st.metric("Memory Usage", f"{system.get('memory_percent', 0):.1f}%")

        with col3:
            st.metric("Available Memory", f"{system.get('memory_available_gb', 0):.1f} GB")

        # Historical charts
        if data["metrics_history"]["cpu"]:
            timestamps, cpu_values = zip(*data["metrics_history"]["cpu"])
            _, memory_values = (
                zip(*data["metrics_history"]["memory"])
                if data["metrics_history"]["memory"]
                else ([], [])
            )

            fig = make_subplots(
                rows=2,
                cols=1,
                subplot_titles=("CPU Usage Over Time", "Memory Usage Over Time"),
                vertical_spacing=0.1,
            )

            fig.add_trace(go.Scatter(x=timestamps, y=cpu_values, name="CPU %"), row=1, col=1)

            if memory_values:
                fig.add_trace(
                    go.Scatter(x=timestamps, y=memory_values, name="Memory %"), row=2, col=1
                )

            fig.update_layout(height=600, title_text="System Resource Usage")
            st.plotly_chart(fig, use_container_width=True)

    def _render_alerts(self, data: Dict):
        """Render alerts page"""
        st.header("System Alerts")

        if not data["alerts"]:
            st.success("No active alerts")
            return

        # Group alerts by level
        alert_levels = {"error": [], "warning": [], "info": []}
        for alert in data["alerts"]:
            level = alert.get("level", "info")
            alert_levels[level].append(alert)

        # Display alerts by level
        for level, alerts in alert_levels.items():
            if alerts:
                st.subheader(f"{level.upper()} Alerts ({len(alerts)})")
                for alert in alerts:
                    timestamp = alert["timestamp"].strftime("%H:%M:%S")
                    level_color = {"info": "blue", "warning": "orange", "error": "red"}.get(
                        level, "gray"
                    )
                    st.markdown(f":{level_color}[{timestamp}] {alert['message']}")


def main():
    """Main entry point for the unified monitoring dashboard"""

    # Register CORE SUBAGENTS from SOP v23.0 § 3.5
    # Total: 8 agents (6 autonomous daemons + 2 Jules-powered)

    # === TIER 3: HAIKU (Fast, High-Frequency) ===

    # 1. Gumroad Sale Listener - Webhook monitoring (port 8000+)
    monitor.register_agent(
        "gumroad_sale_listener",
        {
            "name": "Gumroad Sale Listener",
            "type": "webhook_monitor",
            "model": "claude-3-5-haiku",
            "capabilities": ["webhook", "event_processing", "sales_monitoring"],
            "description": "Monitors Gumroad sale webhooks (high-frequency polling)"
        },
    )

    # 2. PR Creator JWT - Automated PR creation (Haiku-tier)
    monitor.register_agent(
        "pr_creator_jwt",
        {
            "name": "PR Creator JWT",
            "type": "github_automation",
            "model": "claude-3-5-haiku",
            "capabilities": ["github", "jwt_auth", "pr_automation"],
            "description": "Creates PRs from validated directives (structured operation)"
        },
    )

    # 3. DSM Audit Coordinator - Polling/monitoring functions (Haiku)
    monitor.register_agent(
        "dsm_audit_coordinator",
        {
            "name": "DSM Audit Coordinator",
            "type": "governance_monitor",
            "model": "claude-3-5-haiku",
            "capabilities": ["audit_polling", "status_checks", "compliance"],
            "description": "Decision Support Model audit status polling"
        },
    )

    # === TIER 2: SONNET (Heavy Reasoning) ===

    # 4. Autonomous Code Improver - Code analysis & refactoring (Sonnet)
    monitor.register_agent(
        "autonomous_code_improver",
        {
            "name": "Autonomous Code Improver",
            "type": "code_quality",
            "model": "claude-3-5-sonnet",
            "capabilities": ["deep_analysis", "refactoring", "optimization", "testing"],
            "description": "Deep code analysis and auto-enhancement (Sonnet reasoning)"
        },
    )

    # 5. Code Coordinator - Multi-agent orchestration (Sonnet)
    monitor.register_agent(
        "code_coordinator",
        {
            "name": "Code Coordinator",
            "type": "orchestration",
            "model": "claude-3-5-sonnet",
            "capabilities": ["multi_agent", "workflow", "coordination"],
            "description": "Coordinates multi-step code operations across agents"
        },
    )

    # === TIER 1: OPUS (Max Capability, Critical Path) ===

    # 6. Deployment Agent - Multi-target deployments & rollbacks (Opus)
    monitor.register_agent(
        "deployment_agent",
        {
            "name": "Deployment Agent",
            "type": "production_deployment",
            "model": "claude-3-opus",
            "capabilities": ["vercel", "n8n", "kubernetes", "rollback", "safety_checks"],
            "description": "Critical path production deployments (Opus for safety)"
        },
    )

    # === JULES-POWERED (Google Gemini API, CEO-level) ===

    # 7. GGsa (Gemini Google Subagent) - Strategic coordination (Jules API)
    monitor.register_agent(
        "ggsa",
        {
            "name": "Gemini Google Subagent (GGsa)",
            "type": "strategic_coordinator",
            "model": "gemini-pro (Jules API)",
            "capabilities": ["strategic_planning", "multi_agent_orchestration", "crisis_management", "resource_allocation"],
            "description": "Jules-powered strategic coordination (performing GG CORE AGENT functions)"
        },
    )

    # 8. TU (Master Orchestrator) - CEO-level oversight (Jules API)
    monitor.register_agent(
        "master_tu_orchestrator",
        {
            "name": "Master Orchestrator TU",
            "type": "ceo_orchestrator",
            "model": "gemini-pro (Jules API)",
            "capabilities": ["ceo_reasoning", "resource_optimization", "innovation", "crisis_response"],
            "description": "CEO-level strategic oversight and master orchestration"
        },
    )

    # Create and run dashboard
    dashboard = StreamlitDashboard(monitor)
    dashboard.run()


if __name__ == "__main__":
    main()
