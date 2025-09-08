#!/usr/bin/env python3
"""
🌀 AiCan Synergy Integration Dashboard
Real-time monitoring of all platform components in current terminal
"""
import asyncio
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime


class SynergyDashboard:
    def __init__(self):
        self.running = True
        self.processes = {}

    def clear_screen(self):
        os.system("clear")

    def get_timestamp(self):
        return datetime.now().strftime("%H:%M:%S")

    def get_agent_status(self):
        """Check autonomous agent status"""
        try:
            result = subprocess.run(["ps", "aux"], capture_output=True, text=True)
            agents = []
            for line in result.stdout.split("\n"):
                if "python3" in line and any(
                    agent in line
                    for agent in [
                        "code_quality",
                        "workflow",
                        "general_purpose",
                        "email_triage",
                        "notion_integration",
                    ]
                ):
                    parts = line.split()
                    if len(parts) > 10:
                        pid = parts[1]
                        cpu = parts[2]
                        mem = parts[3]
                        agent_name = "unknown"
                        if "code_quality" in line:
                            agent_name = "code-quality-researcher"
                        elif "workflow" in line:
                            agent_name = "workflow-manager"
                        elif "general_purpose" in line:
                            agent_name = "general-purpose"
                        elif "email_triage" in line:
                            agent_name = "email-triage-assessor"
                        elif "notion_integration" in line:
                            agent_name = "notion-integration"
                        agents.append(
                            f"  ✅ {agent_name:<20} PID:{pid:<8} CPU:{cpu}% MEM:{mem}%"
                        )
            return agents if agents else ["  ❌ No autonomous agents detected"]
        except Exception as e:
            return [f"  ⚠️ Error checking agent status: {e}"]

    def get_pm2_status(self):
        """Get PM2 process status"""
        try:
            result = subprocess.run(["pm2", "jlist"], capture_output=True, text=True)
            if result.returncode == 0:
                processes = json.loads(result.stdout)
                online = sum(
                    1
                    for p in processes
                    if p.get("pm2_env", {}).get("status") == "online"
                )
                total = len(processes)
                status_lines = [f"  📊 PM2 Status: {online}/{total} processes online"]

                # Show key services
                for proc in processes[:10]:  # Show first 10
                    name = proc.get("name", "unknown")
                    status = proc.get("pm2_env", {}).get("status", "unknown")
                    memory = proc.get("monit", {}).get("memory", 0)
                    cpu = proc.get("monit", {}).get("cpu", 0)

                    if status == "online":
                        status_icon = "✅"
                        mem_mb = round(memory / (1024 * 1024), 1) if memory else 0
                        status_lines.append(
                            f"  {status_icon} {name:<20} CPU:{cpu}% MEM:{mem_mb}MB"
                        )
                    else:
                        status_lines.append(f"  ❌ {name:<20} {status}")

                return status_lines
            return ["  ⚠️ PM2 not accessible"]
        except Exception as e:
            return [f"  ❌ Error checking PM2 status: {e}"]

    def get_synergy_health(self):
        """Check Synergy component health"""
        synergy_ports = {
            8201: "Synergy Hub",
            8202: "Synergy Collab",
            8203: "Synergy Sidecar-1",
            8204: "Synergy Sidecar-2",
        }

        health_status = []
        for port, name in synergy_ports.items():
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
                )
                if result.returncode == 0:
                    health_status.append(f"  ✅ {name:<20} Port:{port} - Healthy")
                else:
                    health_status.append(f"  ❌ {name:<20} Port:{port} - Offline")
            except Exception:
                health_status.append(f"  ⚠️ {name:<20} Port:{port} - Error")

        return health_status

    def get_system_resources(self):
        """Get system resource usage"""
        try:
            # Get CPU and memory info
            top_result = subprocess.run(
                ["top", "-l", "1"], capture_output=True, text=True
            )
            resources = []

            for line in top_result.stdout.split("\n"):
                if "CPU usage" in line:
                    resources.append(f"  🔥 {line.strip()}")
                elif "PhysMem" in line:
                    resources.append(f"  💾 {line.strip()}")
                elif "Load Avg" in line:
                    resources.append(f"  ⚖️ {line.strip()}")

            # Get process count
            ps_result = subprocess.run(["ps", "aux"], capture_output=True, text=True)
            process_count = len(ps_result.stdout.split("\n")) - 1
            resources.append(f"  🔢 Total Processes: {process_count}")

            return resources if resources else ["  ⚠️ Resource info unavailable"]
        except Exception as e:
            return [f"  ❌ Error getting resource info: {e}"]

    def get_recent_logs(self):
        """Get recent activity from PM2 logs"""
        try:
            result = subprocess.run(
                ["pm2", "logs", "--lines", "3", "--nostream"],
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                lines = result.stdout.split("\n")[:8]  # First 8 lines
                return ["  📋 Recent PM2 Activity:"] + [
                    f"    {line}" for line in lines if line.strip()
                ]
            return ["  ⚠️ No recent PM2 logs"]
        except Exception as e:
            return [f"  ❌ Error getting logs: {e}"]

    def display_dashboard(self):
        """Display comprehensive dashboard"""
        self.clear_screen()

        # Header
        print("🌀 " + "=" * 70 + " 🌀")
        print("🚀 AiCan Dev Platform - Live Synergy Integration Dashboard")
        print(
            f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
            f"Refresh: 3s | Press Ctrl+C to exit"
        )
        print("🌀 " + "=" * 70 + " 🌀")
        print()

        # Autonomous Agents Status
        print("🤖 AUTONOMOUS AGENTS (5/5 Required)")
        print("-" * 50)
        agents = self.get_agent_status()
        for agent in agents:
            print(agent)
        print()

        # PM2 Ecosystem Status
        print("📊 PM2 ECOSYSTEM STATUS")
        print("-" * 50)
        pm2_status = self.get_pm2_status()
        for status in pm2_status:
            print(status)
        print()

        # Synergy Component Health
        print("🌀 SYNERGY SYSTEM HEALTH")
        print("-" * 50)
        synergy_health = self.get_synergy_health()
        for health in synergy_health:
            print(health)
        print()

        # System Resources
        print("📈 SYSTEM RESOURCES")
        print("-" * 50)
        resources = self.get_system_resources()
        for resource in resources:
            print(resource)
        print()

        # Recent Activity
        print("📋 RECENT ACTIVITY")
        print("-" * 50)
        logs = self.get_recent_logs()
        for log in logs:
            print(log)
        print()

        # Status Summary
        agent_count = len([a for a in self.get_agent_status() if "✅" in a])
        pm2_online = 0
        try:
            pm2_info = self.get_pm2_status()[0]
            if "/" in pm2_info:
                pm2_online = int(pm2_info.split()[2].split("/")[0])
        except Exception:
            pass

        synergy_online = len([h for h in self.get_synergy_health() if "✅" in h])

        print("🎯 OPERATIONAL SUMMARY")
        print("-" * 50)
        print(f"  🤖 Autonomous Agents: {agent_count}/5 Active")
        print(f"  📊 PM2 Processes: {pm2_online} Online")
        print(f"  🌀 Synergy Components: {synergy_online}/4 Healthy")

        # Overall status
        if agent_count >= 4 and pm2_online >= 20 and synergy_online >= 2:
            print("  🟢 Status: OPERATIONAL - Enterprise-grade monitoring active")
        elif agent_count >= 3 and pm2_online >= 15:
            print("  🟡 Status: PARTIAL - Core services operational")
        else:
            print("  🔴 Status: DEGRADED - Investigation required")

        print("🌀 " + "=" * 70 + " 🌀")

    def signal_handler(self, signum, frame):
        """Handle Ctrl+C gracefully"""
        print("\n\n🛑 Shutting down Synergy Dashboard...")
        self.running = False
        sys.exit(0)

    async def run_dashboard(self):
        """Main dashboard loop"""
        signal.signal(signal.SIGINT, self.signal_handler)

        print("🚀 Starting AiCan Synergy Integration Dashboard...")
        print("   Press Ctrl+C to exit")
        time.sleep(2)

        while self.running:
            try:
                self.display_dashboard()
                await asyncio.sleep(3)  # Refresh every 3 seconds
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ Dashboard error: {e}")
                await asyncio.sleep(5)

        print("✅ Dashboard stopped")


if __name__ == "__main__":
    dashboard = SynergyDashboard()
    asyncio.run(dashboard.run_dashboard())
