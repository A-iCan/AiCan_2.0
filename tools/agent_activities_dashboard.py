#!/usr/bin/env python3
"""
Agent Activities Dashboard
Real-time monitoring of all agent activities, interactions, and workflows
"""

import os
import re
import json
import subprocess
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify
from flask_cors import CORS
from collections import defaultdict, deque
import time

app = Flask(__name__)
CORS(app)

# Store recent activities in memory
recent_activities = deque(maxlen=100)
agent_metrics = {}


@app.route("/")
def index():
    return render_template("agent_activities.html")


@app.route("/api/agent_status")
def get_agent_status():
    """Get detailed status of all agents"""
    agents = {
        "Autonomous Code Improver": {
            "process_pattern": "deploy_code_improver",
            "log_file": "logs/agents/code_improver_active.log",
            "status": "stopped",
            "pid": None,
            "activities": 0,
            "last_activity": None,
        },
        "Tu Agent Supervisor": {
            "process_pattern": "tu_agent",
            "log_file": "logs/agents/tu_supervisor.log",
            "status": "stopped",
            "pid": None,
            "activities": 0,
            "last_activity": None,
        },
        "Workflow Manager": {
            "process_pattern": "workflow",
            "log_file": "logs/agents/workflow_manager.log",
            "status": "stopped",
            "pid": None,
            "activities": 0,
            "last_activity": None,
        },
        "Task Processor": {
            "process_pattern": "task_processor",
            "log_file": "logs/agents/task_processor.log",
            "status": "stopped",
            "pid": None,
            "activities": 0,
            "last_activity": None,
        },
    }

    # Check running processes
    try:
        result = subprocess.run(
            "ps aux | grep -E '(deploy_code|tu_agent|workflow|task_processor)' | grep -v grep",
            shell=True,
            capture_output=True,
            text=True,
        )
        if result.stdout:
            for line in result.stdout.strip().split("\n"):
                parts = line.split()
                if len(parts) > 1:
                    pid = parts[1]
                    cmd = " ".join(parts[10:])

                    for agent_name, agent_info in agents.items():
                        if agent_info["process_pattern"] in cmd:
                            agent_info["status"] = "running"
                            agent_info["pid"] = pid
    except:
        pass

    # Check log activities
    for agent_name, agent_info in agents.items():
        if os.path.exists(agent_info["log_file"]):
            try:
                with open(agent_info["log_file"], "r") as f:
                    lines = f.readlines()
                    if lines:
                        agent_info["activities"] = len(lines)
                        # Get last activity timestamp
                        for line in reversed(lines):
                            if line.strip():
                                timestamp_match = re.match(
                                    r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", line
                                )
                                if timestamp_match:
                                    agent_info["last_activity"] = timestamp_match.group(
                                        1
                                    )
                                    break
            except:
                pass

    return jsonify({"timestamp": datetime.now().isoformat(), "agents": agents})


@app.route("/api/agent_interactions")
def get_agent_interactions():
    """Get recent agent interactions and communications"""
    interactions = []

    # Parse the main log for interactions
    log_file = "logs/agents/code_improver_active.log"
    if os.path.exists(log_file):
        try:
            with open(log_file, "r") as f:
                lines = f.readlines()

                for line in lines[-50:]:  # Last 50 lines
                    if any(
                        keyword in line
                        for keyword in ["approved", "rejected", "request", "Task"]
                    ):
                        timestamp_match = re.match(
                            r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", line
                        )
                        timestamp = (
                            timestamp_match.group(1) if timestamp_match else "Unknown"
                        )

                        # Determine interaction type
                        if "Approval request" in line:
                            match = re.search(
                                r"from (\w+).*Code improvement for ([^:]+)", line
                            )
                            if match:
                                interactions.append(
                                    {
                                        "timestamp": timestamp,
                                        "type": "approval_request",
                                        "from_agent": match.group(1),
                                        "to_agent": "tu_agent_supervisor",
                                        "file": match.group(2),
                                        "action": "Code Improvement Request",
                                        "status": "pending",
                                    }
                                )

                        elif "Tu Agent decision" in line:
                            if "approved" in line:
                                interactions.append(
                                    {
                                        "timestamp": timestamp,
                                        "type": "approval_response",
                                        "from_agent": "tu_agent_supervisor",
                                        "to_agent": "autonomous_code_improver",
                                        "action": "Approval Granted",
                                        "status": "approved",
                                    }
                                )

                        elif "approved by Tu Agent" in line:
                            task_match = re.search(r"Task (\w+) approved", line)
                            if task_match:
                                interactions.append(
                                    {
                                        "timestamp": timestamp,
                                        "type": "task_execution",
                                        "from_agent": "tu_agent_supervisor",
                                        "to_agent": "autonomous_code_improver",
                                        "task_id": task_match.group(1),
                                        "action": "Task Execution Approved",
                                        "status": "executing",
                                    }
                                )
        except:
            pass

    return jsonify(
        {
            "interactions": interactions[-20:],  # Last 20 interactions
            "total_interactions": len(interactions),
        }
    )


