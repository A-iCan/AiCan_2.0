#!/usr/bin/env python3
"""
🚀 Enterprise Health Monitor - Live Data Feeds
Real-time SRE-grade monitoring with actual system metrics
"""
import asyncio
import json
import os
import subprocess
from datetime import datetime

import psutil


class EnterpriseHealthDashboard:
    def __init__(self):
        self.running = True

    def clear_screen(self):
        print("\033[2J\033[H", end="", flush=True)

    def get_system_metrics(self):
        """Get real system metrics"""
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=0.1)
            cpu_count = psutil.cpu_count()
            load_avg = os.getloadavg()

            # Memory metrics
            memory = psutil.virtual_memory()

            # Disk metrics
            disk = psutil.disk_usage("/")

            # Network metrics (if available)
            try:
                network = psutil.net_io_counters()
                net_data = {
                    "bytes_sent": network.bytes_sent,
                    "bytes_recv": network.bytes_recv,
                    "packets_sent": network.packets_sent,
                    "packets_recv": network.packets_recv,
                }
            except Exception:
                net_data = {
                    "bytes_sent": 0,
                    "bytes_recv": 0,
                    "packets_sent": 0,
                    "packets_recv": 0,
                }

            return {
                "cpu": {
                    "percent": cpu_percent,
                    "count": cpu_count,
                    "load_avg": load_avg,
                },
                "memory": {
                    "total": memory.total,
                    "available": memory.available,
                    "percent": memory.percent,
                    "used": memory.used,
                },
                "disk": {
                    "total": disk.total,
                    "used": disk.used,
                    "free": disk.free,
                    "percent": round((disk.used / disk.total) * 100, 1),
                },
                "network": net_data,
                "processes": len(psutil.pids()),
            }
        except Exception as e:
            return {"error": str(e)}

    def check_autonomous_agents(self):
        """Check autonomous agent processes"""
        try:
            result = subprocess.run(["ps", "aux"], capture_output=True, text=True)
            agents = {}
            agent_keywords = {
                "code_quality": "code-quality-researcher",
                "workflow": "workflow-manager",
                "general_purpose": "general-purpose",
                "email_triage": "email-triage-assessor",
                "notion_integration": "notion-integration",
            }

            for line in result.stdout.split("\n"):
                if "python3" in line and "aaa_system/agents" in line:
                    parts = line.split()
                    if len(parts) > 10:
                        pid = parts[1]
                        cpu = parts[2]
                        mem = parts[3]

                        for keyword, name in agent_keywords.items():
                            if keyword in line:
                                agents[name] = {
                                    "status": "healthy",
                                    "pid": pid,
                                    "cpu_percent": cpu,
                                    "memory_percent": mem,
                                    "uptime": "running",
                                }

            # Add missing agents as offline
            for name in agent_keywords.values():
                if name not in agents:
                    agents[name] = {
                        "status": "offline",
                        "pid": "N/A",
                        "cpu_percent": "0",
                        "memory_percent": "0",
                    }

            return agents
        except Exception as e:
            return {"error": str(e)}

    def check_pm2_status(self):
        """Get PM2 process status with real data"""
        try:
            result = subprocess.run(["pm2", "jlist"], capture_output=True, text=True)
            if result.returncode == 0:
                processes = json.loads(result.stdout)
                online = sum(
                    1
                    for p in processes
                    if p.get("pm2_env", {}).get("status") == "online"
                )
                stopped = sum(
                    1
                    for p in processes
                    if p.get("pm2_env", {}).get("status") == "stopped"
                )
                errored = sum(
                    1
                    for p in processes
                    if p.get("pm2_env", {}).get("status") == "errored"
                )

                # Get key processes
                key_processes = []
                for proc in processes[:8]:  # Top 8 processes
                    name = proc.get("name", "unknown")
                    status = proc.get("pm2_env", {}).get("status", "unknown")
                    memory = proc.get("monit", {}).get("memory", 0)
                    cpu = proc.get("monit", {}).get("cpu", 0)

                    key_processes.append(
                        {
                            "name": name,
                            "status": status,
                            "memory_mb": (
                                round(memory / (1024 * 1024), 1) if memory else 0
                            ),
                            "cpu_percent": cpu,
                        }
                    )

                return {
                    "total": len(processes),
                    "online": online,
                    "stopped": stopped,
                    "errored": errored,
                    "processes": key_processes,
                }
        except Exception as e:
            return {
                "total": 0,
                "online": 0,
                "stopped": 0,
                "errored": 0,
                "error": str(e),
            }

    def check_synergy_health(self):
        """Check Synergy system health with real connectivity tests"""
        synergy_endpoints = {
            8201: "Synergy Hub",
            8202: "Synergy Collab",
            8203: "Synergy Sidecar-1",
            8204: "Synergy Sidecar-2",
        }

        health_status = {}
        for port, name in synergy_endpoints.items():
            try:
                result = subprocess.run(
                    [
                        "curl",
                        "-s",
                        "--connect-timeout",
                        "2",
                        f"http://localhost:{port}/health",
                    ],
                    capture_output=True,
                    text=True,
                    timeout=3,
                )
                if result.returncode == 0 and result.stdout:
                    health_status[name] = {
                        "status": "healthy",
                        "port": port,
                        "response": "OK",
                    }
                else:
                    health_status[name] = {
                        "status": "unreachable",
                        "port": port,
                        "response": "No response",
                    }
            except subprocess.TimeoutExpired:
                health_status[name] = {
                    "status": "timeout",
                    "port": port,
                    "response": "Timeout",
                }
            except Exception as e:
                health_status[name] = {
                    "status": "error",
                    "port": port,
                    "response": str(e)[:30],
                }

        return health_status

    def check_monitoring_servers(self):
        """Check background monitoring servers"""
        servers = {8888: "Enterprise Monitor 1", 8889: "Enterprise Monitor 2"}

        server_status = {}
        for port, name in servers.items():
            try:
                result = subprocess.run(
                    ["lsof", "-i", f":{port}"], capture_output=True, text=True
                )
                if result.returncode == 0 and result.stdout.strip():
                    server_status[name] = {"status": "running", "port": port}
                else:
                    server_status[name] = {"status": "stopped", "port": port}
            except Exception:
                server_status[name] = {"status": "unknown", "port": port}

        return server_status

    def generate_health_score(self, system_metrics, agents, pm2_status, synergy_health):
        """Generate overall health score"""
        score = 100

        # System health impact
        if system_metrics.get("cpu", {}).get("percent", 0) > 80:
            score -= 15
        if system_metrics.get("memory", {}).get("percent", 0) > 85:
            score -= 15
        if system_metrics.get("disk", {}).get("percent", 0) > 90:
            score -= 10

        # Agent health impact
        healthy_agents = sum(1 for a in agents.values() if a.get("status") == "healthy")
        total_agents = len(agents)
        if total_agents > 0:
            agent_ratio = healthy_agents / total_agents
            score -= (1 - agent_ratio) * 20

        # PM2 health impact
        if pm2_status["total"] > 0:
            pm2_ratio = pm2_status["online"] / pm2_status["total"]
            score -= (1 - pm2_ratio) * 15

        # Synergy health impact
        healthy_synergy = sum(
            1 for s in synergy_health.values() if s.get("status") == "healthy"
        )
        total_synergy = len(synergy_health)
        if total_synergy > 0:
            synergy_ratio = healthy_synergy / total_synergy
            score -= (1 - synergy_ratio) * 10

        return max(0, round(score, 1))

    def display_enterprise_dashboard(
        self, system_metrics, agents, pm2_status, synergy_health, monitoring_servers
    ):
        """Display comprehensive enterprise dashboard"""
        self.clear_screen()

        # Header
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        health_score = self.generate_health_score(
            system_metrics, agents, pm2_status, synergy_health
        )

        print("🚀 " + "=" * 80 + " 🚀")
        print("📊 AiCan Dev Platform - Enterprise SRE Monitoring Dashboard")
        print(f"⏰ {timestamp} | Health Score: {health_score}% | Auto-refresh: 5s")

        # Health indicator
        if health_score >= 90:
            health_status = "🟢 EXCELLENT"
        elif health_score >= 75:
            health_status = "🟡 GOOD"
        elif health_score >= 60:
            health_status = "🟠 WARNING"
        else:
            health_status = "🔴 CRITICAL"

        print(f"📈 System Status: {health_status}")
        print("🚀 " + "=" * 80 + " 🚀")
        print()

        # System Resources Section
        print("💻 SYSTEM RESOURCES & PERFORMANCE")
        print("-" * 60)
        if "error" not in system_metrics:
            cpu = system_metrics["cpu"]
            memory = system_metrics["memory"]
            disk = system_metrics["disk"]

            print(
                f"  🔥 CPU Usage:    {cpu['percent']:6.1f}% | "
                f"Cores: {cpu['count']} | Load: {cpu['load_avg'][0]:.2f}"
            )
            print(
                f"  💾 Memory Usage: {memory['percent']:6.1f}% | "
                f"Used: {memory['used']//1024//1024:,}MB / "
                f"{memory['total']//1024//1024:,}MB"
            )
            print(
                f"  💿 Disk Usage:   {disk['percent']:6.1f}% | "
                f"Free: {disk['free']//1024//1024//1024:.1f}GB / "
                f"{disk['total']//1024//1024//1024:.1f}GB"
            )
            print(f"  🔢 Processes:    {system_metrics['processes']:6d} total running")
        else:
            print(f"  ❌ Error collecting system metrics: {system_metrics['error']}")
        print()

        # Autonomous Agents Section
        print("🤖 AUTONOMOUS AGENT ECOSYSTEM")
        print("-" * 60)
        if "error" not in agents:
            for name, info in agents.items():
                status_icon = "✅" if info["status"] == "healthy" else "❌"
                pid = info.get("pid", "N/A")
                cpu = info.get("cpu_percent", "0")
                mem = info.get("memory_percent", "0")
                print(f"  {status_icon} {name:<25} PID:{pid:<8} CPU:{cpu}% MEM:{mem}%")
        else:
            print(f"  ❌ Error checking agents: {agents['error']}")
        print()

        # PM2 Process Management Section
        print("📊 PM2 PROCESS ECOSYSTEM")
        print("-" * 60)
        if "error" not in pm2_status:
            total = pm2_status["total"]
            online = pm2_status["online"]
            stopped = pm2_status["stopped"]
            errored = pm2_status["errored"]
            availability = (online / total * 100) if total > 0 else 0

            print(
                f"  📈 Overview:     {online}/{total} online | "
                f"Availability: {availability:.1f}%"
            )
            print(
                f"  📊 Status:       Online:{online} "
                f"Stopped:{stopped} Errored:{errored}"
            )
            print("  🔝 Top Processes:")

            for proc in pm2_status.get("processes", [])[:5]:
                status_icon = "✅" if proc["status"] == "online" else "❌"
                print(
                    f"    {status_icon} {proc['name']:<20} {proc['status']:<8} CPU:{proc['cpu_percent']}% MEM:{proc['memory_mb']}MB"
                )
        else:
            print(
                f"  ❌ Error checking PM2: {pm2_status.get('error', 'Unknown error')}"
            )
        print()

        # Synergy System Section
        print("🌀 SYNERGY INTEGRATION STATUS")
        print("-" * 60)
        for name, info in synergy_health.items():
            status_icon = "✅" if info["status"] == "healthy" else "❌"
            port = info["port"]
            response = info["response"][:20]
            print(f"  {status_icon} {name:<20} Port:{port} Status:{response}")
        print()

        # Background Monitoring Servers Section
        print("🔧 ENTERPRISE MONITORING INFRASTRUCTURE")
        print("-" * 60)
        for name, info in monitoring_servers.items():
            status_icon = "✅" if info["status"] == "running" else "❌"
            port = info["port"]
            status = info["status"]
            print(f"  {status_icon} {name:<25} Port:{port} Status:{status}")
        print()

        # Summary Section
        healthy_agents_count = sum(
            1 for a in agents.values() if a.get("status") == "healthy"
        )
        total_agents_count = len(agents)
        healthy_synergy_count = sum(
            1 for s in synergy_health.values() if s.get("status") == "healthy"
        )
        total_synergy_count = len(synergy_health)
        running_servers_count = sum(
            1 for s in monitoring_servers.values() if s.get("status") == "running"
        )

        print("🎯 OPERATIONAL SUMMARY")
        print("-" * 60)
        print(
            f"  🏥 Health Score:        {health_score}% "
            f"({health_status.split()[1]})"
        )
        print(
            f"  🤖 Autonomous Agents:   "
            f"{healthy_agents_count}/{total_agents_count} healthy"
        )
        print(
            f"  📊 PM2 Processes:       "
            f"{pm2_status.get('online', 0)}/{pm2_status.get('total', 0)} online"
        )
        print(
            f"  🌀 Synergy Components:  "
            f"{healthy_synergy_count}/{total_synergy_count} healthy"
        )
        print(f"  🔧 Monitor Servers:     {running_servers_count}/2 running")
        print()

        # Alerts Section
        alerts = []
        if "error" not in system_metrics:
            if system_metrics["cpu"]["percent"] > 80:
                alerts.append("HIGH CPU USAGE")
            if system_metrics["memory"]["percent"] > 85:
                alerts.append("HIGH MEMORY USAGE")
            if system_metrics["disk"]["percent"] > 90:
                alerts.append("LOW DISK SPACE")

        if healthy_agents_count < total_agents_count:
            alerts.append(f"{total_agents_count - healthy_agents_count} AGENTS OFFLINE")

        if pm2_status.get("errored", 0) > 0:
            alerts.append(f"{pm2_status['errored']} PM2 PROCESSES ERRORED")

        print("🚨 ALERTS & NOTIFICATIONS")
        print("-" * 60)
        if alerts:
            for alert in alerts:
                print(f"  ⚠️  {alert}")
        else:
            print("  ✅ All systems operating within normal parameters")

        print()
        print("🚀 " + "=" * 80 + " 🚀")

    async def run_enterprise_monitoring(self):
        """Main enterprise monitoring loop"""
        print("🚀 Starting Enterprise SRE-Grade Health Monitoring...")
        print("   Real-time system metrics, agent health, and process monitoring")
        print("   Press Ctrl+C to stop")

        await asyncio.sleep(2)

        while self.running:
            try:
                # Collect all enterprise metrics
                system_metrics = self.get_system_metrics()
                agents = self.check_autonomous_agents()
                pm2_status = self.check_pm2_status()
                synergy_health = self.check_synergy_health()
                monitoring_servers = self.check_monitoring_servers()

                # Display enterprise dashboard
                self.display_enterprise_dashboard(
                    system_metrics,
                    agents,
                    pm2_status,
                    synergy_health,
                    monitoring_servers,
                )

                # Wait 5 seconds before next refresh
                await asyncio.sleep(5)

            except KeyboardInterrupt:
                self.running = False
                print("\n🛑 Enterprise monitoring stopped")
                break
            except Exception as e:
                print(f"❌ Monitoring error: {e}")
                await asyncio.sleep(5)


if __name__ == "__main__":
    dashboard = EnterpriseHealthDashboard()
    asyncio.run(dashboard.run_enterprise_monitoring())
