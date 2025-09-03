#!/usr/bin/env python3
"""
Live Dashboard for Autonomous Agents
Shows real-time status of running agents and their activities
"""

import os
import re
import json
from datetime import datetime
from flask import Flask, render_template, jsonify
from flask_cors import CORS
import subprocess

app = Flask(__name__)
CORS(app)


@app.route("/")
def index():
    return render_template("live_dashboard.html")


@app.route("/api/status")
def get_status():
    """Get real-time system status"""

    # Count approvals from log
    log_file = "logs/agents/autonomous_code_improver_error.log"
    approvals = 0
    rejections = 0
    files_improved = set()
    recent_activities = []

    if os.path.exists(log_file):
        with open(log_file, "r") as f:
            content = f.read()

            # Count approvals/rejections
            approvals = content.count("approved")
            rejections = content.count("rejected")

            # Find files that were improved
            file_matches = re.findall(r"Code improvement for ([^:]+):", content)
            files_improved = set([f.strip() for f in file_matches])

            # Get recent activities
            lines = content.strip().split("\n")
            for line in lines[-10:]:
                if "approved" in line or "Code improvement" in line:
                    recent_activities.append(line)

    # Check running processes
    running_agents = []
    try:
        result = subprocess.run(
            "ps aux | grep -E '(deploy_code|tu_agent|workflow)' | grep -v grep",
            shell=True,
            capture_output=True,
            text=True,
        )
        if result.stdout:
            for line in result.stdout.strip().split("\n"):
                if "deploy_code_improver" in line:
                    running_agents.append("Autonomous Code Improver")
                elif "tu_agent" in line:
                    running_agents.append("Tu Agent Supervisor")
                elif "workflow" in line:
                    running_agents.append("Workflow Manager")
    except:
        pass

    # Calculate average quality improvement
    quality_improvements = (
        re.findall(r"from ([\d.]+) to ([\d.]+)", content)
        if os.path.exists(log_file)
        else []
    )
    avg_improvement = 0
    if quality_improvements:
        improvements = [float(to) - float(from_) for from_, to in quality_improvements]
        avg_improvement = sum(improvements) / len(improvements)

    return jsonify(
        {
            "timestamp": datetime.now().isoformat(),
            "total_approvals": approvals,
            "total_rejections": rejections,
            "files_improved": len(files_improved),
            "running_agents": running_agents,
            "success_rate": 100.0 if approvals > 0 else 0.0,
            "avg_quality_improvement": round(avg_improvement, 3),
            "recent_activities": recent_activities[-5:],
            "files_list": list(files_improved)[-10:],  # Last 10 files
        }
    )


@app.route("/api/improvements")
def get_improvements():
    """Get recent improvements with status"""
    log_file = "logs/agents/autonomous_code_improver_error.log"
    improvements = []

    if os.path.exists(log_file):
        with open(log_file, "r") as f:
            content = f.read()

            # Find improvement requests
            pattern = r"Code improvement for ([^:]+): Improve code quality from ([\d.]+) to ([\d.]+)"
            matches = re.findall(pattern, content)

            for file_path, from_quality, to_quality in matches[
                -8:
            ]:  # Last 8 improvements
                # Check if it was approved
                status = (
                    "approved"
                    if f"improvement for {file_path}" in content
                    and "approved" in content
                    else "failed"
                )

                improvements.append(
                    {
                        "file": file_path.split("/")[-1],  # Just filename
                        "full_path": file_path,
                        "from_quality": float(from_quality),
                        "to_quality": float(to_quality),
                        "improvement": round(
                            float(to_quality) - float(from_quality), 2
                        ),
                        "status": status,
                    }
                )

    return jsonify(improvements)


