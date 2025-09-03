#!/usr/bin/env python3
"""
AiCan 2.0 Real-Time Agent Activity Dashboard
Shows what each autonomous agent is doing in real-time
"""

import streamlit as st
import json
import time
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta
from pathlib import Path
import re
from collections import deque
import psutil

# Page configuration
st.set_page_config(
    page_title="AiCan 2.0 Agent Activity Monitor",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for better styling with dark mode support
st.markdown(
    """
<style>
    /* Dark mode compatible styles */
    .agent-card {
        background-color: rgba(240, 242, 246, 0.1);
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
        border-left: 5px solid #1f77b4;
        color: inherit;
    }
    .agent-card h3 {
        color: #ffffff;
        margin-bottom: 10px;
    }
    .agent-card p {
        color: #cccccc;
        margin: 5px 0;
    }
    .agent-card strong {
        color: #ffffff;
    }
    .agent-active {
        border-left-color: #28a745;
        background-color: rgba(40, 167, 69, 0.2);
    }
    .agent-idle {
        border-left-color: #ffc107;
        background-color: rgba(255, 193, 7, 0.2);
    }
    .main-header {
        font-size: 2.5rem;
        color: #ffffff;
        text-align: center;
        margin-bottom: 2rem;
        text-shadow: 0 0 10px rgba(31, 119, 180, 0.5);
    }
    .tu-status {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 15px;
        border-radius: 10px;
        text-align: center;
        margin: 20px 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
    }
    .tu-status h2, .tu-status h3, .tu-status p {
        color: white !important;
        text-shadow: 0 1px 2px rgba(0, 0, 0, 0.3);
    }
    /* Fix Streamlit's default dark mode text colors */
    .stMarkdown {
        color: inherit;
    }
    /* Ensure headers are visible */
    h1, h2, h3, h4, h5, h6 {
        color: #ffffff !important;
    }
    /* Fix dataframe visibility in dark mode */
    .dataframe {
        color: #ffffff !important;
        background-color: rgba(255, 255, 255, 0.05) !important;
    }
    .dataframe td, .dataframe th {
        color: #ffffff !important;
    }
</style>
""",
    unsafe_allow_html=True,
)


class AgentActivityMonitor:
    def __init__(self):
        self.log_file = "autonomous_agents_simple.log"
        self.tu_status_file = (
            "/Users/nguythe/AgentsToolkitProjects/[A]iCan/tu_health_status.json"
        )
        self.activity_history = {
            "ResearchAgent": deque(maxlen=10),
            "OptimizationAgent": deque(maxlen=10),
            "MonitoringAgent": deque(maxlen=20),
            "SecurityAgent": deque(maxlen=15),
            "CoordinationAgent": deque(maxlen=10),
        }
        self.agent_intervals = {
            "ResearchAgent": 300,
            "OptimizationAgent": 600,
            "MonitoringAgent": 60,
            "SecurityAgent": 120,
            "CoordinationAgent": 180,
        }

    def parse_log_line(self, line):
        """Parse a log line to extract agent activity"""
        # Pattern to match log entries
        pattern = r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),\d+ - .* - INFO - (.+)"
        match = re.match(pattern, line)

        if match:
            timestamp_str = match.group(1)
            message = match.group(2)
            timestamp = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")

            # Identify agent and activity
            for agent in self.activity_history.keys():
                if agent in message:
                    return {
                        "timestamp": timestamp,
                        "agent": agent,
                        "message": message,
                        "icon": self.get_agent_icon(agent),
                    }
        return None

    def get_agent_icon(self, agent):
        """Get icon for each agent"""
        icons = {
            "ResearchAgent": "📚",
            "OptimizationAgent": "⚡",
            "MonitoringAgent": "📊",
            "SecurityAgent": "🛡️",
            "CoordinationAgent": "🎯",
        }
        return icons.get(agent, "🤖")

    def get_recent_activities(self, limit=50):
        """Get recent activities from log file"""
        if not Path(self.log_file).exists():
            return []

        activities = []
        with open(self.log_file, "r") as f:
            lines = f.readlines()

        # Process recent lines
        for line in lines[-limit:]:
            activity = self.parse_log_line(line.strip())
            if activity:
                activities.append(activity)
                # Update activity history
                agent = activity["agent"]
                if agent in self.activity_history:
                    self.activity_history[agent].append(activity)

        return activities

    def get_tu_status(self):
        """Get Tu system status"""
        try:
            with open(self.tu_status_file, "r") as f:
                return json.load(f)
        except:
            return None

    def get_agent_status(self, agent_name):
        """Get current status of an agent"""
        if agent_name in self.activity_history and self.activity_history[agent_name]:
            last_activity = self.activity_history[agent_name][-1]
            last_time = last_activity["timestamp"]
            time_since = (datetime.now() - last_time).total_seconds()

            # Check if agent should have run again
            interval = self.agent_intervals[agent_name]

            if time_since < interval * 1.5:  # Allow 50% buffer
                return "active", last_activity["message"], last_time
            else:
                return "idle", f"Last active {int(time_since)}s ago", last_time

        return "unknown", "No recent activity", None

    def calculate_agent_metrics(self):
        """Calculate metrics for each agent"""
        metrics = {}

        for agent_name in self.activity_history.keys():
            history = list(self.activity_history[agent_name])

            if len(history) >= 2:
                # Calculate average execution interval
                intervals = []
                for i in range(1, len(history)):
                    interval = (
                        history[i]["timestamp"] - history[i - 1]["timestamp"]
                    ).total_seconds()
                    intervals.append(interval)

                avg_interval = sum(intervals) / len(intervals) if intervals else 0

                metrics[agent_name] = {
                    "task_count": len(history),
                    "avg_interval": avg_interval,
                    "expected_interval": self.agent_intervals[agent_name],
                    "performance": (
                        min(
                            100, (self.agent_intervals[agent_name] / avg_interval * 100)
                        )
                        if avg_interval > 0
                        else 0
                    ),
                }
            else:
                metrics[agent_name] = {
                    "task_count": len(history),
                    "avg_interval": 0,
                    "expected_interval": self.agent_intervals[agent_name],
                    "performance": 0,
                }

        return metrics


