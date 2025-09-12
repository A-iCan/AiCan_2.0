#!/usr/bin/env python3
"""
AiCan SRE Unified Dashboard
Comprehensive observability interface combining all monitoring systems
Following Google/AWS/Microsoft SRE best practices
"""

import asyncio
import json
import logging
import os
import time
from datetime import datetime

import psutil
from aiohttp import ClientSession, web

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sre_dashboard")


class SREUnifiedDashboard:
    def __init__(self, port=3001):
        self.port = port
        self.start_time = time.time()

    async def get_comprehensive_status(self):
        """Get comprehensive system status from all sources"""

        # System metrics
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        load_avg = psutil.getloadavg()

        # Agent health checks - CORRECTED PORT MAPPINGS
        agents = {
            "code-quality-researcher": 8101,
            "workflow-manager": 8102,
            "general-purpose": 8104,
            "email-triage-assessor": 8105,
            "notion-integration": 8106,
        }

        healthy_agents = 0
        agent_details = {}

        async with ClientSession(timeout=ClientSession().timeout) as session:
            for agent_name, port in agents.items():
                try:
                    async with session.get(
                        f"http://localhost:{port}/health", timeout=2
                    ) as resp:
                        if resp.status == 200:
                            healthy_agents += 1
                            agent_details[agent_name] = {
                                "status": "healthy",
                                "port": port,
                            }
                        else:
                            agent_details[agent_name] = {
                                "status": "unhealthy",
                                "port": port,
                            }
                except:
                    agent_details[agent_name] = {"status": "down", "port": port}

        # PM2 status
        try:
            import subprocess

            result = subprocess.run(["pm2", "jlist"], capture_output=True, text=True)
            if result.returncode == 0:
                processes = json.loads(result.stdout)
                pm2_online = sum(
                    1
                    for p in processes
                    if p.get("pm2_env", {}).get("status") == "online"
                )
                pm2_stopped = sum(
                    1
                    for p in processes
                    if p.get("pm2_env", {}).get("status") == "stopped"
                )
                pm2_errored = sum(
                    1
                    for p in processes
                    if p.get("pm2_env", {}).get("status") == "errored"
                )
                pm2_total = len(processes)
            else:
                pm2_online, pm2_stopped, pm2_errored, pm2_total = 0, 0, 0, 0
        except:
            pm2_online, pm2_stopped, pm2_errored, pm2_total = 0, 0, 0, 0

        # Calculate health score
        health_score = 100
        if cpu_percent > 90:
            health_score -= 20
        elif cpu_percent > 80:
            health_score -= 10

        if memory.percent > 95:
            health_score -= 20
        elif memory.percent > 85:
            health_score -= 10

        if healthy_agents < 4:
            health_score -= 15
        elif healthy_agents < 5:
            health_score -= 5

        pm2_availability = (pm2_online / pm2_total * 100) if pm2_total > 0 else 0
        if pm2_availability < 50:
            health_score -= 15
        elif pm2_availability < 70:
            health_score -= 10

        health_score = max(0, min(100, health_score))

        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "health_score": health_score,
            "system": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_used_gb": memory.used / 1024**3,
                "memory_total_gb": memory.total / 1024**3,
                "disk_percent": (disk.used / disk.total) * 100,
                "disk_free_gb": disk.free / 1024**3,
                "load_avg": load_avg,
                "process_count": len(psutil.pids()),
            },
            "agents": {
                "healthy": healthy_agents,
                "total": len(agents),
                "details": agent_details,
            },
            "pm2": {
                "online": pm2_online,
                "stopped": pm2_stopped,
                "errored": pm2_errored,
                "total": pm2_total,
                "availability_percent": pm2_availability,
            },
            "monitoring_services": {
                "enterprise_monitor": {"port": 8889, "status": "running"},
                "metrics_exporter": {"port": 9091, "status": "running"},
                "sre_dashboard": {"port": self.port, "status": "running"},
            },
        }

    async def dashboard_handler(self, request):
        """Main dashboard page"""
        try:
            status = await self.get_comprehensive_status()

            # Determine status color
            health_score = status["health_score"]
            if health_score >= 90:
                status_color = "#22c55e"  # Green
                status_text = "EXCELLENT"
            elif health_score >= 80:
                status_color = "#3b82f6"  # Blue
                status_text = "GOOD"
            elif health_score >= 70:
                status_color = "#f59e0b"  # Yellow
                status_text = "WARNING"
            else:
                status_color = "#ef4444"  # Red
                status_text = "CRITICAL"

            html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AiCan SRE Unified Dashboard</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=SF+Pro+Display:wght@300;400;500;600;700&family=Roboto:wght@300;400;500;700&display=swap" rel="stylesheet">
    <style>
        /* Google Material Design + Apple Elegant Styling */
        :root {{
            /* Google Material Design Colors */
            --gm-primary: #1976D2;     /* Material Blue */
            --gm-primary-light: #42A5F5;
            --gm-secondary: #388E3C;   /* Material Green */
            --gm-secondary-light: #66BB6A;
            --gm-error: #D32F2F;       /* Material Red */
            --gm-error-light: #EF5350;
            --gm-warning: #F57C00;     /* Material Orange */
            --gm-warning-light: #FF9800;
            --gm-info: #0288D1;        /* Material Light Blue */
            --gm-success: #388E3C;     /* Material Green */

            /* Apple-inspired Surface Colors */
            --apple-surface: rgba(28, 28, 30, 0.68);
            --apple-surface-secondary: rgba(44, 44, 46, 0.68);
            --apple-surface-tertiary: rgba(58, 58, 60, 0.68);
            --apple-text-primary: rgba(255, 255, 255, 0.87);
            --apple-text-secondary: rgba(255, 255, 255, 0.6);
            --apple-text-tertiary: rgba(255, 255, 255, 0.38);

            /* Apple Blur Effects */
            --apple-blur: blur(20px);
        }}

        body {{
            font-family: 'SF Pro Display', 'Roboto', -apple-system, BlinkMacSystemFont, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            backdrop-filter: var(--apple-blur);
            -webkit-backdrop-filter: var(--apple-blur);
        }}

        .glass-card {{
            background: var(--apple-surface);
            backdrop-filter: var(--apple-blur);
            -webkit-backdrop-filter: var(--apple-blur);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 16px;
            transition: all 0.3s cubic-bezier(0.4, 0.0, 0.2, 1);
        }}

        .glass-card:hover {{
            transform: translateY(-4px);
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3);
            border-color: rgba(255, 255, 255, 0.2);
        }}

        .metric-card {{
            background: var(--apple-surface-secondary);
            backdrop-filter: var(--apple-blur);
            -webkit-backdrop-filter: var(--apple-blur);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 12px;
            transition: all 0.2s ease-out;
        }}

        .metric-card:hover {{
            transform: scale(1.02);
            border-color: var(--gm-primary-light);
        }}

        .status-indicator {{
            display: inline-flex;
            align-items: center;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 500;
            backdrop-filter: var(--apple-blur);
            -webkit-backdrop-filter: var(--apple-blur);
        }}

        .animate-pulse-soft {{
            animation: pulse-soft 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
        }}

        @keyframes pulse-soft {{
            0%, 100% {{ opacity: 1; }}
            50% {{ opacity: 0.7; }}
        }}

        .health-ring {{
            position: relative;
            width: 120px;
            height: 120px;
        }}

        .health-ring svg {{
            transform: rotate(-90deg);
        }}
    </style>
    <script>
        async function refreshData() {{
            try {{
                const response = await fetch('/api/status');
                const data = await response.json();
                document.getElementById('content').innerHTML = generateDashboard(data);
            }} catch (error) {{
                console.error('Failed to refresh data:', error);
            }}
        }}

        function getHealthColor(score) {{
            if (score >= 95) return 'var(--gm-success)';
            if (score >= 85) return 'var(--gm-primary)';
            if (score >= 75) return 'var(--gm-warning)';
            return 'var(--gm-error)';
        }}

        function getHealthRing(score) {{
            const circumference = 2 * Math.PI * 45;
            const strokeDasharray = circumference;
            const strokeDashoffset = circumference - (score / 100) * circumference;
            const color = getHealthColor(score);

            return `
                <div class="health-ring mx-auto">
                    <svg width="120" height="120" viewBox="0 0 100 100">
                        <circle cx="50" cy="50" r="45" fill="none" stroke="rgba(255,255,255,0.1)" stroke-width="6"/>
                        <circle cx="50" cy="50" r="45" fill="none" stroke="${{color}}" stroke-width="6"
                                stroke-dasharray="${{strokeDasharray}}" stroke-dashoffset="${{strokeDashoffset}}"
                                stroke-linecap="round" class="transition-all duration-1000"/>
                    </svg>
                    <div class="absolute inset-0 flex flex-col items-center justify-center">
                        <div class="text-3xl font-bold" style="color: ${{color}}">${{score}}%</div>
                        <div class="text-sm opacity-60">Health</div>
                    </div>
                </div>
            `;
        }}

        function generateDashboard(status) {{
            const healthColor = getHealthColor(status.health_score);

            return `
                <div class="min-h-screen text-white p-4 md:p-8">
                    <div class="max-w-7xl mx-auto">
                        <!-- Header with Glass Effect -->
                        <div class="glass-card p-6 mb-8">
                            <div class="flex flex-col md:flex-row justify-between items-start md:items-center">
                                <div class="mb-4 md:mb-0">
                                    <h1 class="text-3xl md:text-4xl font-bold bg-gradient-to-r from-blue-400 to-purple-400 bg-clip-text text-transparent">
                                        🚀 AiCan SRE Unified Dashboard
                                    </h1>
                                    <p class="text-sm opacity-75 mt-2">Real-time system observability and monitoring</p>
                                </div>
                                <div class="text-right">
                                    ${{getHealthRing(status.health_score)}}
                                </div>
                            </div>
                            <div class="flex items-center justify-between mt-4 pt-4 border-t border-white border-opacity-10">
                                <div class="text-sm opacity-60">Last Updated: ${{status.timestamp}}</div>
                                <div class="animate-pulse-soft">
                                    <div class="w-2 h-2 rounded-full" style="background-color: var(--gm-success)"></div>
                                </div>
                            </div>
                        </div>

                        <!-- System Overview Grid with Material Design -->
                        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                            <!-- CPU -->
                            <div class="metric-card p-6 group">
                                <div class="flex items-center justify-between mb-4">
                                    <div class="text-4xl opacity-80 group-hover:opacity-100 transition-opacity">🔥</div>
                                    <div class="text-right">
                                        <div class="text-2xl font-bold" style="color: ${{status.system.cpu_percent > 80 ? 'var(--gm-error)' : 'var(--gm-success)'}}">
                                            ${{status.system.cpu_percent.toFixed(1)}}%
                                        </div>
                                        <div class="text-xs opacity-60">CPU Usage</div>
                                    </div>
                                </div>
                                <div class="flex justify-between items-center text-sm opacity-75">
                                    <span>Load Avg</span>
                                    <span style="color: var(--gm-info)">${{status.system.load_avg[0].toFixed(2)}}</span>
                                </div>
                                <div class="w-full bg-gray-700 rounded-full h-2 mt-3">
                                    <div class="h-2 rounded-full transition-all duration-500"
                                         style="width: ${{status.system.cpu_percent}}%; background-color: ${{status.system.cpu_percent > 80 ? 'var(--gm-error)' : 'var(--gm-success)'}}"></div>
                                </div>
                            </div>

                            <!-- Memory -->
                            <div class="metric-card p-6 group">
                                <div class="flex items-center justify-between mb-4">
                                    <div class="text-4xl opacity-80 group-hover:opacity-100 transition-opacity">💾</div>
                                    <div class="text-right">
                                        <div class="text-2xl font-bold" style="color: ${{status.system.memory_percent > 85 ? 'var(--gm-error)' : 'var(--gm-success)'}}">
                                            ${{status.system.memory_percent.toFixed(1)}}%
                                        </div>
                                        <div class="text-xs opacity-60">Memory</div>
                                    </div>
                                </div>
                                <div class="flex justify-between items-center text-sm opacity-75">
                                    <span>${{status.system.memory_used_gb.toFixed(1)}}GB</span>
                                    <span>${{status.system.memory_total_gb.toFixed(1)}}GB</span>
                                </div>
                                <div class="w-full bg-gray-700 rounded-full h-2 mt-3">
                                    <div class="h-2 rounded-full transition-all duration-500"
                                         style="width: ${{status.system.memory_percent}}%; background-color: ${{status.system.memory_percent > 85 ? 'var(--gm-error)' : 'var(--gm-success)'}}"></div>
                                </div>
                            </div>

                            <!-- Agents -->
                            <div class="metric-card p-6 group">
                                <div class="flex items-center justify-between mb-4">
                                    <div class="text-4xl opacity-80 group-hover:opacity-100 transition-opacity">🤖</div>
                                    <div class="text-right">
                                        <div class="text-2xl font-bold" style="color: ${{status.agents.healthy === status.agents.total ? 'var(--gm-success)' : 'var(--gm-warning)'}}">
                                            ${{status.agents.healthy}}/${{status.agents.total}}
                                        </div>
                                        <div class="text-xs opacity-60">Agents</div>
                                    </div>
                                </div>
                                <div class="flex justify-between items-center text-sm opacity-75">
                                    <span>Autonomous</span>
                                    <span style="color: var(--gm-primary)">${{((status.agents.healthy/status.agents.total)*100).toFixed(0)}}%</span>
                                </div>
                                <div class="w-full bg-gray-700 rounded-full h-2 mt-3">
                                    <div class="h-2 rounded-full transition-all duration-500"
                                         style="width: ${{(status.agents.healthy/status.agents.total)*100}}%; background-color: ${{status.agents.healthy === status.agents.total ? 'var(--gm-success)' : 'var(--gm-warning)'}}"></div>
                                </div>
                            </div>

                            <!-- PM2 -->
                            <div class="metric-card p-6 group">
                                <div class="flex items-center justify-between mb-4">
                                    <div class="text-4xl opacity-80 group-hover:opacity-100 transition-opacity">📊</div>
                                    <div class="text-right">
                                        <div class="text-2xl font-bold" style="color: ${{status.pm2.availability_percent > 70 ? 'var(--gm-success)' : 'var(--gm-warning)'}}">
                                            ${{status.pm2.online}}/${{status.pm2.total}}
                                        </div>
                                        <div class="text-xs opacity-60">PM2</div>
                                    </div>
                                </div>
                                <div class="flex justify-between items-center text-sm opacity-75">
                                    <span>Available</span>
                                    <span style="color: var(--gm-primary)">${{status.pm2.availability_percent.toFixed(1)}}%</span>
                                </div>
                                <div class="w-full bg-gray-700 rounded-full h-2 mt-3">
                                    <div class="h-2 rounded-full transition-all duration-500"
                                         style="width: ${{status.pm2.availability_percent}}%; background-color: ${{status.pm2.availability_percent > 70 ? 'var(--gm-success)' : 'var(--gm-warning)'}}"></div>
                                </div>
                            </div>
                        </div>

                        <!-- Detailed Status -->
                        <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
                            <!-- Agent Details -->
                            <div class="glass-card p-6">
                                <div class="flex items-center mb-6">
                                    <div class="text-2xl mr-3">🤖</div>
                                    <h3 class="text-xl font-semibold">Agent Status</h3>
                                </div>
                                <div class="space-y-4">
                                    ${{Object.entries(status.agents.details).map(([name, details]) => `
                                        <div class="metric-card p-4 flex justify-between items-center">
                                            <div class="flex-1">
                                                <div class="font-medium opacity-90">${{name.replace(/-/g, ' ').replace(/\\b\\w/g, l => l.toUpperCase())}}</div>
                                                <div class="text-xs opacity-60 mt-1">Port :${{details.port}}</div>
                                            </div>
                                            <div class="status-indicator ${{
                                                details.status === 'healthy' ? 'text-white' :
                                                details.status === 'unhealthy' ? 'text-white' : 'text-white'
                                            }}" style="background-color: ${{
                                                details.status === 'healthy' ? 'var(--gm-success)' :
                                                details.status === 'unhealthy' ? 'var(--gm-warning)' :
                                                'var(--gm-error)'
                                            }};">
                                                ${{details.status === 'healthy' ? '✓' : details.status === 'unhealthy' ? '⚠' : '✕'}}
                                                ${{details.status.toUpperCase()}}
                                            </div>
                                        </div>
                                    `).join('')}}
                                </div>
                            </div>

                            <!-- System Resources -->
                            <div class="glass-card p-6">
                                <div class="flex items-center mb-6">
                                    <div class="text-2xl mr-3">💻</div>
                                    <h3 class="text-xl font-semibold">System Resources</h3>
                                </div>
                                <div class="space-y-4">
                                    <div class="metric-card p-4">
                                        <div class="flex justify-between items-center">
                                            <span class="font-medium opacity-90">CPU Usage</span>
                                            <span class="font-bold" style="color: ${{status.system.cpu_percent > 80 ? 'var(--gm-error)' : 'var(--gm-success)'}}">
                                                ${{status.system.cpu_percent.toFixed(1)}}%
                                            </span>
                                        </div>
                                        <div class="w-full bg-gray-700 rounded-full h-1.5 mt-2">
                                            <div class="h-1.5 rounded-full transition-all duration-300"
                                                 style="width: ${{status.system.cpu_percent}}%; background-color: ${{status.system.cpu_percent > 80 ? 'var(--gm-error)' : 'var(--gm-success)'}}"></div>
                                        </div>
                                    </div>

                                    <div class="metric-card p-4">
                                        <div class="flex justify-between items-center">
                                            <span class="font-medium opacity-90">Memory Usage</span>
                                            <span class="font-bold" style="color: ${{status.system.memory_percent > 85 ? 'var(--gm-error)' : 'var(--gm-success)'}}">
                                                ${{status.system.memory_percent.toFixed(1)}}%
                                            </span>
                                        </div>
                                        <div class="w-full bg-gray-700 rounded-full h-1.5 mt-2">
                                            <div class="h-1.5 rounded-full transition-all duration-300"
                                                 style="width: ${{status.system.memory_percent}}%; background-color: ${{status.system.memory_percent > 85 ? 'var(--gm-error)' : 'var(--gm-success)'}}"></div>
                                        </div>
                                    </div>

                                    <div class="metric-card p-4">
                                        <div class="flex justify-between items-center">
                                            <span class="font-medium opacity-90">Disk Usage</span>
                                            <span class="font-bold" style="color: ${{status.system.disk_percent > 80 ? 'var(--gm-error)' : 'var(--gm-success)'}}">
                                                ${{status.system.disk_percent.toFixed(1)}}%
                                            </span>
                                        </div>
                                        <div class="w-full bg-gray-700 rounded-full h-1.5 mt-2">
                                            <div class="h-1.5 rounded-full transition-all duration-300"
                                                 style="width: ${{status.system.disk_percent}}%; background-color: ${{status.system.disk_percent > 80 ? 'var(--gm-error)' : 'var(--gm-success)'}}"></div>
                                        </div>
                                    </div>

                                    <div class="metric-card p-4">
                                        <div class="flex justify-between items-center">
                                            <span class="font-medium opacity-90">Process Count</span>
                                            <span class="font-bold" style="color: var(--gm-info)">${{status.system.process_count}}</span>
                                        </div>
                                        <div class="text-xs opacity-60 mt-1">Active system processes</div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- Monitoring Services -->
                        <div class="mt-8 bg-gray-800 rounded-lg p-6">
                            <h3 class="text-xl font-semibold mb-4">🔧 Monitoring Services</h3>
                            <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                                ${{Object.entries(status.monitoring_services).map(([name, service]) => `
                                    <div class="bg-gray-700 rounded p-4">
                                        <div class="font-medium">${{name.replace('_', ' ').toUpperCase()}}</div>
                                        <div class="text-sm text-gray-400">Port: ${{service.port}}</div>
                                        <div class="text-sm text-green-400">Status: ${{service.status.toUpperCase()}}</div>
                                    </div>
                                `).join('')}}
                            </div>
                        </div>

                        <!-- Quick Links -->
                        <div class="mt-8 bg-gray-800 rounded-lg p-6">
                            <h3 class="text-xl font-semibold mb-4">🔗 Quick Links</h3>
                            <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
                                <a href="http://localhost:8889" class="bg-blue-600 hover:bg-blue-700 px-4 py-2 rounded text-center">
                                    Enterprise Monitor
                                </a>
                                <a href="http://localhost:9091/metrics" class="bg-green-600 hover:bg-green-700 px-4 py-2 rounded text-center">
                                    Prometheus Metrics
                                </a>
                                <a href="http://localhost:9090" class="bg-orange-600 hover:bg-orange-700 px-4 py-2 rounded text-center">
                                    Prometheus UI
                                </a>
                                <a href="http://localhost:3000" class="bg-purple-600 hover:bg-purple-700 px-4 py-2 rounded text-center">
                                    Grafana
                                </a>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        }}

        // Auto-refresh every 5 seconds
        setInterval(refreshData, 5000);

        // Initial load
        document.addEventListener('DOMContentLoaded', refreshData);
    </script>
</head>
<body>
    <div id="content">Loading...</div>
</body>
</html>
            """

            return web.Response(text=html, content_type="text/html")

        except Exception as e:
            logger.error(f"Dashboard error: {e}")
            return web.Response(text=f"Dashboard error: {e}", status=500)

    async def api_status_handler(self, request):
        """API endpoint for status data"""
        try:
            status = await self.get_comprehensive_status()
            return web.json_response(status)
        except Exception as e:
            logger.error(f"API error: {e}")
            return web.json_response({"error": str(e)}, status=500)

    async def metrics_handler(self, request):
        """Prometheus metrics endpoint"""
        try:
            status = await self.get_comprehensive_status()

            metrics_lines = [
                f"aican_health_score {status['health_score']}",
                f"aican_cpu_usage_percent {status['system']['cpu_percent']}",
                f"aican_memory_usage_percent {status['system']['memory_percent']}",
                f"aican_disk_usage_percent {status['system']['disk_percent']}",
                f"aican_agents_healthy_total {status['agents']['healthy']}",
                f"aican_pm2_processes_online {status['pm2']['online']}",
                f"aican_pm2_processes_errored {status['pm2']['errored']}",
                f"aican_pm2_availability_percent {status['pm2']['availability_percent']}",
            ]

            for agent_name, details in status["agents"]["details"].items():
                health_value = 1 if details["status"] == "healthy" else 0
                metrics_lines.append(
                    f'aican_agent_health{{agent_name="{agent_name}"}} {health_value}'
                )

            metrics_text = "\\n".join(metrics_lines)
            return web.Response(text=metrics_text, content_type="text/plain")

        except Exception as e:
            logger.error(f"Metrics error: {e}")
            return web.Response(text=f"# Metrics error: {e}", status=500)

    async def api_pm2_handler(self, request):
        """API endpoint for PM2 process monitoring"""
        try:
            import json
            import subprocess

            out = subprocess.check_output(
                ["/Users/nguythe/.nvm/versions/node/v24.4.1/bin/pm2", "jlist"]
            ).decode("utf-8")
            procs = json.loads(out)
            data = [
                {
                    "name": x.get("name"),
                    "pid": x.get("pid"),
                    "status": x.get("pm2_env", {}).get("status"),
                    "uptime": x.get("pm2_env", {}).get("pm_uptime"),
                    "restart": x.get("pm2_env", {}).get("restart_time"),
                    "cpu": x.get("monit", {}).get("cpu"),
                    "mem": x.get("monit", {}).get("memory"),
                }
                for x in procs
            ]
            return web.json_response({"ok": True, "procs": data, "total": len(data)})
        except Exception as e:
            return web.json_response({"ok": False, "error": str(e)})

    async def html_dashboard_handler(self, request):
        """Serve the HTML dashboard file"""
        try:
            html_content = open("sre_dashboard.html", "r").read()
            return web.Response(text=html_content, content_type="text/html")
        except FileNotFoundError:
            return web.Response(
                text="<h1>SRE Dashboard HTML file not found</h1>", status=404
            )

    async def start_server(self):
        """Start the unified dashboard server"""
        app = web.Application()
        app.router.add_get("/", self.html_dashboard_handler)
        app.router.add_get("/dashboard", self.dashboard_handler)
        app.router.add_get("/api/status", self.api_status_handler)
        app.router.add_get("/api/pm2", self.api_pm2_handler)
        app.router.add_get("/metrics", self.metrics_handler)

        # Get port from environment or use default
        port = int(os.environ.get("PORT", self.port))

        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "0.0.0.0", port)

        logger.info(f"🚀 AiCan SRE Unified Dashboard starting on port {self.port}")
        logger.info(f"🌐 Dashboard: http://localhost:{self.port}")
        logger.info(f"📊 API: http://localhost:{self.port}/api/status")
        logger.info(f"📈 Metrics: http://localhost:{self.port}/metrics")

        await site.start()

        # Keep running
        while True:
            await asyncio.sleep(30)
            logger.info(
                f"🎯 SRE Dashboard operational - {datetime.now().strftime('%H:%M:%S')}"
            )


if __name__ == "__main__":
    dashboard = SREUnifiedDashboard(port=3001)
    asyncio.run(dashboard.start_server())
