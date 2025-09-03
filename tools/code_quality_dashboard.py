#!/usr/bin/env python3
"""
Code Quality Dashboard
Real-time monitoring dashboard for autonomous code improvements
"""

import asyncio
import json
from datetime import datetime
from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import sys
from pathlib import Path
import logging

# Add project to path
sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import create_tu_agent_supervisor
from aican.agents.autonomous_code_improver import AutonomousCodeImprover

app = Flask(__name__)
CORS(app)

# Global references
tu_agent = None
code_improver = None


@app.route("/")
def index():
    """Serve the main dashboard"""
    return render_template("code_quality_dashboard.html")


@app.route("/api/status")
def get_status():
    """Get current system status"""
    if not code_improver:
        return jsonify({"error": "System not initialized"}), 503

    status = code_improver.get_status()

    # Add timestamp
    status["timestamp"] = datetime.now().isoformat()

    # Add Tu Agent metrics
    if tu_agent:
        tu_metrics = tu_agent.get_approval_metrics()
        status["tu_agent_metrics"] = tu_metrics

    return jsonify(status)


@app.route("/api/metrics/<file_path>")
def get_file_metrics(file_path):
    """Get metrics for a specific file"""
    if not code_improver:
        return jsonify({"error": "System not initialized"}), 503

    # Decode file path
    file_path = request.args.get("path", file_path)

    if file_path in code_improver.code_metrics:
        metrics = code_improver.code_metrics[file_path]
        return jsonify(
            {
                "file_path": file_path,
                "lines_of_code": metrics.lines_of_code,
                "complexity": metrics.complexity,
                "solid_scores": metrics.solid_scores,
                "security_score": metrics.security_score,
                "performance_score": metrics.performance_score,
                "documentation_score": metrics.documentation_score,
                "test_coverage": metrics.test_coverage,
                "overall_score": metrics.overall_score,
                "issues": metrics.issues,
                "last_analyzed": metrics.last_analyzed.isoformat(),
            }
        )

    return jsonify({"error": "File not found in metrics"}), 404


@app.route("/api/improvements")
def get_improvements():
    """Get list of improvements"""
    if not code_improver:
        return jsonify({"error": "System not initialized"}), 503

    improvements = []
    for task_id, task in code_improver.improvement_tasks.items():
        improvements.append(task.to_dict())

    # Sort by priority and creation time
    priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    improvements.sort(
        key=lambda x: (priority_order.get(x["priority"], 4), x["created_at"])
    )

    return jsonify(improvements)


@app.route("/api/history")
def get_history():
    """Get improvement history"""
    if not code_improver:
        return jsonify({"error": "System not initialized"}), 503

    # Return last 100 improvements
    history = code_improver.improvement_history[-100:]
    return jsonify(history)


@app.route("/api/scan", methods=["POST"])
def trigger_scan():
    """Manually trigger a code scan"""
    if not code_improver:
        return jsonify({"error": "System not initialized"}), 503

    asyncio.create_task(code_improver._scan_codebase())

    return jsonify(
        {"status": "Scan triggered", "timestamp": datetime.now().isoformat()}
    )


async def initialize_system():
    """Initialize the code improvement system"""
    global tu_agent, code_improver

    logging.info("Initializing code improvement system...")

    # Initialize Tu Agent
    tu_agent = create_tu_agent_supervisor()
    await tu_agent.initialize()

    # Create Code Improver
    code_improver = AutonomousCodeImprover(tu_agent)

    # Start monitoring the AiCan project
    await code_improver.start(["/Users/nguythe/AiCan_2.0"])

    logging.info("Code improvement system initialized")