def create_dashboard():
    """Create the main dashboard"""

    # Initialize monitor
    monitor = AgentActivityMonitor()

    # Header
    st.markdown(
        '<h1 class="main-header">🤖 AiCan 2.0 Agent Activity Monitor</h1>',
        unsafe_allow_html=True,
    )

    # Get recent activities
    activities = monitor.get_recent_activities(100)

    # Tu System Status
    tu_status = monitor.get_tu_status()
    if tu_status:
        tu_data = tu_status.get("tu_status", {})
        quantum = tu_status.get("quantum_agents", {})
        metrics = tu_status.get("system_metrics", {})

        st.markdown(
            f"""
        <div class="tu-status">
            <h2>🧠 Tu Agent System</h2>
            <h3>IQ Level: {tu_data.get('iq_level', 'Unknown')} | Quantum Agents: {quantum.get('active', 0)}/{quantum.get('total', 0)}</h3>
            <p>CPU: {metrics.get('cpu_percent', 0):.1f}% | Memory: {metrics.get('memory_percent', 0):.1f}% | Uptime: {tu_data.get('uptime_seconds', 0) / 3600:.1f}h</p>
        </div>
        """,
            unsafe_allow_html=True,
        )

    # Main layout
    col1, col2 = st.columns([2, 1])

    with col1:
        st.header("🔴 Live Agent Activities")

        # Agent status cards
        for agent_name in monitor.activity_history.keys():
            status, message, last_time = monitor.get_agent_status(agent_name)
            icon = monitor.get_agent_icon(agent_name)

            status_class = "agent-active" if status == "active" else "agent-idle"

            st.markdown(
                f"""
            <div class="agent-card {status_class}">
                <h3>{icon} {agent_name}</h3>
                <p><strong>Status:</strong> {status.upper()}</p>
                <p><strong>Last Activity:</strong> {message}</p>
                <p><strong>Interval:</strong> Every {monitor.agent_intervals[agent_name] // 60} minutes</p>
                {f'<p><strong>Last Run:</strong> {last_time.strftime("%H:%M:%S")}</p>' if last_time else ''}
            </div>
            """,
                unsafe_allow_html=True,
            )

    with col2:
        st.header("📊 Agent Performance")

        # Calculate and display metrics
        metrics = monitor.calculate_agent_metrics()

        # Performance chart
        if metrics:
            agent_names = list(metrics.keys())
            performances = [metrics[agent]["performance"] for agent in agent_names]
            task_counts = [metrics[agent]["task_count"] for agent in agent_names]

            fig = go.Figure()

            fig.add_trace(
                go.Bar(
                    name="Performance %",
                    x=agent_names,
                    y=performances,
                    marker_color="lightblue",
                )
            )

            fig.update_layout(
                title="Agent Performance Score", yaxis_title="Performance %", height=300
            )

            st.plotly_chart(fig, use_container_width=True)

            # Task count chart
            fig2 = go.Figure()
            fig2.add_trace(
                go.Bar(x=agent_names, y=task_counts, marker_color="lightgreen")
            )

            fig2.update_layout(
                title="Tasks Completed", yaxis_title="Task Count", height=300
            )

            st.plotly_chart(fig2, use_container_width=True)

    # Activity Stream
    st.header("📜 Recent Activity Stream")

    # Create activity dataframe
    if activities:
        activity_data = []
        for act in reversed(activities[-20:]):  # Show last 20 activities
            activity_data.append(
                {
                    "Time": act["timestamp"].strftime("%H:%M:%S"),
                    "Agent": f"{act['icon']} {act['agent']}",
                    "Activity": act["message"],
                }
            )

        df = pd.DataFrame(activity_data)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No recent activities found. Agents may be starting up...")

    # System metrics
    st.header("💻 System Resources")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        cpu = psutil.cpu_percent(interval=1)
        st.metric("CPU Usage", f"{cpu:.1f}%", delta=f"{cpu - 50:.1f}%")

    with col2:
        memory = psutil.virtual_memory()
        st.metric(
            "Memory Usage",
            f"{memory.percent:.1f}%",
            delta=f"{memory.percent - 80:.1f}%",
        )

    with col3:
        disk = psutil.disk_usage("/")
        st.metric("Disk Usage", f"{disk.percent:.1f}%")

    with col4:
        process_count = len(psutil.pids())
        st.metric("Active Processes", process_count)

    # Auto-refresh
    if st.sidebar.checkbox("Auto Refresh (5s)", value=True):
        time.sleep(5)
        st.rerun()


# Main app
def main():
    # Sidebar
    st.sidebar.header("🎛️ Dashboard Controls")

    if st.sidebar.button("🔄 Refresh Now"):
        st.rerun()

    st.sidebar.markdown("---")

    st.sidebar.markdown(
        """
    ### 🤖 Agent Guide
    
    - **📚 ResearchAgent**: AI research
    - **⚡ OptimizationAgent**: Performance tuning
    - **📊 MonitoringAgent**: System tracking
    - **🛡️ SecurityAgent**: Security scans
    - **🎯 CoordinationAgent**: Tu coordination
    
    ### 📊 Status Indicators
    
    - **🟢 Active**: Recently executed
    - **🟡 Idle**: Waiting for next run
    - **⚫ Unknown**: No recent data
    """
    )

    # Main dashboard
    create_dashboard()


if __name__ == "__main__":
    main()
