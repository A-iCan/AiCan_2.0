#!/usr/bin/env python3
"""
Real-Time Performance Dashboard for AiCan 2.0

Provides a web-based dashboard to monitor system performance metrics in real-time.
Includes CPU, memory, process status, and workflow health visualization.
"""

import asyncio
import json
import psutil
import datetime
import os
from pathlib import Path
from typing import Dict, List, Any
from aiohttp import web
import aiohttp_cors

# HTML template for the dashboard
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AiCan 2.0 - Real-Time Performance Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
            color: #333;
        }
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        h1 {
            color: #2c3e50;
            text-align: center;
            margin-bottom: 30px;
        }
        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .metric-card {
            background: white;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .metric-card h3 {
            margin: 0 0 10px 0;
            color: #34495e;
            font-size: 18px;
        }
        .metric-value {
            font-size: 36px;
            font-weight: bold;
            margin: 10px 0;
        }
        .status-healthy { color: #27ae60; }
        .status-degraded { color: #f39c12; }
        .status-critical { color: #e74c3c; }
        .process-list {
            list-style: none;
            padding: 0;
            margin: 0;
        }
        .process-item {
            padding: 8px 0;
            border-bottom: 1px solid #ecf0f1;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .process-item:last-child {
            border-bottom: none;
        }
        .status-indicator {
            display: inline-block;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 8px;
        }
        .status-running { background-color: #27ae60; }
        .status-stopped { background-color: #e74c3c; }
        .charts-container {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(500px, 1fr));
            gap: 20px;
        }
        .chart-card {
            background: white;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .alert-section {
            background: #fff3cd;
            border: 1px solid #ffeaa7;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 20px;
        }
        .alert-section h3 {
            margin: 0 0 10px 0;
            color: #856404;
        }
        .alert-item {
            padding: 5px 0;
            color: #856404;
        }
        .last-update {
            text-align: center;
            color: #7f8c8d;
            margin-top: 20px;
            font-size: 14px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>AiCan 2.0 - Real-Time Performance Dashboard</h1>
        
        <div id="alerts" class="alert-section" style="display: none;">
            <h3>Active Alerts</h3>
            <div id="alert-list"></div>
        </div>
        
        <div class="metrics-grid">
            <div class="metric-card">
                <h3>System Health</h3>
                <div id="health-score" class="metric-value">--</div>
                <div id="health-status">Loading...</div>
            </div>
            
            <div class="metric-card">
                <h3>CPU Usage</h3>
                <div id="cpu-usage" class="metric-value">--%</div>
                <canvas id="cpu-chart" width="300" height="100"></canvas>
            </div>
            
            <div class="metric-card">
                <h3>Memory Usage</h3>
                <div id="memory-usage" class="metric-value">--%</div>
                <div id="memory-details" style="font-size: 14px; color: #7f8c8d;"></div>
                <canvas id="memory-chart" width="300" height="100"></canvas>
            </div>
            
            <div class="metric-card">
                <h3>Process Status</h3>
                <ul id="process-list" class="process-list">
                    <li class="process-item">Loading...</li>
                </ul>
            </div>
        </div>
        
        <div class="charts-container">
            <div class="chart-card">
                <h3>System Metrics History (Last 10 Minutes)</h3>
                <canvas id="metrics-history-chart"></canvas>
            </div>
            
            <div class="chart-card">
                <h3>Memory Optimization Performance</h3>
                <canvas id="memory-optimization-chart"></canvas>
            </div>
        </div>
        
        <div class="metrics-grid">
            <div class="metric-card">
                <h3>Workflow Health</h3>
                <div id="workflow-stats">Loading...</div>
            </div>
            
            <div class="metric-card">
                <h3>Memory Manager Stats</h3>
                <div id="memory-manager-stats">Loading...</div>
            </div>
        </div>
        
        <div class="last-update">
            Last updated: <span id="last-update-time">Never</span>
        </div>
    </div>
    
    <script>
        // Initialize charts
        const cpuCtx = document.getElementById('cpu-chart').getContext('2d');
        const memoryCtx = document.getElementById('memory-chart').getContext('2d');
        const historyCtx = document.getElementById('metrics-history-chart').getContext('2d');
        const optimizationCtx = document.getElementById('memory-optimization-chart').getContext('2d');
        
        // CPU mini chart
        const cpuChart = new Chart(cpuCtx, {
            type: 'line',
            data: {
                labels: Array(20).fill(''),
                datasets: [{
                    data: Array(20).fill(0),
                    borderColor: '#3498db',
                    borderWidth: 2,
                    fill: false,
                    tension: 0.4,
                    pointRadius: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: { legend: { display: false } },
                scales: {
                    y: { min: 0, max: 100, display: false },
                    x: { display: false }
                }
            }
        });
        
        // Memory mini chart
        const memoryChart = new Chart(memoryCtx, {
            type: 'line',
            data: {
                labels: Array(20).fill(''),
                datasets: [{
                    data: Array(20).fill(0),
                    borderColor: '#e74c3c',
                    borderWidth: 2,
                    fill: false,
                    tension: 0.4,
                    pointRadius: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: { legend: { display: false } },
                scales: {
                    y: { min: 0, max: 100, display: false },
                    x: { display: false }
                }
            }
        });
        
        // History chart
        const historyChart = new Chart(historyCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'CPU %',
                        data: [],
                        borderColor: '#3498db',
                        backgroundColor: 'rgba(52, 152, 219, 0.1)',
                        borderWidth: 2,
                        tension: 0.4
                    },
                    {
                        label: 'Memory %',
                        data: [],
                        borderColor: '#e74c3c',
                        backgroundColor: 'rgba(231, 76, 60, 0.1)',
                        borderWidth: 2,
                        tension: 0.4
                    },
                    {
                        label: 'Health Score',
                        data: [],
                        borderColor: '#27ae60',
                        backgroundColor: 'rgba(39, 174, 96, 0.1)',
                        borderWidth: 2,
                        tension: 0.4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: { min: 0, max: 100 }
                }
            }
        });
        
        // Memory optimization chart
        const optimizationChart = new Chart(optimizationCtx, {
            type: 'bar',
            data: {
                labels: [],
                datasets: [{
                    label: 'Memory Freed (MB)',
                    data: [],
                    backgroundColor: '#27ae60',
                    borderColor: '#27ae60',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: { beginAtZero: true }
                }
            }
        });
        
        // Update functions
        function updateMetrics(data) {
            // Update health score
            const healthScore = data.health_score || 0;
            const healthElement = document.getElementById('health-score');
            healthElement.textContent = healthScore + '%';
            healthElement.className = 'metric-value ' + 
                (healthScore >= 70 ? 'status-healthy' : 
                 healthScore >= 40 ? 'status-degraded' : 'status-critical');
            
            document.getElementById('health-status').textContent = data.status || 'Unknown';
            
            // Update CPU
            const cpuUsage = data.cpu_percent || 0;
            document.getElementById('cpu-usage').textContent = cpuUsage.toFixed(1) + '%';
            
            // Update mini CPU chart
            cpuChart.data.datasets[0].data.push(cpuUsage);
            cpuChart.data.datasets[0].data.shift();
            cpuChart.update('none');
            
            // Update Memory
            const memoryUsage = data.memory?.percent || 0;
            document.getElementById('memory-usage').textContent = memoryUsage.toFixed(1) + '%';
            
            if (data.memory) {
                const used = (data.memory.used / 1024 / 1024 / 1024).toFixed(1);
                const total = (data.memory.total / 1024 / 1024 / 1024).toFixed(1);
                document.getElementById('memory-details').textContent = 
                    `${used} GB / ${total} GB`;
            }
            
            // Update mini memory chart
            memoryChart.data.datasets[0].data.push(memoryUsage);
            memoryChart.data.datasets[0].data.shift();
            memoryChart.update('none');
            
            // Update processes
            if (data.process_status) {
                const processList = document.getElementById('process-list');
                processList.innerHTML = '';
                
                Object.entries(data.process_status).forEach(([name, status]) => {
                    const li = document.createElement('li');
                    li.className = 'process-item';
                    li.innerHTML = `
                        <span>
                            <span class="status-indicator ${status.running ? 'status-running' : 'status-stopped'}"></span>
                            ${name}
                        </span>
                        <span>${status.running ? 'Running (PID: ' + status.pid + ')' : 'Stopped'}</span>
                    `;
                    processList.appendChild(li);
                });
            }
            
            // Update alerts
            if (data.alerts && data.alerts.length > 0) {
                document.getElementById('alerts').style.display = 'block';
                const alertList = document.getElementById('alert-list');
                alertList.innerHTML = data.alerts.map(alert => 
                    `<div class="alert-item">• ${alert.message}</div>`
                ).join('');
            } else {
                document.getElementById('alerts').style.display = 'none';
            }
            
            // Update history chart
            const now = new Date().toLocaleTimeString();
            historyChart.data.labels.push(now);
            historyChart.data.datasets[0].data.push(cpuUsage);
            historyChart.data.datasets[1].data.push(memoryUsage);
            historyChart.data.datasets[2].data.push(healthScore);
            
            // Keep only last 20 data points
            if (historyChart.data.labels.length > 20) {
                historyChart.data.labels.shift();
                historyChart.data.datasets.forEach(dataset => dataset.data.shift());
            }
            historyChart.update();
            
            // Update last update time
            document.getElementById('last-update-time').textContent = 
                new Date().toLocaleString();
        }
        
        function updateAdditionalStats(data) {
            // Update workflow stats
            if (data.workflow_stats) {
                const workflowHtml = `
                    <div>Active Workflows: ${data.workflow_stats.active_workflows || 0}</div>
                    <div>Total Runs: ${data.workflow_stats.total_runs || 0}</div>
                    <div>Success Rate: ${data.workflow_stats.success_rate || 0}%</div>
                `;
                document.getElementById('workflow-stats').innerHTML = workflowHtml;
            }
            
            // Update memory manager stats
            if (data.memory_manager) {
                const memManagerHtml = `
                    <div>Cleanup Runs: ${data.memory_manager.cleanup_stats?.total_runs || 0}</div>
                    <div>Total Freed: ${(data.memory_manager.cleanup_stats?.total_memory_freed_mb || 0).toFixed(1)} MB</div>
                    <div>Pools Active: ${data.memory_manager.resource_pools?.length || 0}</div>
                `;
                document.getElementById('memory-manager-stats').innerHTML = memManagerHtml;
            }
            
            // Update optimization chart
            if (data.memory_optimizations) {
                optimizationChart.data.labels = data.memory_optimizations.map(opt => 
                    new Date(opt.timestamp).toLocaleTimeString()
                );
                optimizationChart.data.datasets[0].data = data.memory_optimizations.map(opt => 
                    opt.memory_freed_mb || 0
                );
                optimizationChart.update();
            }
        }
        
        // Fetch data periodically
        async function fetchMetrics() {
            try {
                const response = await fetch('/api/metrics');
                const data = await response.json();
                updateMetrics(data);
                updateAdditionalStats(data);
            } catch (error) {
                console.error('Error fetching metrics:', error);
            }
        }
        
        // Update every 2 seconds
        setInterval(fetchMetrics, 2000);
        fetchMetrics(); // Initial fetch
    </script>
</body>
</html>
"""


class PerformanceDashboard:
    """Real-time performance monitoring dashboard"""

    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.app = web.Application()
        self.setup_routes()
        self.setup_cors()
        self.metrics_history = []
        self.memory_optimizations = []

    def setup_routes(self):
        """Setup web routes"""
        self.app.router.add_get("/", self.index_handler)
        self.app.router.add_get("/api/metrics", self.metrics_handler)

    def setup_cors(self):
        """Setup CORS for API access"""
        cors = aiohttp_cors.setup(
            self.app,
            defaults={
                "*": aiohttp_cors.ResourceOptions(
                    allow_credentials=True, expose_headers="*", allow_headers="*"
                )
            },
        )

        for route in list(self.app.router.routes()):
            cors.add(route)

    async def index_handler(self, request):
        """Serve the dashboard HTML"""
        return web.Response(text=DASHBOARD_HTML, content_type="text/html")

    async def metrics_handler(self, request):
        """API endpoint for real-time metrics"""
        metrics = await self.collect_metrics()
        return web.json_response(metrics)

    async def collect_metrics(self) -> Dict[str, Any]:
        """Collect all system metrics"""
        # Basic system metrics
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage(str(self.base_path))

        # Read production status
        prod_status = {}
        status_file = self.base_path / "data" / "production_status.json"
        if status_file.exists():
            with open(status_file, "r") as f:
                prod_status = json.load(f)

        # Check processes
        process_status = self.check_processes()

        # Read health metrics
        health_metrics = {}
        health_file = (
            self.base_path / "deployment" / "data" / "enhanced_health_metrics.json"
        )
        if health_file.exists():
            try:
                with open(health_file, "r") as f:
                    health_data = json.load(f)
                    health_metrics = health_data.get("current", {})
            except:
                pass

        # Read memory manager stats
        memory_manager_stats = {}
        try:
            import sys

            sys.path.append(str(self.base_path))
            from aican.optimization.memory_manager import memory_manager

            memory_manager_stats = memory_manager.get_stats()
        except:
            pass

        # Read workflow stats
        workflow_stats = {}
        workflow_file = self.base_path / "data" / "workflows" / "metrics_report.json"
        if workflow_file.exists():
            try:
                with open(workflow_file, "r") as f:
                    workflow_data = json.load(f)
                    workflow_stats = {
                        "active_workflows": workflow_data.get("active_workflows", 0),
                        "total_runs": sum(
                            m.get("total_runs", 0)
                            for m in workflow_data.get("workflow_metrics", {}).values()
                        ),
                        "success_rate": self.calculate_success_rate(
                            workflow_data.get("workflow_metrics", {})
                        ),
                    }
            except:
                pass

        # Generate alerts
        alerts = self.generate_alerts(cpu_percent, memory.percent, process_status)

        # Read recent memory optimizations
        self.update_memory_optimizations()

        metrics = {
            "timestamp": datetime.datetime.now().isoformat(),
            "cpu_percent": cpu_percent,
            "memory": {
                "percent": memory.percent,
                "total": memory.total,
                "used": memory.used,
                "available": memory.available,
            },
            "disk": {
                "percent": disk.percent,
                "total": disk.total,
                "used": disk.used,
                "free": disk.free,
            },
            "health_score": prod_status.get(
                "health_score", health_metrics.get("health_score", 0)
            ),
            "status": prod_status.get(
                "system_status", health_metrics.get("status", "unknown")
            ),
            "process_status": process_status,
            "alerts": alerts,
            "workflow_stats": workflow_stats,
            "memory_manager": memory_manager_stats,
            "memory_optimizations": self.memory_optimizations[-10:],  # Last 10
        }

        # Store in history
        self.metrics_history.append(metrics)
        self.metrics_history = self.metrics_history[-100:]  # Keep last 100

        return metrics

    def check_processes(self) -> Dict[str, Dict[str, Any]]:
        """Check status of critical processes"""
        processes = [
            "enhanced_health_monitor",
            "start_tu_agent_simple",
            "deploy_code_improver",
            "workflow_manager",
            "task_processor",
        ]

        status = {}
        for proc_name in processes:
            found = False
            pid = None

            for proc in psutil.process_iter(["pid", "name", "cmdline"]):
                try:
                    cmdline = " ".join(proc.info["cmdline"] or [])
                    if proc_name in cmdline:
                        found = True
                        pid = proc.info["pid"]
                        break
                except:
                    continue

            status[proc_name] = {"running": found, "pid": pid}

        return status

    def generate_alerts(self, cpu: float, memory: float, processes: Dict) -> List[Dict]:
        """Generate alerts based on current metrics"""
        alerts = []

        if cpu > 80:
            alerts.append(
                {
                    "type": "cpu",
                    "severity": "warning",
                    "message": f"High CPU usage: {cpu:.1f}%",
                }
            )

        if memory > 80:
            alerts.append(
                {
                    "type": "memory",
                    "severity": "critical" if memory > 85 else "warning",
                    "message": f"High memory usage: {memory:.1f}%",
                }
            )

        for name, status in processes.items():
            if (
                not status["running"] and name != "task_processor"
            ):  # task_processor is optional
                alerts.append(
                    {
                        "type": "process",
                        "severity": "critical",
                        "message": f"Process {name} is not running",
                    }
                )

        return alerts

    def calculate_success_rate(self, workflow_metrics: Dict) -> float:
        """Calculate overall workflow success rate"""
        total_success = sum(
            m.get("successful_runs", 0) for m in workflow_metrics.values()
        )
        total_runs = sum(m.get("total_runs", 0) for m in workflow_metrics.values())

        if total_runs == 0:
            return 100.0

        return round((total_success / total_runs) * 100, 1)

    def update_memory_optimizations(self):
        """Read recent memory optimization events"""
        log_file = (
            self.base_path / "logs" / "monitoring" / "enhanced_health_monitor.log"
        )
        if not log_file.exists():
            return

        # Read last 100 lines
        try:
            with open(log_file, "r") as f:
                lines = f.readlines()[-100:]

            for line in lines:
                if "Memory optimization freed" in line and "INFO" in line:
                    parts = line.split(" - ")
                    if len(parts) >= 4:
                        timestamp_str = parts[0]
                        message = parts[-1]

                        # Extract MB freed
                        if "freed" in message:
                            mb_str = message.split("freed")[1].split("MB")[0].strip()
                            try:
                                mb_freed = float(mb_str)
                                self.memory_optimizations.append(
                                    {
                                        "timestamp": timestamp_str,
                                        "memory_freed_mb": mb_freed,
                                    }
                                )
                            except:
                                pass

            # Keep only last 20
            self.memory_optimizations = self.memory_optimizations[-20:]
        except:
            pass

    async def run(self, host="0.0.0.0", port=8080):
        """Run the dashboard server"""
        runner = web.AppRunner(self.app)
        await runner.setup()
        site = web.TCPSite(runner, host, port)
        await site.start()

        print(f"Performance Dashboard running at http://localhost:{port}")
        print("Press Ctrl+C to stop")

        # Keep running
        while True:
            await asyncio.sleep(3600)


async def main():
    """Main entry point"""
    dashboard = PerformanceDashboard()
    await dashboard.run()


if __name__ == "__main__":
    asyncio.run(main())