def create_dashboard_html():
    """Create the dashboard HTML template"""
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Code Quality Dashboard - AiCan 2.0</title>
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
            transition: transform 0.2s, box-shadow 0.2s;
        }
        
        .stat-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0,0,0,0.5);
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
        
        .stat-card .change {
            font-size: 0.9em;
            margin-top: 5px;
        }
        
        .change.positive {
            color: #4caf50;
        }
        
        .change.negative {
            color: #f44336;
        }
        
        .charts-container {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(500px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .chart-card {
            background: #1a1a1a;
            padding: 25px;
            border-radius: 10px;
            border: 1px solid #333;
        }
        
        .chart-card h3 {
            margin-bottom: 20px;
            color: #64b5f6;
        }
        
        .improvements-list {
            background: #1a1a1a;
            padding: 25px;
            border-radius: 10px;
            border: 1px solid #333;
        }
        
        .improvements-list h3 {
            margin-bottom: 20px;
            color: #64b5f6;
        }
        
        .improvement-item {
            background: #262626;
            padding: 15px;
            margin-bottom: 10px;
            border-radius: 5px;
            border-left: 4px solid #64b5f6;
            transition: background 0.2s;
        }
        
        .improvement-item:hover {
            background: #2f2f2f;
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
        
        .priority-critical {
            border-left-color: #f44336;
        }
        
        .priority-high {
            border-left-color: #ff9800;
        }
        
        .priority-medium {
            border-left-color: #ffc107;
        }
        
        .priority-low {
            border-left-color: #4caf50;
        }
        
        .status-badge {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 12px;
            font-size: 0.8em;
            font-weight: bold;
            margin-left: 10px;
        }
        
        .status-pending {
            background: #2196f3;
        }
        
        .status-approved {
            background: #4caf50;
        }
        
        .status-in_progress {
            background: #ff9800;
        }
        
        .status-completed {
            background: #8bc34a;
        }
        
        .controls {
            position: fixed;
            bottom: 20px;
            right: 20px;
        }
        
        .btn {
            background: #2196f3;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 1em;
            transition: background 0.2s;
        }
        
        .btn:hover {
            background: #1976d2;
        }
        
        .refresh-indicator {
            position: fixed;
            top: 20px;
            right: 20px;
            background: #4caf50;
            color: white;
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 0.9em;
            display: none;
        }
    </style>
</head>
<body>
    <div class="dashboard">
        <div class="header">
            <h1>🤖 Code Quality Dashboard</h1>
            <p>Autonomous Code Improvement System - AiCan 2.0</p>
        </div>
        
        <div class="stats-grid">
            <div class="stat-card">
                <h3>Files Analyzed</h3>
                <div class="value" id="files-analyzed">0</div>
            </div>
            
            <div class="stat-card">
                <h3>Average Quality Score</h3>
                <div class="value" id="avg-quality">0.00</div>
                <div class="change positive" id="quality-change"></div>
            </div>
            
            <div class="stat-card">
                <h3>Improvements Applied</h3>
                <div class="value" id="improvements-applied">0</div>
            </div>
            
            <div class="stat-card">
                <h3>Security Score</h3>
                <div class="value" id="security-score">0.00</div>
            </div>
        </div>
        
        <div class="charts-container">
            <div class="chart-card">
                <h3>Quality Score Distribution</h3>
                <canvas id="qualityChart"></canvas>
            </div>
            
            <div class="chart-card">
                <h3>Improvement Types</h3>
                <canvas id="improvementChart"></canvas>
            </div>
        </div>
        
        <div class="improvements-list">
            <h3>Recent Improvements</h3>
            <div id="improvements-container"></div>
        </div>
        
        <div class="controls">
            <button class="btn" onclick="triggerScan()">Manual Scan</button>
        </div>
        
        <div class="refresh-indicator" id="refresh-indicator">
            Refreshing...
        </div>
    </div>
    
    <script>
        let qualityChart = null;
        let improvementChart = null;
        
        // Initialize charts
        function initCharts() {
            const ctx1 = document.getElementById('qualityChart').getContext('2d');
            qualityChart = new Chart(ctx1, {
                type: 'doughnut',
                data: {
                    labels: ['Excellent', 'Good', 'Average', 'Poor'],
                    datasets: [{
                        data: [0, 0, 0, 0],
                        backgroundColor: ['#4caf50', '#8bc34a', '#ffc107', '#f44336']
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            labels: { color: '#e0e0e0' }
                        }
                    }
                }
            });
            
            const ctx2 = document.getElementById('improvementChart').getContext('2d');
            improvementChart = new Chart(ctx2, {
                type: 'bar',
                data: {
                    labels: ['Refactor', 'Security', 'Optimization', 'Documentation'],
                    datasets: [{
                        label: 'Improvements',
                        data: [0, 0, 0, 0],
                        backgroundColor: '#64b5f6'
                    }]
                },
                options: {
                    responsive: true,
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: { color: '#e0e0e0' },
                            grid: { color: '#333' }
                        },
                        x: {
                            ticks: { color: '#e0e0e0' },
                            grid: { color: '#333' }
                        }
                    },
                    plugins: {
                        legend: {
                            labels: { color: '#e0e0e0' }
                        }
                    }
                }
            });
        }
        
        // Update dashboard
        async function updateDashboard() {
            document.getElementById('refresh-indicator').style.display = 'block';
            
            try {
                const response = await fetch('/api/status');
                const data = await response.json();
                
                // Update stats
                document.getElementById('files-analyzed').textContent = data.statistics.files_analyzed;
                document.getElementById('improvements-applied').textContent = data.statistics.improvements_applied;
                
                if (data.code_quality_summary.total_files > 0) {
                    const avgQuality = data.code_quality_summary.average_quality_score;
                    document.getElementById('avg-quality').textContent = avgQuality.toFixed(2);
                    document.getElementById('security-score').textContent = 
                        data.code_quality_summary.average_security_score.toFixed(2);
                    
                    // Update quality distribution
                    const excellent = data.code_quality_summary.total_files * 0.2; // Estimate
                    const good = data.code_quality_summary.total_files * 0.3;
                    const average = data.code_quality_summary.total_files * 0.3;
                    const poor = data.code_quality_summary.files_needing_improvement;
                    
                    qualityChart.data.datasets[0].data = [excellent, good, average, poor];
                    qualityChart.update();
                }
                
                // Update improvements
                const improvementsResponse = await fetch('/api/improvements');
                const improvements = await improvementsResponse.json();
                
                updateImprovementsList(improvements);
                updateImprovementChart(improvements);
                
            } catch (error) {
                console.error('Error updating dashboard:', error);
            }
            
            document.getElementById('refresh-indicator').style.display = 'none';
        }
        
        // Update improvements list
        function updateImprovementsList(improvements) {
            const container = document.getElementById('improvements-container');
            container.innerHTML = '';
            
            improvements.slice(0, 10).forEach(imp => {
                const item = document.createElement('div');
                item.className = `improvement-item priority-${imp.priority}`;
                
                item.innerHTML = `
                    <div class="file">${imp.file_path.split('/').pop()}</div>
                    <div class="details">
                        ${imp.description}
                        <span class="status-badge status-${imp.status}">${imp.status}</span>
                    </div>
                `;
                
                container.appendChild(item);
            });
        }
        
        // Update improvement chart
        function updateImprovementChart(improvements) {
            const types = { refactor: 0, security: 0, optimization: 0, documentation: 0 };
            
            improvements.forEach(imp => {
                if (types.hasOwnProperty(imp.improvement_type)) {
                    types[imp.improvement_type]++;
                }
            });
            
            improvementChart.data.datasets[0].data = [
                types.refactor,
                types.security,
                types.optimization,
                types.documentation
            ];
            improvementChart.update();
        }
        
        // Trigger manual scan
        async function triggerScan() {
            try {
                const response = await fetch('/api/scan', { method: 'POST' });
                const result = await response.json();
                alert('Scan triggered successfully!');
            } catch (error) {
                alert('Error triggering scan: ' + error.message);
            }
        }
        
        // Initialize and start updates
        initCharts();
        updateDashboard();
        setInterval(updateDashboard, 10000); // Update every 10 seconds
    </script>
</body>
</html>"""

    # Create templates directory
    import os

    os.makedirs("templates", exist_ok=True)

    with open("templates/code_quality_dashboard.html", "w") as f:
        f.write(html_content)


async def run_dashboard():
    """Run the dashboard with system initialization"""
    # Create HTML template
    create_dashboard_html()

    # Initialize system
    await initialize_system()

    # Run Flask app
    app.run(host="0.0.0.0", port=5555, debug=False)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_dashboard())
