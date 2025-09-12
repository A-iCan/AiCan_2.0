#!/usr/bin/env python3
"""
S² Observability Dashboard
Real-time monitoring and DORA metrics collection based on Honeycomb/DataDog patterns
"""

import json
import time
import asyncio
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
import psutil
import subprocess

@dataclass
class DORAMetric:
    timestamp: float
    deployment_frequency: float  # deployments per day
    lead_time_minutes: float    # minutes from commit to production
    change_failure_rate: float  # percentage
    mttr_minutes: float         # mean time to recovery
    reliability_score: float    # 0-100

@dataclass
class AgentMetrics:
    agent_name: str
    status: str
    cpu_percent: float
    memory_mb: float
    active_tasks: int
    completed_tasks: int
    failed_tasks: int
    avg_response_time: float
    last_heartbeat: float

@dataclass
class SystemHealth:
    timestamp: float
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    active_processes: int
    network_connections: int
    system_load: float

class S2ObservabilityDashboard:
    def __init__(self):
        self.telemetry_dir = Path.home() / ".aican/telemetry"
        self.telemetry_dir.mkdir(parents=True, exist_ok=True)
        
        self.db_path = self.telemetry_dir / "observability.db"
        self.init_database()
        
        self.app = FastAPI(title="S² Observability Dashboard")
        self.websocket_connections: List[WebSocket] = []
        
        self.setup_routes()
        
    def init_database(self):
        """Initialize SQLite database for metrics storage"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # DORA metrics table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS dora_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp REAL NOT NULL,
            deployment_frequency REAL,
            lead_time_minutes REAL,
            change_failure_rate REAL,
            mttr_minutes REAL,
            reliability_score REAL
        )
        """)
        
        # Agent metrics table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS agent_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp REAL NOT NULL,
            agent_name TEXT NOT NULL,
            status TEXT,
            cpu_percent REAL,
            memory_mb REAL,
            active_tasks INTEGER,
            completed_tasks INTEGER,
            failed_tasks INTEGER,
            avg_response_time REAL,
            last_heartbeat REAL
        )
        """)
        
        # System health table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS system_health (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp REAL NOT NULL,
            cpu_percent REAL,
            memory_percent REAL,
            disk_percent REAL,
            active_processes INTEGER,
            network_connections INTEGER,
            system_load REAL
        )
        """)
        
        # Golden path executions
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS golden_path_executions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workflow_id TEXT NOT NULL,
            path_name TEXT NOT NULL,
            status TEXT NOT NULL,
            start_time REAL NOT NULL,
            end_time REAL,
            duration REAL,
            steps_completed INTEGER,
            steps_total INTEGER,
            success_rate REAL
        )
        """)
        
        conn.commit()
        conn.close()
    
    def setup_routes(self):
        """Setup FastAPI routes"""
        
        @self.app.get("/", response_class=HTMLResponse)
        async def dashboard():
            return self.get_dashboard_html()
        
        @self.app.get("/api/dora-metrics")
        async def get_dora_metrics(hours: int = 24):
            return self.get_dora_metrics(hours)
        
        @self.app.get("/api/agent-status")
        async def get_agent_status():
            return self.get_agent_status()
        
        @self.app.get("/api/system-health")
        async def get_system_health(hours: int = 24):
            return self.get_system_health_history(hours)
        
        @self.app.get("/api/golden-paths")
        async def get_golden_path_metrics(hours: int = 24):
            return self.get_golden_path_metrics(hours)
        
        @self.app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket):
            await websocket.accept()
            self.websocket_connections.append(websocket)
            try:
                while True:
                    await websocket.receive_text()
            except WebSocketDisconnect:
                self.websocket_connections.remove(websocket)
    
    def get_dashboard_html(self) -> str:
        """Generate dashboard HTML with real-time charts"""
        return """