@app.route("/api/workflow_status")
def get_workflow_status():
    """Get current workflow and task status"""
    workflow_data = {
        "active_workflows": 0,
        "pending_tasks": 0,
        "completed_tasks": 0,
        "failed_tasks": 0,
        "current_tasks": [],
    }

    # Check task directories
    task_dirs = {
        "pending": "tasks/pending",
        "processed": "tasks/processed",
        "approved": "tasks/approved",
        "rejected": "tasks/rejected",
    }

    for status, path in task_dirs.items():
        if os.path.exists(path):
            count = len(list(os.listdir(path)))
            if status == "pending":
                workflow_data["pending_tasks"] = count
            elif status in ["processed", "approved"]:
                workflow_data["completed_tasks"] += count
            elif status == "rejected":
                workflow_data["failed_tasks"] = count

    # Get current active tasks from logs
    log_file = "logs/agents/code_improver_active.log"
    if os.path.exists(log_file):
        try:
            with open(log_file, "r") as f:
                content = f.read()

                # Find currently processing files
                processing_pattern = r"File ([^n]+) needs improvement: score=([\d.]+)"
                matches = re.findall(processing_pattern, content)

                current_tasks = []
                for file_path, score in matches[-10:]:  # Last 10
                    current_tasks.append(
                        {
                            "file": file_path.strip(),
                            "current_score": float(score),
                            "target_score": 0.90,
                            "status": "processing",
                        }
                    )

                workflow_data["current_tasks"] = current_tasks
                workflow_data["active_workflows"] = len(current_tasks)
        except:
            pass

    return jsonify(workflow_data)


@app.route("/api/performance_metrics")
def get_performance_metrics():
    """Get agent performance metrics"""
    metrics = {
        "approval_rate": 100.0,
        "avg_response_time": 0.5,
        "throughput": 0,
        "error_rate": 0.0,
        "uptime": {},
        "quality_improvements": [],
    }

    log_file = "logs/agents/code_improver_active.log"
    if os.path.exists(log_file):
        try:
            with open(log_file, "r") as f:
                content = f.read()

                # Calculate metrics
                approvals = content.count("approved")
                rejections = content.count("rejected")
                total_requests = approvals + rejections

                if total_requests > 0:
                    metrics["approval_rate"] = (approvals / total_requests) * 100

                # Find quality improvements
                quality_pattern = r"from ([\d.]+) to ([\d.]+)"
                quality_matches = re.findall(quality_pattern, content)

                improvements = []
                for from_score, to_score in quality_matches[-20:]:
                    improvement = float(to_score) - float(from_score)
                    improvements.append(
                        {
                            "from": float(from_score),
                            "to": float(to_score),
                            "improvement": round(improvement, 2),
                        }
                    )

                metrics["quality_improvements"] = improvements

                if improvements:
                    avg_improvement = sum(
                        imp["improvement"] for imp in improvements
                    ) / len(improvements)
                    metrics["avg_quality_gain"] = round(avg_improvement, 3)
        except:
            pass

    return jsonify(metrics)


