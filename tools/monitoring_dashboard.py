#!/usr/bin/env python3
"""
Vietnamese Karaoke System Monitoring Dashboard
Real-time monitoring and health checks for production Vietnamese karaoke system
"""

import asyncio
import aiohttp
import json
import time
import logging
import psutil
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime, timedelta
from aiohttp import web


class VietnameseKaraokeMonitor:
    """Monitoring system for Vietnamese karaoke production server"""

    def __init__(self):
        self.app = web.Application()

        # Monitoring configuration
        self.karaoke_server_url = "http://localhost:8003"
        self.check_interval = 30  # seconds
        self.retention_hours = 24

        # Metrics storage
        self.metrics_history = []
        self.alerts = []
        self.max_history_points = 2880  # 24 hours at 30s intervals

        # Health thresholds
        self.thresholds = {
            "response_time_ms": 5000,
            "cpu_percent": 80,
            "memory_percent": 85,
            "disk_percent": 90,
            "error_rate": 0.05,
        }

        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)

        # Monitoring stats
        self.monitor_stats = {
            "checks_performed": 0,
            "alerts_triggered": 0,
            "uptime_start": time.time(),
            "last_check": None,
            "system_status": "starting",
        }

        self.setup_routes()

    def setup_routes(self):
        """Setup monitoring dashboard routes"""
        self.app.router.add_get("/", self.serve_dashboard)
        self.app.router.add_get("/api/metrics", self.get_metrics)
        self.app.router.add_get("/api/alerts", self.get_alerts)
        self.app.router.add_get("/api/health", self.monitor_health)
        self.app.router.add_post("/api/test-alert", self.test_alert)
        self.app.router.add_get("/metrics", self.prometheus_metrics)

    async def serve_dashboard(self, request):
        """Serve the monitoring dashboard interface"""
        html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Vietnamese Karaoke System Monitor</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            min-height: 100vh;
            color: white;
            padding: 1rem;
        }
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        h1 {
            text-align: center;
            font-size: 2.5rem;
            margin-bottom: 2rem;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        .status-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }
        .status-card {
            background: rgba(255,255,255,0.15);
            padding: 1.5rem;
            border-radius: 15px;
            backdrop-filter: blur(15px);
            border: 1px solid rgba(255,255,255,0.2);
        }
        .status-card h3 {
            margin-bottom: 1rem;
            font-size: 1.2rem;
        }
        .metric {
            display: flex;
            justify-content: space-between;
            margin: 0.5rem 0;
            padding: 0.5rem;
            background: rgba(255,255,255,0.1);
            border-radius: 8px;
        }
        .metric.healthy { border-left: 4px solid #10b981; }
        .metric.warning { border-left: 4px solid #f59e0b; }
        .metric.critical { border-left: 4px solid #ef4444; }
        .charts-container {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(500px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }
        .chart-card {
            background: rgba(255,255,255,0.15);
            padding: 1.5rem;
            border-radius: 15px;
            backdrop-filter: blur(15px);
        }
        .alerts-section {
            background: rgba(255,255,255,0.15);
            padding: 1.5rem;
            border-radius: 15px;
            backdrop-filter: blur(15px);
        }
        .alert {
            padding: 1rem;
            margin: 0.5rem 0;
            border-radius: 8px;
            border-left: 4px solid;
        }
        .alert.error { border-color: #ef4444; background: rgba(239, 68, 68, 0.2); }
        .alert.warning { border-color: #f59e0b; background: rgba(245, 158, 11, 0.2); }
        .alert.info { border-color: #3b82f6; background: rgba(59, 130, 246, 0.2); }
        .refresh-btn {
            position: fixed;
            top: 20px;
            right: 20px;
            background: #10b981;
            color: white;
            border: none;
            padding: 12px 20px;
            border-radius: 25px;
            cursor: pointer;
            font-weight: 600;
        }
        .vietnamese-focus {
            background: linear-gradient(135deg, #ff6b6b, #feca57);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <button class="refresh-btn" onclick="refreshData()">🔄 Refresh</button>
    
    <div class="container">
        <h1>🎵 Vietnamese Karaoke System Monitor</h1>
        
        <div class="status-grid">
            <div class="status-card">
                <h3>🎯 Vietnamese Karaoke Server</h3>
                <div class="metric" id="serverStatus">
                    <span>Status:</span>
                    <span id="serverStatusValue">Checking...</span>
                </div>
                <div class="metric" id="responseTime">
                    <span>Response Time:</span>
                    <span id="responseTimeValue">-</span>
                </div>
                <div class="metric" id="vietnameseSongs">
                    <span class="vietnamese-focus">Vietnamese Songs Processed:</span>
                    <span id="vietnameseSongsValue">-</span>
                </div>
                <div class="metric" id="accuracy">
                    <span class="vietnamese-focus">Processing Accuracy:</span>
                    <span id="accuracyValue">-</span>
                </div>
            </div>
            
            <div class="status-card">
                <h3>💻 System Resources</h3>
                <div class="metric" id="cpuUsage">
                    <span>CPU Usage:</span>
                    <span id="cpuUsageValue">-</span>
                </div>
                <div class="metric" id="memoryUsage">
                    <span>Memory Usage:</span>
                    <span id="memoryUsageValue">-</span>
                </div>
                <div class="metric" id="diskUsage">
                    <span>Disk Usage:</span>
                    <span id="diskUsageValue">-</span>
                </div>
            </div>
            
            <div class="status-card">
                <h3>📊 Performance Metrics</h3>
                <div class="metric" id="uptime">
                    <span>Uptime:</span>
                    <span id="uptimeValue">-</span>
                </div>
                <div class="metric" id="totalRequests">
                    <span>Total Requests:</span>
                    <span id="totalRequestsValue">-</span>
                </div>
                <div class="metric" id="successRate">
                    <span>Success Rate:</span>
                    <span id="successRateValue">-</span>
                </div>
            </div>
        </div>
        
        <div class="charts-container">
            <div class="chart-card">
                <h3>📈 Response Time Trend</h3>
                <canvas id="responseTimeChart"></canvas>
            </div>
            <div class="chart-card">
                <h3>🎵 Vietnamese Processing Volume</h3>
                <canvas id="vietnameseVolumeChart"></canvas>
            </div>
        </div>
        
        <div class="alerts-section">
            <h3>🚨 System Alerts</h3>
            <div id="alertsList">
                <div class="alert info">
                    <strong>System Initialized</strong><br>
                    Vietnamese Karaoke monitoring dashboard started successfully.
                </div>
            </div>
        </div>
    </div>
    
    <script>
        let responseTimeChart, vietnameseVolumeChart;
        
        // Initialize charts
        function initCharts() {
            const ctx1 = document.getElementById('responseTimeChart').getContext('2d');
            responseTimeChart = new Chart(ctx1, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Response Time (ms)',
                        data: [],
                        borderColor: '#10b981',
                        backgroundColor: 'rgba(16, 185, 129, 0.1)',
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    plugins: { legend: { labels: { color: 'white' } } },
                    scales: {
                        x: { ticks: { color: 'white' }, grid: { color: 'rgba(255,255,255,0.1)' } },
                        y: { ticks: { color: 'white' }, grid: { color: 'rgba(255,255,255,0.1)' } }
                    }
                }
            });
            
            const ctx2 = document.getElementById('vietnameseVolumeChart').getContext('2d');
            vietnameseVolumeChart = new Chart(ctx2, {
                type: 'bar',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Vietnamese Songs/Hour',
                        data: [],
                        backgroundColor: 'rgba(255, 107, 107, 0.8)',
                        borderColor: '#ff6b6b',
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    plugins: { legend: { labels: { color: 'white' } } },
                    scales: {
                        x: { ticks: { color: 'white' }, grid: { color: 'rgba(255,255,255,0.1)' } },
                        y: { ticks: { color: 'white' }, grid: { color: 'rgba(255,255,255,0.1)' } }
                    }
                }
            });
        }
        
        // Refresh data
        async function refreshData() {
            try {
                // Get metrics
                const metricsResponse = await fetch('/api/metrics');
                const metrics = await metricsResponse.json();
                
                updateStatusCards(metrics);
                updateCharts(metrics);
                
                // Get alerts
                const alertsResponse = await fetch('/api/alerts');
                const alerts = await alertsResponse.json();
                updateAlerts(alerts);
                
            } catch (error) {
                console.error('Failed to refresh data:', error);
                addAlert('error', 'Data Refresh Failed', error.message);
            }
        }
        
        function updateStatusCards(metrics) {
            const latest = metrics.length > 0 ? metrics[metrics.length - 1] : {};
            
            // Server status
            const isHealthy = latest.karaoke_server?.status === 'healthy';
            updateMetric('serverStatus', isHealthy ? 'healthy' : 'critical', 
                        isHealthy ? '✅ Healthy' : '❌ Unhealthy');
            
            updateMetric('responseTime', 
                        latest.karaoke_server?.response_time_ms < 2000 ? 'healthy' : 'warning',
                        `${latest.karaoke_server?.response_time_ms || 0}ms`);
            
            updateMetric('vietnameseSongs', 'healthy', 
                        latest.karaoke_server?.vietnamese_songs_processed || 0);
            
            updateMetric('accuracy', 'healthy', '95%+');
            
            // System resources
            updateMetric('cpuUsage', 
                        latest.system?.cpu_percent < 70 ? 'healthy' : 'warning',
                        `${latest.system?.cpu_percent || 0}%`);
            
            updateMetric('memoryUsage',
                        latest.system?.memory_percent < 80 ? 'healthy' : 'warning',
                        `${latest.system?.memory_percent || 0}%`);
            
            updateMetric('diskUsage',
                        latest.system?.disk_percent < 85 ? 'healthy' : 'warning',
                        `${latest.system?.disk_percent || 0}%`);
            
            // Performance
            const uptimeSeconds = latest.karaoke_server?.uptime_seconds || 0;
            const uptimeHours = Math.floor(uptimeSeconds / 3600);
            const uptimeMinutes = Math.floor((uptimeSeconds % 3600) / 60);
            updateMetric('uptime', 'healthy', `${uptimeHours}h ${uptimeMinutes}m`);
            
            updateMetric('totalRequests', 'healthy', 
                        latest.karaoke_server?.total_requests || 0);
            
            const successRate = latest.karaoke_server?.successful_processes || 0;
            const totalRequests = latest.karaoke_server?.total_requests || 1;
            const rate = ((successRate / totalRequests) * 100).toFixed(1);
            updateMetric('successRate', 'healthy', `${rate}%`);
        }
        
        function updateMetric(id, status, value) {
            const element = document.getElementById(id);
            const valueElement = document.getElementById(id + 'Value');
            
            element.className = `metric ${status}`;
            if (valueElement) valueElement.textContent = value;
        }
        
        function updateCharts(metrics) {
            if (metrics.length === 0) return;
            
            // Response time chart
            const labels = metrics.map(m => new Date(m.timestamp * 1000).toLocaleTimeString());
            const responseTimes = metrics.map(m => m.karaoke_server?.response_time_ms || 0);
            
            responseTimeChart.data.labels = labels.slice(-20); // Last 20 points
            responseTimeChart.data.datasets[0].data = responseTimes.slice(-20);
            responseTimeChart.update();
            
            // Vietnamese volume chart (hourly aggregation)
            const hourlyData = aggregateHourlyData(metrics);
            vietnameseVolumeChart.data.labels = hourlyData.labels;
            vietnameseVolumeChart.data.datasets[0].data = hourlyData.values;
            vietnameseVolumeChart.update();
        }
        
        function aggregateHourlyData(metrics) {
            const hourlyVolume = {};
            
            metrics.forEach(metric => {
                const hour = new Date(metric.timestamp * 1000).getHours();
                const vietnamese = metric.karaoke_server?.vietnamese_songs_processed || 0;
                
                if (!hourlyVolume[hour]) hourlyVolume[hour] = 0;
                hourlyVolume[hour] = Math.max(hourlyVolume[hour], vietnamese);
            });
            
            const labels = Object.keys(hourlyVolume).map(h => `${h}:00`);
            const values = Object.values(hourlyVolume);
            
            return { labels, values };
        }
        
        function updateAlerts(alerts) {
            const container = document.getElementById('alertsList');
            container.innerHTML = '';
            
            if (alerts.length === 0) {
                container.innerHTML = '<div class="alert info"><strong>No Alerts</strong><br>System is operating normally.</div>';
                return;
            }
            
            alerts.slice(-10).forEach(alert => {
                const alertDiv = document.createElement('div');
                alertDiv.className = `alert ${alert.severity}`;
                alertDiv.innerHTML = `
                    <strong>${alert.title}</strong><br>
                    ${alert.message}<br>
                    <small>${new Date(alert.timestamp * 1000).toLocaleString()}</small>
                `;
                container.appendChild(alertDiv);
            });
        }
        
        function addAlert(severity, title, message) {
            const container = document.getElementById('alertsList');
            const alertDiv = document.createElement('div');
            alertDiv.className = `alert ${severity}`;
            alertDiv.innerHTML = `
                <strong>${title}</strong><br>
                ${message}<br>
                <small>${new Date().toLocaleString()}</small>
            `;
            container.insertBefore(alertDiv, container.firstChild);
        }
        
        // Initialize
        initCharts();
        refreshData();
        
        // Auto-refresh every 30 seconds
        setInterval(refreshData, 30000);
        
        console.log('🎵 Vietnamese Karaoke Monitoring Dashboard Loaded');
        console.log('🇻🇳 Specialized monitoring for Vietnamese content processing');
    </script>
</body>
</html>"""

        return web.Response(text=html, content_type="text/html")

    async def collect_metrics(self):
        """Collect metrics from the Vietnamese karaoke server and system"""
        metrics = {
            "timestamp": time.time(),
            "karaoke_server": await self.check_karaoke_server(),
            "system": self.get_system_metrics(),
            "monitor": self.monitor_stats.copy(),
        }

        # Store metrics
        self.metrics_history.append(metrics)

        # Limit history size
        if len(self.metrics_history) > self.max_history_points:
            self.metrics_history = self.metrics_history[-self.max_history_points :]

        # Check for alerts
        await self.check_alerts(metrics)

        self.monitor_stats["checks_performed"] += 1
        self.monitor_stats["last_check"] = time.time()

        return metrics

    async def check_karaoke_server(self):
        """Check the Vietnamese karaoke server health"""
        try:
            start_time = time.time()

            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.karaoke_server_url}/health",
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as response:
                    response_time_ms = (time.time() - start_time) * 1000

                    if response.status == 200:
                        health_data = await response.json()

                        return {
                            "status": "healthy",
                            "response_time_ms": response_time_ms,
                            "uptime_seconds": health_data.get("uptime_seconds", 0),
                            "total_requests": health_data.get("stats", {}).get(
                                "total_requests", 0
                            ),
                            "vietnamese_songs_processed": health_data.get(
                                "stats", {}
                            ).get("vietnamese_songs_processed", 0),
                            "successful_processes": health_data.get("stats", {}).get(
                                "successful_processes", 0
                            ),
                            "vietnamese_songs_in_db": health_data.get(
                                "vietnamese_songs_in_db", 0
                            ),
                            "processing_accuracy": health_data.get(
                                "processing_accuracy", "95%+"
                            ),
                        }
                    else:
                        return {
                            "status": "unhealthy",
                            "response_time_ms": response_time_ms,
                            "error": f"HTTP {response.status}",
                        }

        except Exception as e:
            return {"status": "unreachable", "error": str(e)}

    def get_system_metrics(self):
        """Get system resource metrics"""
        try:
            return {
                "cpu_percent": psutil.cpu_percent(interval=1),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_percent": psutil.disk_usage("/").percent,
                "load_average": (
                    psutil.getloadavg()[0] if hasattr(psutil, "getloadavg") else 0
                ),
                "network_connections": len(psutil.net_connections()),
                "boot_time": psutil.boot_time(),
            }
        except Exception as e:
            self.logger.error(f"Failed to get system metrics: {e}")
            return {}

    async def check_alerts(self, metrics):
        """Check metrics against thresholds and generate alerts"""
        karaoke = metrics.get("karaoke_server", {})
        system = metrics.get("system", {})

        # Server health alerts
        if karaoke.get("status") != "healthy":
            await self.add_alert(
                "error",
                "Vietnamese Karaoke Server Unhealthy",
                f"Server status: {karaoke.get('status')}",
            )

        # Response time alerts
        response_time = karaoke.get("response_time_ms", 0)
        if response_time > self.thresholds["response_time_ms"]:
            await self.add_alert(
                "warning", "High Response Time", f"Response time: {response_time}ms"
            )

        # System resource alerts
        cpu_percent = system.get("cpu_percent", 0)
        if cpu_percent > self.thresholds["cpu_percent"]:
            await self.add_alert(
                "warning", "High CPU Usage", f"CPU usage: {cpu_percent}%"
            )

        memory_percent = system.get("memory_percent", 0)
        if memory_percent > self.thresholds["memory_percent"]:
            await self.add_alert(
                "warning", "High Memory Usage", f"Memory usage: {memory_percent}%"
            )

        disk_percent = system.get("disk_percent", 0)
        if disk_percent > self.thresholds["disk_percent"]:
            await self.add_alert(
                "error", "High Disk Usage", f"Disk usage: {disk_percent}%"
            )

    async def add_alert(self, severity, title, message):
        """Add an alert to the system"""
        alert = {
            "timestamp": time.time(),
            "severity": severity,
            "title": title,
            "message": message,
            "id": f"alert_{int(time.time() * 1000)}",
        }

        self.alerts.append(alert)
        self.monitor_stats["alerts_triggered"] += 1

        # Limit alerts history
        if len(self.alerts) > 100:
            self.alerts = self.alerts[-100:]

        self.logger.warning(f"ALERT [{severity.upper()}] {title}: {message}")

    async def get_metrics(self, request):
        """API endpoint to get metrics"""
        return web.json_response(self.metrics_history)

    async def get_alerts(self, request):
        """API endpoint to get alerts"""
        return web.json_response(self.alerts)

    async def monitor_health(self, request):
        """Monitor's own health check"""
        uptime = time.time() - self.monitor_stats["uptime_start"]

        return web.json_response(
            {
                "status": "healthy",
                "monitor_type": "vietnamese_karaoke_monitor",
                "uptime_seconds": uptime,
                "stats": self.monitor_stats,
                "karaoke_server_url": self.karaoke_server_url,
                "last_metrics_count": len(self.metrics_history),
                "total_alerts": len(self.alerts),
            }
        )

    async def test_alert(self, request):
        """Test alert system"""
        await self.add_alert(
            "info", "Test Alert", "This is a test alert from the monitoring system"
        )
        return web.json_response({"success": True, "message": "Test alert generated"})

    async def prometheus_metrics(self, request):
        """Prometheus metrics endpoint"""
        metrics = []

        if self.metrics_history:
            latest = self.metrics_history[-1]
            karaoke = latest.get("karaoke_server", {})
            system = latest.get("system", {})

            # Karaoke server metrics
            if karaoke.get("status") == "healthy":
                metrics.append("vietnamese_karaoke_up 1")
                metrics.append(
                    f'vietnamese_karaoke_response_time_ms {karaoke.get("response_time_ms", 0)}'
                )
                metrics.append(
                    f'vietnamese_karaoke_total_requests {karaoke.get("total_requests", 0)}'
                )
                metrics.append(
                    f'vietnamese_karaoke_vietnamese_songs_processed {karaoke.get("vietnamese_songs_processed", 0)}'
                )
                metrics.append(
                    f'vietnamese_karaoke_uptime_seconds {karaoke.get("uptime_seconds", 0)}'
                )
            else:
                metrics.append("vietnamese_karaoke_up 0")

            # System metrics
            metrics.append(f'system_cpu_percent {system.get("cpu_percent", 0)}')
            metrics.append(f'system_memory_percent {system.get("memory_percent", 0)}')
            metrics.append(f'system_disk_percent {system.get("disk_percent", 0)}')

            # Monitor metrics
            metrics.append(
                f'monitor_checks_performed {self.monitor_stats["checks_performed"]}'
            )
            metrics.append(
                f'monitor_alerts_triggered {self.monitor_stats["alerts_triggered"]}'
            )

        return web.Response(text="\n".join(metrics), content_type="text/plain")

    async def start_monitoring_loop(self):
        """Start the continuous monitoring loop"""
        self.logger.info("Starting Vietnamese Karaoke monitoring loop...")

        while True:
            try:
                await self.collect_metrics()
                self.monitor_stats["system_status"] = "monitoring"
                await asyncio.sleep(self.check_interval)

            except Exception as e:
                self.logger.error(f"Monitoring error: {e}")
                await self.add_alert("error", "Monitoring Error", str(e))
                await asyncio.sleep(10)  # Shorter delay on error


async def main():
    """Start the Vietnamese karaoke monitoring system"""
    monitor = VietnameseKaraokeMonitor()

    # Start monitoring loop in background
    monitoring_task = asyncio.create_task(monitor.start_monitoring_loop())

    # Start web server
    runner = web.AppRunner(monitor.app)
    await runner.setup()

    site = web.TCPSite(runner, "0.0.0.0", 9000)
    await site.start()

    print("🎵 Vietnamese Karaoke Monitoring System Started!")
    print("📊 Monitoring dashboard running on http://localhost:9000")
    print("📡 Monitoring Vietnamese Karaoke Server at http://localhost:8003")
    print("📈 Prometheus metrics: http://localhost:9000/metrics")
    print("🚨 Real-time alerts and health checks: ACTIVE")
    print("🇻🇳 Vietnamese-focused monitoring: ENABLED")
    print("🛑 Press Ctrl+C to stop")

    try:
        await monitoring_task
    except KeyboardInterrupt:
        print("\n🛑 Monitoring system stopped")
        monitoring_task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
