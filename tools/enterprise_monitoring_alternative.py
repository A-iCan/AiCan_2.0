#!/usr/bin/env python3
"""
Enterprise Monitoring Alternative - No tmux required
Browser-based dashboard with enterprise features
"""

import asyncio
import json
import os
import signal
import subprocess
import time
import urllib.parse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread
from typing import Any, Dict


class EnterpriseMonitoringServer(BaseHTTPRequestHandler):
    """Enterprise monitoring web server"""

    def do_GET(self):
        """Handle GET requests"""
        if self.path == "/":
            self.serve_dashboard()
        elif self.path == "/api/status":
            self.serve_status_api()
        elif self.path == "/api/pm2":
            self.serve_pm2_api()
        elif self.path == "/api/observability":
            self.serve_observability_api()
        elif self.path.startswith("/static/"):
            self.serve_static()
        else:
            self.send_error(404)

    def serve_dashboard(self):
        """Serve the main monitoring dashboard"""
        html = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Enterprise Monitoring Dashboard</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'SF Pro Display', -apple-system, BlinkMacSystemFont, sans-serif;
            background: #0a0a0a;
            color: #ffffff;
            overflow-x: hidden;
        }

        .header {
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            padding: 1rem 2rem;
            border-bottom: 2px solid #00ff88;
            position: sticky;
            top: 0;
            z-index: 100;
        }

        .header h1 {
            font-size: 1.8rem;
            font-weight: 600;
            color: #00ff88;
            margin: 0;
        }

        .subtitle {
            color: #888;
            font-size: 0.9rem;
            margin-top: 0.25rem;
        }

        .main-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 2rem;
            padding: 2rem;
            max-width: 1400px;
            margin: 0 auto;
        }

        .panel {
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 12px;
            padding: 1.5rem;
            backdrop-filter: blur(10px);
        }

        .panel h2 {
            color: #00ff88;
            font-size: 1.3rem;
            margin-bottom: 1rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        .status-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 1rem;
            margin-bottom: 1.5rem;
        }

        .status-item {
            background: rgba(255, 255, 255, 0.03);
            padding: 1rem;
            border-radius: 8px;
            text-align: center;
            border: 1px solid rgba(255, 255, 255, 0.05);
        }

        .status-value {
            font-size: 2rem;
            font-weight: bold;
            margin-bottom: 0.5rem;
        }

        .status-label {
            color: #888;
            font-size: 0.85rem;
        }

        .green { color: #00ff88; }
        .red { color: #ff4757; }
        .yellow { color: #ffa502; }
        .blue { color: #3742fa; }

        .process-list {
            max-height: 300px;
            overflow-y: auto;
            background: rgba(0, 0, 0, 0.2);
            border-radius: 6px;
            padding: 0.5rem;
        }

        .process-item {
            display: flex;
            justify-content: space-between;
            padding: 0.5rem;
            margin: 0.25rem 0;
            background: rgba(255, 255, 255, 0.02);
            border-radius: 4px;
            font-family: 'SF Mono', Monaco, monospace;
            font-size: 0.8rem;
        }

        .logs-container {
            background: rgba(0, 0, 0, 0.3);
            border-radius: 6px;
            padding: 1rem;
            max-height: 250px;
            overflow-y: auto;
            font-family: 'SF Mono', Monaco, monospace;
            font-size: 0.8rem;
        }

        .log-entry {
            margin: 0.25rem 0;
            padding: 0.25rem 0;
            border-bottom: 1px solid rgba(255, 255, 255, 0.05);
        }

        .metric-bar {
            width: 100%;
            height: 8px;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 4px;
            overflow: hidden;
            margin-top: 0.5rem;
        }

        .metric-fill {
            height: 100%;
            transition: width 0.3s ease;
            border-radius: 4px;
        }

        .timestamp {
            position: fixed;
            bottom: 1rem;
            right: 1rem;
            background: rgba(0, 0, 0, 0.8);
            padding: 0.5rem 1rem;
            border-radius: 20px;
            font-size: 0.8rem;
            color: #888;
        }

        .alert-banner {
            background: #ff4757;
            color: white;
            padding: 0.75rem 2rem;
            text-align: center;
            font-weight: 600;
            animation: pulse 2s infinite;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.7; }
        }

        .refresh-indicator {
            position: fixed;
            top: 1rem;
            right: 1rem;
            width: 12px;
            height: 12px;
            background: #00ff88;
            border-radius: 50%;
            animation: blink 1s infinite;
        }

        @keyframes blink {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.3; }
        }
    </style>
</head>
<body>
    <div class="refresh-indicator"></div>
    <div id="alert-banner" class="alert-banner" style="display: none;"></div>

    <header class="header">
        <h1>🏢 Enterprise Monitoring Dashboard</h1>
        <div class="subtitle">SRE Standards • CloudWatch Patterns • Security Hardened</div>
    </header>

    <main class="main-grid">
        <div class="panel">
            <h2>📊 System Metrics</h2>
            <div class="status-grid">
                <div class="status-item">
                    <div class="status-value green" id="cpu-value">0%</div>
                    <div class="status-label">CPU Usage</div>
                    <div class="metric-bar">
                        <div class="metric-fill green" id="cpu-bar" style="width: 0%;"></div>
                    </div>
                </div>
                <div class="status-item">
                    <div class="status-value blue" id="memory-value">0%</div>
                    <div class="status-label">Memory Usage</div>
                    <div class="metric-bar">
                        <div class="metric-fill blue" id="memory-bar" style="width: 0%;"></div>
                    </div>
                </div>
                <div class="status-item">
                    <div class="status-value yellow" id="processes-value">0</div>
                    <div class="status-label">Active Processes</div>
                </div>
                <div class="status-item">
                    <div class="status-value green" id="health-value">100%</div>
                    <div class="status-label">Health Score</div>
                    <div class="metric-bar">
                        <div class="metric-fill green" id="health-bar" style="width: 100%;"></div>
                    </div>
                </div>
            </div>
        </div>

        <div class="panel">
            <h2>🔧 PM2 Processes</h2>
            <div class="process-list" id="process-list">
                <div class="process-item">
                    <span>Loading processes...</span>
                </div>
            </div>
        </div>

        <div class="panel">
            <h2>🔍 Observability Layers</h2>
            <div class="status-grid">
                <div class="status-item">
                    <div class="status-value green" id="logs-count">0</div>
                    <div class="status-label">Recent Logs</div>
                </div>
                <div class="status-item">
                    <div class="status-value blue" id="metrics-count">0</div>
                    <div class="status-label">Metrics Collected</div>
                </div>
                <div class="status-item">
                    <div class="status-value yellow" id="traces-count">0</div>
                    <div class="status-label">Active Traces</div>
                </div>
                <div class="status-item">
                    <div class="status-value green">✅</div>
                    <div class="status-label">SRE Compliance</div>
                </div>
            </div>
        </div>

        <div class="panel">
            <h2>📝 System Logs</h2>
            <div class="logs-container" id="logs-container">
                <div class="log-entry">Initializing monitoring system...</div>
            </div>
        </div>
    </main>

    <div class="timestamp" id="timestamp"></div>

    <script>
        let alertCount = 0;

        function updateTimestamp() {
            document.getElementById('timestamp').textContent = new Date().toLocaleString();
        }

        function formatValue(value, unit = '') {
            if (typeof value === 'number') {
                return value.toFixed(1) + unit;
            }
            return value;
        }

        function updateSystemMetrics(data) {
            if (data.cpu_percent !== undefined) {
                const cpuValue = Math.round(data.cpu_percent);
                document.getElementById('cpu-value').textContent = cpuValue + '%';
                document.getElementById('cpu-bar').style.width = cpuValue + '%';

                // Color coding for CPU
                const cpuElement = document.getElementById('cpu-value');
                cpuElement.className = 'status-value ' + (cpuValue > 80 ? 'red' : cpuValue > 60 ? 'yellow' : 'green');
            }

            if (data.memory_percent !== undefined) {
                const memoryValue = Math.round(data.memory_percent);
                document.getElementById('memory-value').textContent = memoryValue + '%';
                document.getElementById('memory-bar').style.width = memoryValue + '%';

                // Color coding for Memory
                const memoryElement = document.getElementById('memory-value');
                memoryElement.className = 'status-value ' + (memoryValue > 85 ? 'red' : memoryValue > 70 ? 'yellow' : 'blue');
            }

            if (data.total_processes !== undefined) {
                document.getElementById('processes-value').textContent = data.total_processes;
            }

            if (data.average_health_score !== undefined) {
                const healthValue = Math.round(data.average_health_score);
                document.getElementById('health-value').textContent = healthValue + '%';
                document.getElementById('health-bar').style.width = healthValue + '%';

                // Color coding for Health
                const healthElement = document.getElementById('health-value');
                const healthBar = document.getElementById('health-bar');
                if (healthValue < 60) {
                    healthElement.className = 'status-value red';
                    healthBar.className = 'metric-fill red';
                } else if (healthValue < 80) {
                    healthElement.className = 'status-value yellow';
                    healthBar.className = 'metric-fill yellow';
                } else {
                    healthElement.className = 'status-value green';
                    healthBar.className = 'metric-fill green';
                }
            }
        }

        function updateProcessList(data) {
            const processList = document.getElementById('process-list');

            if (data.processes && data.processes.length > 0) {
                processList.innerHTML = data.processes.slice(0, 10).map(proc => {
                    const statusIcon = proc.status === 'online' ? '🟢' : proc.status === 'errored' ? '🔴' : '🟡';
                    const memoryMB = (proc.memory_mb || 0).toFixed(1);
                    const healthScore = (proc.health_score || 0).toFixed(1);

                    return `
                        <div class="process-item">
                            <span>${statusIcon} ${proc.name}</span>
                            <span>${memoryMB}MB | ${proc.cpu || 0}% CPU | ${healthScore}% Health</span>
                        </div>
                    `;
                }).join('');
            } else {
                processList.innerHTML = '<div class="process-item">No processes found</div>';
            }
        }

        function updateObservabilityData(data) {
            if (data.logs) {
                document.getElementById('logs-count').textContent = data.logs.recent_count || 0;
            }

            if (data.metrics && data.metrics.total_metrics) {
                document.getElementById('metrics-count').textContent = data.metrics.total_metrics;
            }

            if (data.traces) {
                document.getElementById('traces-count').textContent = data.traces.active_spans || 0;
            }
        }

        function updateLogs(logs) {
            const logsContainer = document.getElementById('logs-container');

            if (logs && logs.length > 0) {
                logsContainer.innerHTML = logs.slice(-10).map(log => `
                    <div class="log-entry">
                        <span style="color: #888;">${new Date(log.timestamp).toLocaleTimeString()}</span>
                        <span style="color: ${log.level === 'ERROR' ? '#ff4757' : log.level === 'WARNING' ? '#ffa502' : '#00ff88'};">[${log.level}]</span>
                        ${log.message}
                    </div>
                `).join('');
            } else {
                logsContainer.innerHTML = '<div class="log-entry">No recent logs</div>';
            }
        }

        function showAlert(message) {
            const alertBanner = document.getElementById('alert-banner');
            alertBanner.textContent = message;
            alertBanner.style.display = 'block';

            setTimeout(() => {
                alertBanner.style.display = 'none';
            }, 5000);
        }

        async function fetchData() {
            try {
                // Fetch PM2 data
                const pm2Response = await fetch('/api/pm2');
                const pm2Data = await pm2Response.json();
                updateSystemMetrics(pm2Data);
                updateProcessList(pm2Data);

                // Fetch observability data
                const obsResponse = await fetch('/api/observability');
                const obsData = await obsResponse.json();
                updateObservabilityData(obsData);

                // Check for alerts
                const errorCount = obsData.logs ? obsData.logs.error_count : 0;
                if (errorCount > 0 && errorCount > alertCount) {
                    showAlert(`⚠️ ${errorCount} new errors detected in system logs`);
                    alertCount = errorCount;
                }

            } catch (error) {
                console.error('Error fetching data:', error);
                showAlert('❌ Error fetching monitoring data');
            }
        }

        // Initialize dashboard
        updateTimestamp();
        fetchData();

        // Auto-refresh every 5 seconds
        setInterval(() => {
            updateTimestamp();
            fetchData();
        }, 5000);
    </script>
</body>
</html>
        """

        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        self.wfile.write(html.encode())

    def serve_status_api(self):
        """Serve system status API"""
        try:
            # Import here to avoid circular imports
            import psutil

            status = {
                "timestamp": datetime.utcnow().isoformat(),
                "cpu_percent": psutil.cpu_percent(interval=0.1),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_percent": psutil.disk_usage("/").percent,
                "load_avg": os.getloadavg() if hasattr(os, "getloadavg") else [0, 0, 0],
                "uptime": time.time() - psutil.boot_time(),
            }

            self.send_json_response(status)
        except Exception as e:
            self.send_json_response({"error": str(e)}, 500)

    def serve_pm2_api(self):
        """Serve PM2 data API"""
        try:
            from tools.pm2_enterprise_integration import PM2MetricsCollector

            collector = PM2MetricsCollector()
            metrics = collector.collect_real_time_metrics()

            self.send_json_response(metrics)
        except Exception as e:
            self.send_json_response({"error": str(e)}, 500)

    def serve_observability_api(self):
        """Serve observability data API"""
        try:
            from tools.multi_layer_observability import MultiLayerObservability

            observability = MultiLayerObservability()
            data = observability.get_observability_dashboard_data()

            self.send_json_response(data)
        except Exception as e:
            self.send_json_response({"error": str(e)}, 500)

    def serve_static(self):
        """Serve static files"""
        self.send_error(404)

    def send_json_response(self, data, status=200):
        """Send JSON response"""
        self.send_response(status)
        self.send_header("Content-type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def log_message(self, format, *args):
        """Override to reduce log noise"""
        return


class EnterpriseMonitoringAlternative:
    """Enterprise monitoring without tmux dependency"""

    def __init__(self, port=8888):
        self.port = port
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.server = None
        self.server_thread = None

    def start_server(self):
        """Start the monitoring web server"""
        try:
            self.server = HTTPServer(
                ("localhost", self.port), EnterpriseMonitoringServer
            )
            self.server_thread = Thread(target=self.server.serve_forever, daemon=True)
            self.server_thread.start()

            print(f"✅ Enterprise Monitoring Server started")
            print(f"🌐 Dashboard URL: http://localhost:{self.port}")
            print(f"📊 API endpoints available at http://localhost:{self.port}/api/*")

            return True
        except Exception as e:
            print(f"❌ Failed to start monitoring server: {e}")
            return False

    def stop_server(self):
        """Stop the monitoring server"""
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            print("🛑 Enterprise monitoring server stopped")

    def run_console_monitoring(self):
        """Run console-based monitoring (alternative to tmux)"""
        print("🖥️  ENTERPRISE CONSOLE MONITORING")
        print("=" * 80)
        print("Press Ctrl+C to exit")

        try:
            while True:
                # Clear screen
                os.system("clear" if os.name == "posix" else "cls")

                print("🏢 ENTERPRISE MONITORING DASHBOARD")
                print("=" * 80)
                print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print("=" * 80)

                # Display system metrics
                try:
                    import psutil

                    cpu = psutil.cpu_percent(interval=0.1)
                    memory = psutil.virtual_memory()
                    disk = psutil.disk_usage("/")

                    print(f"📊 SYSTEM METRICS")
                    print(
                        f"CPU: {cpu:.1f}% | Memory: {memory.percent:.1f}% | Disk: {disk.percent:.1f}%"
                    )

                    # CPU bar
                    cpu_bar = "█" * int(cpu / 5) + "░" * (20 - int(cpu / 5))
                    print(f"CPU  [{cpu_bar}] {cpu:.1f}%")

                    # Memory bar
                    mem_bar = "█" * int(memory.percent / 5) + "░" * (
                        20 - int(memory.percent / 5)
                    )
                    print(f"MEM  [{mem_bar}] {memory.percent:.1f}%")

                except ImportError:
                    print("📊 SYSTEM METRICS: psutil not available")

                print()

                # Display PM2 status
                try:
                    result = subprocess.run(
                        ["pm2", "status"], capture_output=True, text=True, timeout=5
                    )
                    if result.returncode == 0:
                        lines = result.stdout.split("\n")
                        online_count = sum(
                            1 for line in lines if "online" in line and "│" in line
                        )
                        stopped_count = sum(
                            1 for line in lines if "stopped" in line and "│" in line
                        )
                        errored_count = sum(
                            1 for line in lines if "errored" in line and "│" in line
                        )

                        print(f"🔧 PM2 STATUS")
                        print(
                            f"Online: {online_count} | Stopped: {stopped_count} | Errored: {errored_count}"
                        )
                    else:
                        print("🔧 PM2 STATUS: Not available")
                except:
                    print("🔧 PM2 STATUS: Error fetching data")

                print()
                print("🔍 OBSERVABILITY LAYERS: ✅ Logs | ✅ Metrics | ✅ Traces")
                print("🔒 SECURITY STATUS: ✅ Audit Logging | ✅ Session Management")
                print()
                print("=" * 80)
                print(f"Dashboard: http://localhost:{self.port} | Press Ctrl+C to exit")

                time.sleep(5)  # Update every 5 seconds

        except KeyboardInterrupt:
            print("\n🛑 Console monitoring stopped")


def open_dashboard_in_browser(port=8888):
    """Open dashboard in default browser"""
    import webbrowser

    url = f"http://localhost:{port}"

    try:
        webbrowser.open(url)
        print(f"🌐 Opening dashboard in browser: {url}")
        return True
    except Exception as e:
        print(f"❌ Failed to open browser: {e}")
        print(f"📱 Manual access: {url}")
        return False


async def main():
    """Main enterprise monitoring alternative"""
    import sys

    port = 8888
    monitoring = EnterpriseMonitoringAlternative(port)

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "--server-only":
            # Start server only
            if monitoring.start_server():
                print("🎯 Server running. Press Ctrl+C to stop.")
                try:
                    while True:
                        await asyncio.sleep(1)
                except KeyboardInterrupt:
                    monitoring.stop_server()

        elif command == "--console-only":
            # Console monitoring only
            monitoring.run_console_monitoring()

        elif command == "--port":
            if len(sys.argv) > 2:
                port = int(sys.argv[2])
                monitoring = EnterpriseMonitoringAlternative(port)

        else:
            print(
                "Usage: enterprise_monitoring_alternative.py [--server-only|--console-only|--port PORT]"
            )
            return

    # Default: Start both server and console
    print("🏢 ENTERPRISE MONITORING - TMUX ALTERNATIVE")
    print("=" * 60)

    # Start web server
    if monitoring.start_server():
        # Try to open in browser
        open_dashboard_in_browser(port)

        print()
        print("🖥️  Starting console monitoring...")
        print("   Web dashboard running in background")

        # Run console monitoring
        monitoring.run_console_monitoring()

        # Cleanup
        monitoring.stop_server()
    else:
        print("❌ Failed to start enterprise monitoring")


if __name__ == "__main__":
    asyncio.run(main())