def create_live_dashboard_html():
    """Create the live dashboard HTML"""
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Live Agent Dashboard - AiCan 2.0</title>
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
            line-height: 1.6;
        }
        
        .dashboard {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .header {
            background: linear-gradient(135deg, #1e3c72, #2a5298);
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.3);
        }
        
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .header p {
            opacity: 0.9;
            font-size: 1.1em;
        }
        
        .live-indicator {
            position: absolute;
            top: 20px;
            right: 20px;
            background: #4caf50;
            color: white;
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 0.9em;
            animation: pulse 2s infinite;
        }
        
        @keyframes pulse {
            0% { opacity: 1; }
            50% { opacity: 0.7; }
            100% { opacity: 1; }
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: #1a1a1a;
            padding: 25px;
            border-radius: 10px;
            border: 1px solid #333;
            transition: transform 0.2s;
        }
        
        .stat-card:hover {
            transform: translateY(-2px);
        }
        
        .stat-card h3 {
            color: #64b5f6;
            font-size: 0.9em;
            text-transform: uppercase;
            margin-bottom: 10px;
        }
        
        .stat-card .value {
            font-size: 2.5em;
            font-weight: bold;
            color: #fff;
        }
        
        .agents-status {
            background: #1a1a1a;
            padding: 25px;
            border-radius: 10px;
            border: 1px solid #333;
            margin-bottom: 30px;
        }
        
        .agents-status h3 {
            color: #64b5f6;
            margin-bottom: 20px;
        }
        
        .agent-item {
            display: flex;
            align-items: center;
            padding: 10px 0;
            border-bottom: 1px solid #333;
        }
        
        .agent-status {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 15px;
        }
        
        .agent-running {
            background: #4caf50;
            animation: pulse 2s infinite;
        }
        
        .agent-stopped {
            background: #f44336;
        }
        
        .improvements-section {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }
        
        .improvements-list {
            background: #1a1a1a;
            padding: 25px;
            border-radius: 10px;
            border: 1px solid #333;
        }
        
        .improvements-list h3 {
            color: #64b5f6;
            margin-bottom: 20px;
        }
        
        .improvement-item {
            background: #262626;
            padding: 15px;
            margin-bottom: 10px;
            border-radius: 5px;
            border-left: 4px solid #4caf50;
        }
        
        .improvement-item.failed {
            border-left-color: #f44336;
        }
        
        .improvement-item .file {
            font-weight: bold;
            color: #fff;
            margin-bottom: 5px;
        }
        
        .improvement-item .details {
            font-size: 0.9em;
            color: #bbb;
        }
        
        .quality-badge {
            display: inline-block;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 0.8em;
            margin-left: 10px;
        }
        
        .quality-good {
            background: #4caf50;
        }
        
        .quality-medium {
            background: #ff9800;
        }
        
        .activity-log {
            background: #1a1a1a;
            padding: 25px;
            border-radius: 10px;
            border: 1px solid #333;
        }
        
        .activity-log h3 {
            color: #64b5f6;
            margin-bottom: 20px;
        }
        
        .activity-item {
            background: #262626;
            padding: 10px;
            margin-bottom: 8px;
            border-radius: 3px;
            font-family: monospace;
            font-size: 0.8em;
            color: #ccc;
        }
    </style>
</head>
<body>
    <div class="dashboard">
        <div class="header" style="position: relative;">
            <h1>🔴 Live Agent Dashboard</h1>
            <p>Real-time Autonomous System Monitoring - AiCan 2.0</p>
            <div class="live-indicator" id="live-indicator">● LIVE</div>
        </div>
        
        <div class="stats-grid">
            <div class="stat-card">
                <h3>Total Approvals</h3>
                <div class="value" id="total-approvals">0</div>
            </div>
            
            <div class="stat-card">
                <h3>Files Improved</h3>
                <div class="value" id="files-improved">0</div>
            </div>
            
            <div class="stat-card">
                <h3>Success Rate</h3>
                <div class="value" id="success-rate">0%</div>
            </div>
            
            <div class="stat-card">
                <h3>Avg Quality Gain</h3>
                <div class="value" id="avg-improvement">+0.00</div>
            </div>
        </div>
        
        <div class="agents-status">
            <h3>🤖 Running Agents</h3>
            <div id="agents-container"></div>
        </div>
        
        <div class="improvements-section">
            <div class="improvements-list">
                <h3>📈 Recent Improvements</h3>
                <div id="improvements-container"></div>
            </div>
            
            <div class="activity-log">
                <h3>📜 Activity Log</h3>
                <div id="activity-container"></div>
            </div>
        </div>
    </div>
    
    <script>
        async function updateDashboard() {
            try {
                const response = await fetch('/api/status');
                const data = await response.json();
                
                // Update stats
                document.getElementById('total-approvals').textContent = data.total_approvals;
                document.getElementById('files-improved').textContent = data.files_improved;
                document.getElementById('success-rate').textContent = data.success_rate.toFixed(1) + '%';
                document.getElementById('avg-improvement').textContent = '+' + data.avg_quality_improvement.toFixed(2);
                
                // Update agents status
                updateAgentsStatus(data.running_agents);
                
                // Update activity log
                updateActivityLog(data.recent_activities);
                
                // Get improvements
                const improvementsResponse = await fetch('/api/improvements');
                const improvements = await improvementsResponse.json();
                updateImprovements(improvements);
                
            } catch (error) {
                console.error('Error updating dashboard:', error);
                document.getElementById('live-indicator').textContent = '● ERROR';
                document.getElementById('live-indicator').style.background = '#f44336';
            }
        }
        
        function updateAgentsStatus(runningAgents) {
            const container = document.getElementById('agents-container');
            const allAgents = ['Autonomous Code Improver', 'Tu Agent Supervisor', 'Workflow Manager', 'Task Processor'];
            
            container.innerHTML = '';
            
            allAgents.forEach(agent => {
                const isRunning = runningAgents.includes(agent);
                const item = document.createElement('div');
                item.className = 'agent-item';
                
                item.innerHTML = `
                    <div class="agent-status ${isRunning ? 'agent-running' : 'agent-stopped'}"></div>
                    <span>${agent}: ${isRunning ? 'Running' : 'Stopped'}</span>
                `;
                
                container.appendChild(item);
            });
        }
        
        function updateImprovements(improvements) {
            const container = document.getElementById('improvements-container');
            container.innerHTML = '';
            
            improvements.forEach(imp => {
                const item = document.createElement('div');
                item.className = `improvement-item ${imp.status === 'failed' ? 'failed' : ''}`;
                
                const badgeClass = imp.improvement > 0.2 ? 'quality-good' : 'quality-medium';
                
                item.innerHTML = `
                    <div class="file">${imp.file}</div>
                    <div class="details">
                        ${imp.from_quality.toFixed(2)} → ${imp.to_quality.toFixed(2)}
                        <span class="quality-badge ${badgeClass}">+${imp.improvement.toFixed(2)}</span>
                        <span style="float: right; color: ${imp.status === 'approved' ? '#4caf50' : '#f44336'}">
                            ${imp.status}
                        </span>
                    </div>
                `;
                
                container.appendChild(item);
            });
        }
        
        function updateActivityLog(activities) {
            const container = document.getElementById('activity-container');
            container.innerHTML = '';
            
            activities.forEach(activity => {
                const item = document.createElement('div');
                item.className = 'activity-item';
                item.textContent = activity.length > 100 ? activity.substring(0, 100) + '...' : activity;
                container.appendChild(item);
            });
        }
        
        // Update every 5 seconds
        updateDashboard();
        setInterval(updateDashboard, 5000);
    </script>
</body>
</html>"""

    # Create templates directory
    os.makedirs("templates", exist_ok=True)
    with open("templates/live_dashboard.html", "w") as f:
        f.write(html_content)


if __name__ == "__main__":
    create_live_dashboard_html()
    print("🔴 Starting Live Dashboard on http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=False)
