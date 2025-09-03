#!/usr/bin/env python3
"""
AiCan 2.0 Agent Dashboard - Apple Design Language
Clean, minimalist interface inspired by Apple's design principles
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
    page_title="AiCan Agents",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Apple-inspired CSS
st.markdown(
    """
<style>
    /* Import SF Pro font or fallback to system fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    /* Global styles */
    * {
        font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text', 'Inter', sans-serif;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Main container */
    .main {
        padding: 0;
        max-width: 100%;
    }
    
    /* Hero section */
    .hero-section {
        text-align: center;
        padding: 60px 20px 40px;
        background: linear-gradient(180deg, rgba(0,0,0,0) 0%, rgba(0,0,0,0.02) 100%);
    }
    
    .hero-title {
        font-size: 56px;
        font-weight: 600;
        letter-spacing: -0.015em;
        margin: 0;
        background: linear-gradient(180deg, #1d1d1f 0%, #86868b 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    .hero-subtitle {
        font-size: 28px;
        font-weight: 400;
        color: #86868b;
        margin-top: 8px;
        letter-spacing: -0.01em;
    }
    
    /* Tu Status Badge */
    .tu-badge {
        display: inline-flex;
        align-items: center;
        gap: 12px;
        background: #000000;
        color: #ffffff;
        padding: 12px 24px;
        border-radius: 980px;
        font-size: 17px;
        font-weight: 500;
        margin: 32px auto;
        box-shadow: 0 4px 16px rgba(0,0,0,0.1);
    }
    
    .tu-badge-icon {
        width: 24px;
        height: 24px;
        background: #0071e3;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    
    /* Agent cards - Apple Card style */
    .agent-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
        gap: 20px;
        padding: 0 20px;
        margin-bottom: 60px;
    }
    
    .agent-card {
        background: #ffffff;
        border-radius: 18px;
        padding: 32px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        transition: all 0.3s cubic-bezier(0.25, 0.46, 0.45, 0.94);
        border: 1px solid rgba(0,0,0,0.04);
        position: relative;
        overflow: hidden;
    }
    
    .agent-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 12px 32px rgba(0,0,0,0.12);
    }
    
    .agent-card-header {
        display: flex;
        align-items: center;
        gap: 16px;
        margin-bottom: 24px;
    }
    
    .agent-icon {
        font-size: 40px;
        width: 64px;
        height: 64px;
        display: flex;
        align-items: center;
        justify-content: center;
        background: #f5f5f7;
        border-radius: 16px;
    }
    
    .agent-name {
        font-size: 24px;
        font-weight: 600;
        color: #1d1d1f;
        letter-spacing: -0.01em;
    }
    
    .agent-status {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 12px;
        border-radius: 980px;
        font-size: 13px;
        font-weight: 500;
        margin-top: 4px;
    }
    
    .status-active {
        background: #34c759;
        color: white;
    }
    
    .status-idle {
        background: #ff9500;
        color: white;
    }
    
    .agent-metric {
        margin-top: 20px;
    }
    
    .metric-label {
        font-size: 13px;
        font-weight: 500;
        color: #86868b;
        text-transform: uppercase;
        letter-spacing: 0.02em;
        margin-bottom: 4px;
    }
    
    .metric-value {
        font-size: 21px;
        font-weight: 600;
        color: #1d1d1f;
    }
    
    .agent-activity {
        margin-top: 20px;
        padding-top: 20px;
        border-top: 1px solid #f5f5f7;
        font-size: 15px;
        color: #515154;
        line-height: 1.5;
    }
    
    /* Performance section */
    .performance-section {
        background: #f5f5f7;
        padding: 60px 20px;
        margin-top: 60px;
    }
    
    .section-title {
        font-size: 40px;
        font-weight: 600;
        text-align: center;
        margin-bottom: 40px;
        color: #1d1d1f;
        letter-spacing: -0.01em;
    }
    
    /* System metrics */
    .metrics-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 20px;
        max-width: 1200px;
        margin: 0 auto 40px;
    }
    
    .metric-card {
        background: white;
        padding: 24px;
        border-radius: 12px;
        text-align: center;
    }
    
    .metric-icon {
        font-size: 32px;
        margin-bottom: 12px;
    }
    
    .metric-title {
        font-size: 13px;
        font-weight: 600;
        color: #86868b;
        text-transform: uppercase;
        letter-spacing: 0.02em;
        margin-bottom: 8px;
    }
    
    .metric-main {
        font-size: 34px;
        font-weight: 600;
        color: #1d1d1f;
        line-height: 1;
    }
    
    .metric-sub {
        font-size: 17px;
        color: #86868b;
        margin-top: 4px;
    }
    
    /* Dark mode adjustments */
    @media (prefers-color-scheme: dark) {
        .hero-section {
            background: linear-gradient(180deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.02) 100%);
        }
        
        .hero-title {
            background: linear-gradient(180deg, #f5f5f7 0%, #86868b 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        
        .agent-card, .metric-card {
            background: #1d1d1f;
            border-color: rgba(255,255,255,0.08);
        }
        
        .agent-name, .metric-main {
            color: #f5f5f7;
        }
        
        .agent-icon {
            background: #2c2c2e;
        }
        
        .performance-section {
            background: #000000;
        }
        
        .section-title {
            color: #f5f5f7;
        }
        
        .agent-activity {
            color: #a1a1a6;
            border-top-color: #2c2c2e;
        }
    }
    
    /* Smooth transitions */
    * {
        transition: background-color 0.3s ease, color 0.3s ease;
    }
    
    /* Remove Streamlit's default padding */
    .block-container {
        padding: 0;
        max-width: 100%;
    }
</style>
""",
    unsafe_allow_html=True,
)


class AgentMonitor:
    def __init__(self):
        self.log_file = "autonomous_agents_simple.log"
        self.tu_status_file = (
            "/Users/nguythe/AgentsToolkitProjects/[A]iCan/tu_health_status.json"
        )
        self.agents = {
            "ResearchAgent": {"icon": "📚", "interval": 300},
            "OptimizationAgent": {"icon": "⚡", "interval": 600},
            "MonitoringAgent": {"icon": "📊", "interval": 60},
            "SecurityAgent": {"icon": "🛡️", "interval": 120},
            "CoordinationAgent": {"icon": "🎯", "interval": 180},
        }
        self.activity_history = {name: deque(maxlen=10) for name in self.agents.keys()}

    def parse_log_line(self, line):
        pattern = (
            r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),\d+ - .* - (?:INFO|WARNING) - (.+)"
        )
        match = re.match(pattern, line)
        if match:
            timestamp = datetime.strptime(match.group(1), "%Y-%m-%d %H:%M:%S")
            message = match.group(2)
            for agent in self.agents.keys():
                if agent in message:
                    return {"timestamp": timestamp, "agent": agent, "message": message}
        return None

    def get_recent_activities(self):
        if not Path(self.log_file).exists():
            return []

        activities = []
        with open(self.log_file, "r") as f:
            lines = f.readlines()[-100:]

        for line in lines:
            activity = self.parse_log_line(line.strip())
            if activity:
                activities.append(activity)
                agent = activity["agent"]
                if agent in self.activity_history:
                    self.activity_history[agent].append(activity)

        return activities

    def get_agent_status(self, agent_name):
        if agent_name in self.activity_history and self.activity_history[agent_name]:
            last_activity = self.activity_history[agent_name][-1]
            time_since = (datetime.now() - last_activity["timestamp"]).total_seconds()

            if time_since < self.agents[agent_name]["interval"] * 1.5:
                return "active", last_activity["message"], last_activity["timestamp"]
            else:
                return "idle", f"Waiting for next cycle", last_activity["timestamp"]

        return "inactive", "No recent activity", None

    def get_tu_status(self):
        try:
            with open(self.tu_status_file, "r") as f:
                return json.load(f)
        except:
            return None


def main():
    monitor = AgentMonitor()
    monitor.get_recent_activities()

    # Hero Section
    st.markdown(
        """
    <div class="hero-section">
        <h1 class="hero-title">AiCan Agents</h1>
        <p class="hero-subtitle">Autonomous intelligence at work.</p>
    </div>
    """,
        unsafe_allow_html=True,
    )

    # Tu Status Badge
    tu_status = monitor.get_tu_status()
    if tu_status:
        tu_data = tu_status.get("tu_status", {})
        quantum = tu_status.get("quantum_agents", {})

        st.markdown(
            f"""
        <div style="text-align: center;">
            <div class="tu-badge">
                <div class="tu-badge-icon">🧠</div>
                <span>Tu System • IQ {tu_data.get('iq_level', 'Unknown')} • {quantum.get('active', 0)} Quantum Agents Active</span>
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    # Agent Cards Grid
    st.markdown('<div class="agent-grid">', unsafe_allow_html=True)

    cols = st.columns(3)
    for idx, (agent_name, agent_info) in enumerate(monitor.agents.items()):
        with cols[idx % 3]:
            status, message, last_time = monitor.get_agent_status(agent_name)
            status_class = "status-active" if status == "active" else "status-idle"

            # Clean the message
            clean_message = (
                message.replace(f"{agent_info['icon']} ", "")
                .replace(agent_name, "")
                .strip()
            )
            if clean_message.startswith(": "):
                clean_message = clean_message[2:]

            st.markdown(
                f"""
            <div class="agent-card">
                <div class="agent-card-header">
                    <div class="agent-icon">{agent_info['icon']}</div>
                    <div>
                        <div class="agent-name">{agent_name.replace('Agent', '')}</div>
                        <div class="agent-status {status_class}">
                            <span style="width: 8px; height: 8px; background: currentColor; border-radius: 50%; display: inline-block;"></span>
                            {status.title()}
                        </div>
                    </div>
                </div>
                
                <div class="agent-metric">
                    <div class="metric-label">Interval</div>
                    <div class="metric-value">Every {agent_info['interval'] // 60} min</div>
                </div>
                
                <div class="agent-activity">
                    {clean_message}
                    {f'<br><small style="color: #86868b;">Last run: {last_time.strftime("%H:%M:%S")}</small>' if last_time else ''}
                </div>
            </div>
            """,
                unsafe_allow_html=True,
            )

    st.markdown("</div>", unsafe_allow_html=True)

    # Performance Section
    st.markdown(
        """
    <div class="performance-section">
        <h2 class="section-title">System Performance</h2>
    </div>
    """,
        unsafe_allow_html=True,
    )

    # System Metrics
    cpu = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    metrics_html = f"""
    <div class="metrics-grid">
        <div class="metric-card">
            <div class="metric-icon">💻</div>
            <div class="metric-title">CPU</div>
            <div class="metric-main">{cpu:.0f}%</div>
            <div class="metric-sub">Usage</div>
        </div>
        
        <div class="metric-card">
            <div class="metric-icon">🧠</div>
            <div class="metric-title">Memory</div>
            <div class="metric-main">{memory.percent:.0f}%</div>
            <div class="metric-sub">{memory.available / (1024**3):.1f}GB free</div>
        </div>
        
        <div class="metric-card">
            <div class="metric-icon">💾</div>
            <div class="metric-title">Storage</div>
            <div class="metric-main">{disk.percent:.0f}%</div>
            <div class="metric-sub">Used</div>
        </div>
        
        <div class="metric-card">
            <div class="metric-icon">⚡</div>
            <div class="metric-title">Agents</div>
            <div class="metric-main">5</div>
            <div class="metric-sub">Active</div>
        </div>
    </div>
    """

    st.markdown(metrics_html, unsafe_allow_html=True)

    # Auto-refresh
    time.sleep(5)
    st.rerun()


if __name__ == "__main__":
    # Remove Streamlit's default menu and footer
    hide_streamlit_style = """
    <style>
    div[data-testid="stToolbar"] {
        visibility: hidden;
        height: 0%;
        position: fixed;
    }
    div[data-testid="stDecoration"] {
        visibility: hidden;
        height: 0%;
        position: fixed;
    }
    div[data-testid="stStatusWidget"] {
        visibility: hidden;
        height: 0%;
        position: fixed;
    }
    #MainMenu {
        visibility: hidden;
        height: 0%;
    }
    header {
        visibility: hidden;
        height: 0%;
    }
    footer {
        visibility: hidden;
        height: 0%;
    }
    </style>
    """
    st.markdown(hide_streamlit_style, unsafe_allow_html=True)

    main()