@app.route("/api/live_feed")
def get_live_feed():
    """Get live activity feed"""
    feed = []

    log_file = "logs/agents/code_improver_active.log"
    if os.path.exists(log_file):
        try:
            with open(log_file, "r") as f:
                lines = f.readlines()

                for line in lines[-15:]:  # Last 15 activities
                    if line.strip():
                        timestamp_match = re.match(
                            r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", line
                        )
                        timestamp = (
                            timestamp_match.group(1) if timestamp_match else "Unknown"
                        )

                        # Categorize activity
                        activity_type = "info"
                        if "approved" in line:
                            activity_type = "success"
                        elif "rejected" in line:
                            activity_type = "error"
                        elif "needs improvement" in line:
                            activity_type = "warning"
                        elif "Task" in line:
                            activity_type = "task"

                        feed.append(
                            {
                                "timestamp": timestamp,
                                "type": activity_type,
                                "message": line.strip()[:150]
                                + ("..." if len(line.strip()) > 150 else ""),
                                "full_message": line.strip(),
                            }
                        )
        except:
            pass

    return jsonify({"feed": feed, "last_update": datetime.now().isoformat()})


def create_agent_activities_html():
    """Create the agent activities dashboard HTML"""
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Agent Activities Dashboard - AiCan 2.0</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0a0a0a;
            color: #e0e0e0;
            line-height: 1.4;
        }
        
        .dashboard {
            max-width: 1600px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .header {
            background: linear-gradient(135deg, #2196F3, #21CBF3);
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
            position: relative;
        }
        
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .live-indicator {
            position: absolute;
            top: 20px;
            right: 20px;
            background: #4CAF50;
            color: white;
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 0.9em;
            animation: pulse 2s infinite;
        }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.7; }
        }
        
        .main-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .agent-status-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .card {
            background: #1a1a1a;
            border: 1px solid #333;
            border-radius: 10px;
            padding: 25px;
            transition: transform 0.2s;
        }
        
        .card:hover {
            transform: translateY(-2px);
        }
        
        .card h3 {
            color: #64B5F6;
            margin-bottom: 20px;
            font-size: 1.2em;
        }
        
        .agent-card {
            position: relative;
        }
        
        .agent-status {
            display: flex;
            align-items: center;
            margin-bottom: 15px;
        }
        
        .status-dot {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 10px;
        }
        
        .status-running {
            background: #4CAF50;
            animation: pulse 2s infinite;
        }
        
        .status-stopped {
            background: #F44336;
        }
        
        .agent-info {
            font-size: 0.9em;
            color: #bbb;
        }
        
        .interaction-item {
            background: #262626;
            padding: 12px;
            margin-bottom: 8px;
            border-radius: 5px;
            border-left: 4px solid #2196F3;
            font-size: 0.9em;
        }
        
        .interaction-approved {
            border-left-color: #4CAF50;
        }
        
        .interaction-request {
            border-left-color: #FF9800;
        }
        
        .interaction-task {
            border-left-color: #9C27B0;
        }
        
        .interaction-time {
            color: #888;
            font-size: 0.8em;
        }
        
        .workflow-stats {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 15px;
            margin-bottom: 20px;
        }
        
        .stat-item {
            text-align: center;
            padding: 15px;
            background: #262626;
            border-radius: 5px;
        }
        
        .stat-value {
            font-size: 1.8em;
            font-weight: bold;
            color: #4CAF50;
        }
        
        .stat-label {
            font-size: 0.9em;
            color: #bbb;
            margin-top: 5px;
        }
        
        .current-tasks {
            max-height: 300px;
            overflow-y: auto;
        }
        
        .task-item {
            background: #262626;
            padding: 10px;
            margin-bottom: 8px;
            border-radius: 5px;
            border-left: 3px solid #2196F3;
        }
        
        .task-file {
            font-weight: bold;
            margin-bottom: 5px;
        }
        
        .task-progress {
            display: flex;
            justify-content: space-between;
            font-size: 0.9em;
            color: #bbb;
        }
        
        .performance-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }
        
        .metric-card {
            background: #262626;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }
        
        .metric-value {
            font-size: 2em;
            font-weight: bold;
            color: #4CAF50;
        }
        
        .metric-label {
            color: #bbb;
            margin-top: 8px;
        }
        
        .live-feed {
            height: 400px;
            overflow-y: auto;
            background: #1a1a1a;
            border: 1px solid #333;
            border-radius: 8px;
            padding: 15px;
        }
        
        .feed-item {
            margin-bottom: 10px;
            padding: 8px;
            border-radius: 4px;
            font-family: monospace;
            font-size: 0.85em;
        }
        
        .feed-success {
            background: rgba(76, 175, 80, 0.1);
            border-left: 3px solid #4CAF50;
        }
        
        .feed-error {
            background: rgba(244, 67, 54, 0.1);
            border-left: 3px solid #F44336;
        }
        
        .feed-warning {
            background: rgba(255, 152, 0, 0.1);
            border-left: 3px solid #FF9800;
        }
        
        .feed-task {
            background: rgba(156, 39, 176, 0.1);
            border-left: 3px solid #9C27B0;
        }
        
        .feed-info {
            background: rgba(33, 150, 243, 0.1);
            border-left: 3px solid #2196F3;
        }
        
        .feed-time {
            color: #666;
            font-size: 0.8em;
        }
        
        .bottom-grid {
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 20px;
        }
        
        .scrollable {
            max-height: 350px;
            overflow-y: auto;
        }
        
        .scrollable::-webkit-scrollbar {
            width: 6px;
        }
        
        .scrollable::-webkit-scrollbar-track {
            background: #2a2a2a;
        }
        
        .scrollable::-webkit-scrollbar-thumb {
            background: #555;
            border-radius: 3px;
        }
    </style>
</head>
<body>
    <div class="dashboard">
        <div class="header">
            <h1>🤖 Agent Activities Dashboard</h1>
            <p>Real-time monitoring of autonomous agent interactions and workflows</p>
            <div class="live-indicator" id="live-indicator">● LIVE</div>
        </div>
        
        <!-- Agent Status Grid -->
        <div class="agent-status-grid">
            <div class="card agent-card">
                <h3>🔧 Autonomous Code Improver</h3>
                <div class="agent-status">
                    <div class="status-dot" id="code-improver-status"></div>
                    <span id="code-improver-name">Initializing...</span>
                </div>
                <div class="agent-info">
                    <div>PID: <span id="code-improver-pid">-</span></div>
                    <div>Activities: <span id="code-improver-activities">0</span></div>
                    <div>Last Activity: <span id="code-improver-last">Never</span></div>
                </div>
            </div>
            
            <div class="card agent-card">
                <h3>🛡️ Tu Agent Supervisor</h3>
                <div class="agent-status">
                    <div class="status-dot" id="tu-agent-status"></div>
                    <span id="tu-agent-name">Initializing...</span>
                </div>
                <div class="agent-info">
                    <div>PID: <span id="tu-agent-pid">-</span></div>
                    <div>Activities: <span id="tu-agent-activities">0</span></div>
                    <div>Last Activity: <span id="tu-agent-last">Never</span></div>
                </div>
            </div>
            
            <div class="card agent-card">
                <h3>⚡ Workflow Manager</h3>
                <div class="agent-status">
                    <div class="status-dot" id="workflow-status"></div>
                    <span id="workflow-name">Initializing...</span>
                </div>
                <div class="agent-info">
                    <div>PID: <span id="workflow-pid">-</span></div>
                    <div>Activities: <span id="workflow-activities">0</span></div>
                    <div>Last Activity: <span id="workflow-last">Never</span></div>
                </div>
            </div>
            
            <div class="card agent-card">
                <h3>📋 Task Processor</h3>
                <div class="agent-status">
                    <div class="status-dot" id="task-processor-status"></div>
                    <span id="task-processor-name">Initializing...</span>
                </div>
                <div class="agent-info">
                    <div>PID: <span id="task-processor-pid">-</span></div>
                    <div>Activities: <span id="task-processor-activities">0</span></div>
                    <div>Last Activity: <span id="task-processor-last">Never</span></div>
                </div>
            </div>
        </div>
        
        <!-- Main Content Grid -->
        <div class="main-grid">
            <!-- Agent Interactions -->
            <div class="card">
                <h3>🔄 Recent Agent Interactions</h3>
                <div class="scrollable" id="interactions-container">
                    <div class="interaction-item">Loading...</div>
                </div>
            </div>
            
            <!-- Performance Metrics -->
            <div class="card">
                <h3>📊 Performance Metrics</h3>
                <div class="performance-grid">
                    <div class="metric-card">
                        <div class="metric-value" id="approval-rate">100%</div>
                        <div class="metric-label">Approval Rate</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value" id="avg-response">0.5s</div>
                        <div class="metric-label">Avg Response</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value" id="quality-gain">+0.21</div>
                        <div class="metric-label">Avg Quality Gain</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value" id="error-rate">0%</div>
                        <div class="metric-label">Error Rate</div>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Workflow Status -->
        <div class="card">
            <h3>🔄 Workflow Status</h3>
            <div class="workflow-stats">
                <div class="stat-item">
                    <div class="stat-value" id="active-workflows">0</div>
                    <div class="stat-label">Active Workflows</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value" id="pending-tasks">0</div>
                    <div class="stat-label">Pending Tasks</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value" id="completed-tasks">0</div>
                    <div class="stat-label">Completed Tasks</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value" id="failed-tasks">0</div>
                    <div class="stat-label">Failed Tasks</div>
                </div>
            </div>
            
            <h4 style="color: #64B5F6; margin: 20px 0 10px 0;">Current Tasks</h4>
            <div class="current-tasks scrollable" id="current-tasks">
                <div class="task-item">Loading current tasks...</div>
            </div>
        </div>
        
        <!-- Bottom Grid -->
        <div class="bottom-grid">
            <!-- Live Activity Feed -->
            <div class="card">
                <h3>📡 Live Activity Feed</h3>
                <div class="live-feed" id="live-feed">
                    <div class="feed-item feed-info">Connecting to live feed...</div>
                </div>
            </div>
            
            <!-- Quick Stats -->
            <div class="card">
                <h3>⚡ Quick Stats</h3>
                <div style="space-y: 15px;">
                    <div style="margin-bottom: 15px;">
                        <strong>System Uptime:</strong> <span id="system-uptime">Calculating...</span>
                    </div>
                    <div style="margin-bottom: 15px;">
                        <strong>Total Interactions:</strong> <span id="total-interactions">0</span>
                    </div>
                    <div style="margin-bottom: 15px;">
                        <strong>Files Processed:</strong> <span id="files-processed">0</span>
                    </div>
                    <div style="margin-bottom: 15px;">
                        <strong>Chain of Command:</strong><br>
                        <small style="color: #bbb;">Claude Code → Tu Agent → Execution</small>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        // Update functions
        async function updateAgentStatus() {
            try {
                const response = await fetch('/api/agent_status');
                const data = await response.json();
                
                Object.entries(data.agents).forEach(([name, agent]) => {
                    const safeName = name.toLowerCase().replace(/\s+/g, '-');
                    
                    const statusDot = document.getElementById(`${safeName}-status`);
                    const nameSpan = document.getElementById(`${safeName}-name`);
                    const pidSpan = document.getElementById(`${safeName}-pid`);
                    const activitiesSpan = document.getElementById(`${safeName}-activities`);
                    const lastSpan = document.getElementById(`${safeName}-last`);
                    
                    if (statusDot) {
                        statusDot.className = `status-dot status-${agent.status}`;
                    }
                    if (nameSpan) {
                        nameSpan.textContent = agent.status === 'running' ? 'Running' : 'Stopped';
                    }
                    if (pidSpan) {
                        pidSpan.textContent = agent.pid || '-';
                    }
                    if (activitiesSpan) {
                        activitiesSpan.textContent = agent.activities;
                    }
                    if (lastSpan) {
                        lastSpan.textContent = agent.last_activity || 'Never';
                    }
                });
                
            } catch (error) {
                console.error('Error updating agent status:', error);
            }
        }
        
        async function updateInteractions() {
            try {
                const response = await fetch('/api/agent_interactions');
                const data = await response.json();
                
                const container = document.getElementById('interactions-container');
                container.innerHTML = '';
                
                data.interactions.forEach(interaction => {
                    const item = document.createElement('div');
                    item.className = `interaction-item interaction-${interaction.type}`;
                    
                    item.innerHTML = `
                        <div>${interaction.action}</div>
                        <div class="interaction-time">${interaction.timestamp} | ${interaction.from_agent} → ${interaction.to_agent}</div>
                    `;
                    
                    container.appendChild(item);
                });
                
                document.getElementById('total-interactions').textContent = data.total_interactions;
                
            } catch (error) {
                console.error('Error updating interactions:', error);
            }
        }
        
        async function updateWorkflowStatus() {
            try {
                const response = await fetch('/api/workflow_status');
                const data = await response.json();
                
                document.getElementById('active-workflows').textContent = data.active_workflows;
                document.getElementById('pending-tasks').textContent = data.pending_tasks;
                document.getElementById('completed-tasks').textContent = data.completed_tasks;
                document.getElementById('failed-tasks').textContent = data.failed_tasks;
                
                const tasksContainer = document.getElementById('current-tasks');
                tasksContainer.innerHTML = '';
                
                if (data.current_tasks.length === 0) {
                    tasksContainer.innerHTML = '<div class="task-item">No active tasks</div>';
                } else {
                    data.current_tasks.forEach(task => {
                        const item = document.createElement('div');
                        item.className = 'task-item';
                        
                        item.innerHTML = `
                            <div class="task-file">${task.file}</div>
                            <div class="task-progress">
                                <span>Score: ${task.current_score} → ${task.target_score}</span>
                                <span>${task.status}</span>
                            </div>
                        `;
                        
                        tasksContainer.appendChild(item);
                    });
                }
                
            } catch (error) {
                console.error('Error updating workflow status:', error);
            }
        }
        
        async function updatePerformanceMetrics() {
            try {
                const response = await fetch('/api/performance_metrics');
                const data = await response.json();
                
                document.getElementById('approval-rate').textContent = data.approval_rate.toFixed(1) + '%';
                document.getElementById('avg-response').textContent = data.avg_response_time + 's';
                document.getElementById('error-rate').textContent = data.error_rate.toFixed(1) + '%';
                
                if (data.avg_quality_gain !== undefined) {
                    document.getElementById('quality-gain').textContent = '+' + data.avg_quality_gain.toFixed(2);
                }
                
            } catch (error) {
                console.error('Error updating performance metrics:', error);
            }
        }
        
        async function updateLiveFeed() {
            try {
                const response = await fetch('/api/live_feed');
                const data = await response.json();
                
                const feedContainer = document.getElementById('live-feed');
                feedContainer.innerHTML = '';
                
                data.feed.forEach(item => {
                    const feedItem = document.createElement('div');
                    feedItem.className = `feed-item feed-${item.type}`;
                    
                    feedItem.innerHTML = `
                        <div class="feed-time">${item.timestamp}</div>
                        <div>${item.message}</div>
                    `;
                    
                    feedContainer.appendChild(feedItem);
                });
                
                // Auto-scroll to bottom
                feedContainer.scrollTop = feedContainer.scrollHeight;
                
            } catch (error) {
                console.error('Error updating live feed:', error);
            }
        }
        
        // Initialize and start updates
        function startUpdates() {
            updateAgentStatus();
            updateInteractions();
            updateWorkflowStatus();
            updatePerformanceMetrics();
            updateLiveFeed();
            
            // Set up intervals
            setInterval(updateAgentStatus, 5000);
            setInterval(updateInteractions, 3000);
            setInterval(updateWorkflowStatus, 10000);
            setInterval(updatePerformanceMetrics, 15000);
            setInterval(updateLiveFeed, 2000);
        }
        
        // Start when page loads
        document.addEventListener('DOMContentLoaded', startUpdates);
    </script>
</body>
</html>"""

    # Create templates directory
    os.makedirs("templates", exist_ok=True)
    with open("templates/agent_activities.html", "w") as f:
        f.write(html_content)


if __name__ == "__main__":
    create_agent_activities_html()
    print("🤖 Starting Agent Activities Dashboard on http://localhost:5002")
    app.run(host="0.0.0.0", port=5002, debug=False)