<!DOCTYPE html>
<html>
<head>
    <title>S² Observability Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background: #1a1a1a; color: white; }
        .container { max-width: 1400px; margin: 0 auto; }
        .header { text-align: center; margin-bottom: 30px; }
        .metrics-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 20px; }
        .metric-card { background: #2d2d2d; padding: 20px; border-radius: 8px; border: 1px solid #444; }
        .metric-title { font-size: 18px; font-weight: bold; margin-bottom: 15px; color: #4CAF50; }
        .metric-value { font-size: 24px; font-weight: bold; color: #00BCD4; }
        .metric-unit { font-size: 14px; color: #999; }
        .chart-container { height: 300px; margin-top: 15px; }
        .status-indicator { display: inline-block; width: 12px; height: 12px; border-radius: 50%; margin-right: 8px; }
        .status-healthy { background: #4CAF50; }
        .status-warning { background: #FF9800; }
        .status-error { background: #F44336; }
        .agent-list { list-style: none; padding: 0; }
        .agent-item { padding: 10px; margin: 5px 0; background: #333; border-radius: 4px; }
        .dora-summary { display: flex; justify-content: space-around; margin-bottom: 20px; }
        .dora-metric { text-align: center; padding: 15px; background: #333; border-radius: 8px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 S² Autonomous Internal Developer Platform</h1>
            <p>Real-time Observability Dashboard - 10/80/10 Operating Model</p>
        </div>
        
        <div class="dora-summary" id="dora-summary">
            <!-- DORA metrics will be populated here -->
        </div>
        
        <div class="metrics-grid">
            <div class="metric-card">
                <div class="metric-title">🤖 Agent Status</div>
                <ul class="agent-list" id="agent-status">
                    <!-- Agent status will be populated here -->
                </ul>
            </div>
            
            <div class="metric-card">
                <div class="metric-title">💻 System Health</div>
                <div class="chart-container">
                    <canvas id="system-chart"></canvas>
                </div>
            </div>
            
            <div class="metric-card">
                <div class="metric-title">📈 DORA Metrics Trend</div>
                <div class="chart-container">
                    <canvas id="dora-chart"></canvas>
                </div>
            </div>
            
            <div class="metric-card">
                <div class="metric-title">🛤️ Golden Path Performance</div>
                <div class="chart-container">
                    <canvas id="golden-path-chart"></canvas>
                </div>
            </div>
        </div>
    </div>

    <script>
        // WebSocket connection for real-time updates
        const ws = new WebSocket('ws://localhost:5200/ws');
        
        // Chart configurations
        const chartOptions = {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: { beginAtZero: true, grid: { color: '#444' }, ticks: { color: '#999' } },
                x: { grid: { color: '#444' }, ticks: { color: '#999' } }
            },
            plugins: { legend: { labels: { color: '#999' } } }
        };
        
        // Initialize charts
        const systemCtx = document.getElementById('system-chart').getContext('2d');
        const systemChart = new Chart(systemCtx, {
            type: 'line',
            data: { labels: [], datasets: [] },
            options: chartOptions
        });
        
        const doraCtx = document.getElementById('dora-chart').getContext('2d');
        const doraChart = new Chart(doraCtx, {
            type: 'line',
            data: { labels: [], datasets: [] },
            options: chartOptions
        });
        
        const goldenPathCtx = document.getElementById('golden-path-chart').getContext('2d');
        const goldenPathChart = new Chart(goldenPathCtx, {
            type: 'bar',
            data: { labels: [], datasets: [] },
            options: chartOptions
        });
        
        // Update functions
        async function updateDashboard() {
            try {
                // Update DORA metrics
                const doraResponse = await fetch('/api/dora-metrics');
                const doraData = await doraResponse.json();
                updateDoraSummary(doraData);
                updateDoraChart(doraData);
                
                // Update agent status
                const agentResponse = await fetch('/api/agent-status');
                const agentData = await agentResponse.json();
                updateAgentStatus(agentData);
                
                // Update system health
                const systemResponse = await fetch('/api/system-health');
                const systemData = await systemResponse.json();
                updateSystemChart(systemData);
                
                // Update golden path metrics
                const pathResponse = await fetch('/api/golden-paths');
                const pathData = await pathResponse.json();
                updateGoldenPathChart(pathData);
                
            } catch (error) {
                console.error('Error updating dashboard:', error);
            }
        }
        
        function updateDoraSummary(data) {
            const latest = data.length > 0 ? data[data.length - 1] : {};
            const summary = document.getElementById('dora-summary');
            summary.innerHTML = `
                <div class="dora-metric">
                    <div style="color: #4CAF50; font-size: 24px;">${(latest.deployment_frequency || 0).toFixed(1)}</div>
                    <div>Deployments/Day</div>
                </div>
                <div class="dora-metric">
                    <div style="color: #FF9800; font-size: 24px;">${(latest.lead_time_minutes || 0).toFixed(0)}m</div>
                    <div>Lead Time</div>
                </div>
                <div class="dora-metric">
                    <div style="color: #F44336; font-size: 24px;">${(latest.change_failure_rate || 0).toFixed(1)}%</div>
                    <div>Change Failure Rate</div>
                </div>
                <div class="dora-metric">
                    <div style="color: #00BCD4; font-size: 24px;">${(latest.reliability_score || 0).toFixed(1)}</div>
                    <div>Reliability Score</div>
                </div>
            `;
        }
        
        function updateAgentStatus(agents) {
            const statusList = document.getElementById('agent-status');
            statusList.innerHTML = agents.map(agent => `
                <li class="agent-item">
                    <span class="status-indicator status-${getStatusColor(agent.status)}"></span>
                    <strong>${agent.agent_name}</strong> - ${agent.status}
                    <div style="font-size: 12px; color: #999; margin-top: 5px;">
                        CPU: ${agent.cpu_percent.toFixed(1)}% | 
                        Memory: ${(agent.memory_mb / 1024).toFixed(1)}GB | 
                        Tasks: ${agent.active_tasks}
                    </div>
                </li>
            `).join('');
        }
        
        function getStatusColor(status) {
            switch (status) {
                case 'healthy': return 'healthy';
                case 'running': return 'healthy';
                case 'warning': return 'warning';
                case 'error': return 'error';
                case 'failed': return 'error';
                default: return 'warning';
            }
        }
        
        function updateSystemChart(data) {
            const labels = data.map(d => new Date(d.timestamp * 1000).toLocaleTimeString());
            systemChart.data.labels = labels;
            systemChart.data.datasets = [
                {
                    label: 'CPU %',
                    data: data.map(d => d.cpu_percent),
                    borderColor: '#4CAF50',
                    backgroundColor: 'rgba(76, 175, 80, 0.1)'
                },
                {
                    label: 'Memory %',
                    data: data.map(d => d.memory_percent),
                    borderColor: '#FF9800',
                    backgroundColor: 'rgba(255, 152, 0, 0.1)'
                }
            ];
            systemChart.update();
        }
        
        function updateDoraChart(data) {
            const labels = data.map(d => new Date(d.timestamp * 1000).toLocaleDateString());
            doraChart.data.labels = labels;
            doraChart.data.datasets = [
                {
                    label: 'Lead Time (minutes)',
                    data: data.map(d => d.lead_time_minutes),
                    borderColor: '#00BCD4',
                    backgroundColor: 'rgba(0, 188, 212, 0.1)'
                },
                {
                    label: 'Reliability Score',
                    data: data.map(d => d.reliability_score),
                    borderColor: '#4CAF50',
                    backgroundColor: 'rgba(76, 175, 80, 0.1)'
                }
            ];
            doraChart.update();
        }
        
        function updateGoldenPathChart(data) {
            goldenPathChart.data.labels = data.map(d => d.path_name);
            goldenPathChart.data.datasets = [
                {
                    label: 'Success Rate %',
                    data: data.map(d => d.success_rate),
                    backgroundColor: 'rgba(76, 175, 80, 0.7)',
                    borderColor: '#4CAF50'
                }
            ];
            goldenPathChart.update();
        }
        
        // Initial load and periodic updates
        updateDashboard();
        setInterval(updateDashboard, 30000); // Update every 30 seconds
        
        // WebSocket message handling
        ws.onmessage = function(event) {
            const data = JSON.parse(event.data);
            if (data.type === 'metrics_update') {
                updateDashboard();
            }
        };
    </script>
</body>
</html>
        """
    
    def collect_system_metrics(self):
        """Collect system health metrics"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            network = len(psutil.net_connections())
            load = psutil.getloadavg()[0] if hasattr(psutil, 'getloadavg') else 0
            
            health = SystemHealth(
                timestamp=time.time(),
                cpu_percent=cpu_percent,
                memory_percent=memory.percent,
                disk_percent=disk.percent,
                active_processes=len(psutil.pids()),
                network_connections=network,
                system_load=load
            )
            
            # Store in database
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO system_health 
            (timestamp, cpu_percent, memory_percent, disk_percent, 
             active_processes, network_connections, system_load)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                health.timestamp, health.cpu_percent, health.memory_percent,
                health.disk_percent, health.active_processes,
                health.network_connections, health.system_load
            ))
            conn.commit()
            conn.close()
            
            return health
            
        except Exception as e:
            print(f"Error collecting system metrics: {e}")
            return None
    
    def collect_agent_metrics(self) -> List[AgentMetrics]:
        """Collect metrics from all running agents"""
        agents = []
        
        # Check for AiCan agents via process names
        agent_patterns = [
            "devage", "devarch", "devops", "devhub", 
            "devdata", "devbox", "cursor", "tu"
        ]
        
        for pattern in agent_patterns:
            try:
                # Check if process is running
                result = subprocess.run(
                    ["pgrep", "-f", pattern],
                    capture_output=True,
                    text=True
                )
                
                if result.returncode == 0:
                    pids = result.stdout.strip().split('\n')
                    for pid in pids:
                        if pid:
                            try:
                                process = psutil.Process(int(pid))
                                agent = AgentMetrics(
                                    agent_name=pattern,
                                    status="running",
                                    cpu_percent=process.cpu_percent(),
                                    memory_mb=process.memory_info().rss / 1024 / 1024,
                                    active_tasks=1,  # Placeholder
                                    completed_tasks=0,  # Would come from agent telemetry
                                    failed_tasks=0,
                                    avg_response_time=0.0,
                                    last_heartbeat=time.time()
                                )
                                agents.append(agent)
                            except psutil.NoSuchProcess:
                                continue
                else:
                    # Agent not running
                    agent = AgentMetrics(
                        agent_name=pattern,
                        status="stopped",
                        cpu_percent=0.0,
                        memory_mb=0.0,
                        active_tasks=0,
                        completed_tasks=0,
                        failed_tasks=0,
                        avg_response_time=0.0,
                        last_heartbeat=0.0
                    )
                    agents.append(agent)
                    
            except Exception as e:
                print(f"Error checking agent {pattern}: {e}")
        
        # Store in database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        for agent in agents:
            cursor.execute("""
            INSERT INTO agent_metrics 
            (timestamp, agent_name, status, cpu_percent, memory_mb,
             active_tasks, completed_tasks, failed_tasks, avg_response_time, last_heartbeat)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                time.time(), agent.agent_name, agent.status,
                agent.cpu_percent, agent.memory_mb, agent.active_tasks,
                agent.completed_tasks, agent.failed_tasks,
                agent.avg_response_time, agent.last_heartbeat
            ))
        conn.commit()
        conn.close()
        
        return agents
    
    def calculate_dora_metrics(self) -> DORAMetric:
        """Calculate DORA metrics from recent data"""
        # This would integrate with Git, CI/CD, and incident tracking
        # For now, we'll use simulated data based on system activity
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get recent golden path executions for deployment frequency
        cursor.execute("""
        SELECT COUNT(*) FROM golden_path_executions 
        WHERE start_time > ? AND status = 'success'
        """, (time.time() - 86400,))  # Last 24 hours
        
        deployments_today = cursor.fetchone()[0]
        
        # Calculate average lead time from recent executions
        cursor.execute("""
        SELECT AVG(duration) FROM golden_path_executions 
        WHERE start_time > ? AND status = 'success'
        """, (time.time() - 86400 * 7,))  # Last 7 days
        
        avg_duration = cursor.fetchone()[0] or 0
        lead_time_minutes = avg_duration / 60 if avg_duration else 0
        
        # Calculate change failure rate
        cursor.execute("""
        SELECT 
            COUNT(CASE WHEN status = 'failed' THEN 1 END) * 100.0 / COUNT(*) as failure_rate
        FROM golden_path_executions 
        WHERE start_time > ?
        """, (time.time() - 86400 * 7,))
        
        change_failure_rate = cursor.fetchone()[0] or 0
        
        # MTTR would be calculated from incident data
        mttr_minutes = 15.0  # Placeholder
        
        # Reliability score based on system health and agent status
        cursor.execute("""
        SELECT AVG(cpu_percent), AVG(memory_percent) 
        FROM system_health 
        WHERE timestamp > ?
        """, (time.time() - 3600,))  # Last hour
        
        cpu_avg, memory_avg = cursor.fetchone()
        cpu_avg = cpu_avg or 0
        memory_avg = memory_avg or 0
        
        # Simple reliability score calculation
        reliability_score = max(0, 100 - (cpu_avg * 0.5 + memory_avg * 0.3 + change_failure_rate * 0.2))
        
        conn.close()
        
        dora = DORAMetric(
            timestamp=time.time(),
            deployment_frequency=deployments_today,
            lead_time_minutes=lead_time_minutes,
            change_failure_rate=change_failure_rate,
            mttr_minutes=mttr_minutes,
            reliability_score=reliability_score
        )
        
        # Store in database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO dora_metrics 
        (timestamp, deployment_frequency, lead_time_minutes, 
         change_failure_rate, mttr_minutes, reliability_score)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            dora.timestamp, dora.deployment_frequency, dora.lead_time_minutes,
            dora.change_failure_rate, dora.mttr_minutes, dora.reliability_score
        ))
        conn.commit()
        conn.close()
        
        return dora
    
    def get_dora_metrics(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Get DORA metrics for the specified time period"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
        SELECT * FROM dora_metrics 
        WHERE timestamp > ? 
        ORDER BY timestamp
        """, (time.time() - hours * 3600,))
        
        rows = cursor.fetchall()
        conn.close()
        
        columns = [
            'id', 'timestamp', 'deployment_frequency', 'lead_time_minutes',
            'change_failure_rate', 'mttr_minutes', 'reliability_score'
        ]
        
        return [dict(zip(columns, row)) for row in rows]
    
    def get_agent_status(self) -> List[Dict[str, Any]]:
        """Get current agent status"""
        agents = self.collect_agent_metrics()
        return [asdict(agent) for agent in agents]
    
    def get_system_health_history(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Get system health metrics for the specified time period"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
        SELECT * FROM system_health 
        WHERE timestamp > ? 
        ORDER BY timestamp
        """, (time.time() - hours * 3600,))
        
        rows = cursor.fetchall()
        conn.close()
        
        columns = [
            'id', 'timestamp', 'cpu_percent', 'memory_percent',
            'disk_percent', 'active_processes', 'network_connections', 'system_load'
        ]
        
        return [dict(zip(columns, row)) for row in rows]
    
    def get_golden_path_metrics(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Get golden path execution metrics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
        SELECT path_name, 
               COUNT(*) as executions,
               AVG(success_rate) as avg_success_rate,
               AVG(duration) as avg_duration
        FROM golden_path_executions 
        WHERE start_time > ?
        GROUP BY path_name
        """, (time.time() - hours * 3600,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [
            {
                'path_name': row[0],
                'executions': row[1],
                'success_rate': row[2] or 0,
                'avg_duration': row[3] or 0
            }
            for row in rows
        ]
    
    async def start_background_collection(self):
        """Start background metric collection"""
        while True:
            try:
                # Collect all metrics
                self.collect_system_metrics()
                self.collect_agent_metrics()
                self.calculate_dora_metrics()
                
                # Notify WebSocket clients
                if self.websocket_connections:
                    message = json.dumps({"type": "metrics_update", "timestamp": time.time()})
                    for connection in self.websocket_connections:
                        try:
                            await connection.send_text(message)
                        except:
                            pass
                
                await asyncio.sleep(30)  # Collect every 30 seconds
                
            except Exception as e:
                print(f"Error in background collection: {e}")
                await asyncio.sleep(30)
    
    def run_dashboard(self, host: str = "127.0.0.1", port: int = 5200):
        """Run the observability dashboard"""
        
        # Start background collection
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        async def startup():
            asyncio.create_task(self.start_background_collection())
        
        self.app.add_event_handler("startup", startup)
        
        print(f"🚀 S² Observability Dashboard starting on http://{host}:{port}")
        uvicorn.run(self.app, host=host, port=port, log_level="info")

def main():
    """CLI interface for observability dashboard"""
    import argparse
    
    parser = argparse.ArgumentParser(description="S² Observability Dashboard")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind to")
    parser.add_argument("--port", type=int, default=5200, help="Port to bind to")
    parser.add_argument("--background", action="store_true", help="Run in background mode")
    
    args = parser.parse_args()
    
    dashboard = S2ObservabilityDashboard()
    
    if args.background:
        # Just collect metrics without web interface
        async def collect_loop():
            while True:
                dashboard.collect_system_metrics()
                dashboard.collect_agent_metrics()
                dashboard.calculate_dora_metrics()
                await asyncio.sleep(30)
        
        asyncio.run(collect_loop())
    else:
        dashboard.run_dashboard(args.host, args.port)

if __name__ == "__main__":
    main()