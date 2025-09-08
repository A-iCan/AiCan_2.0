#!/usr/bin/env python3
"""
Real-time monitoring for OpenAI deployment system
Shows live status during the 88-minute test
"""

import asyncio
import json
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path


class RealtimeMonitor:
    """Real-time monitor for deployment system"""

    def __init__(self):
        self.start_time = time.time()

    def clear_screen(self):
        """Clear terminal screen"""
        os.system("clear" if os.name == "posix" else "cls")

    def get_test_status(self):
        """Get current test status"""
        status = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "test_running": False,
            "test_pid": None,
            "runtime_minutes": 0,
            "agents_running": 0,
            "persistence_active": False,
            "resource_usage": {},
            "recent_logs": [],
        }

        # Check if 88-minute test is running
        try:
            result = subprocess.run(["ps", "aux"], capture_output=True, text=True)
            for line in result.stdout.split("\n"):
                if "comprehensive_88min_test.py" in line:
                    parts = line.split()
                    if len(parts) > 1:
                        status["test_running"] = True
                        status["test_pid"] = int(parts[1])
                        break
        except:
            pass

        # Count running agents
        try:
            agent_count = 0
            for line in result.stdout.split("\n"):
                if "test_agent.py" in line and "grep" not in line:
                    agent_count += 1
            status["agents_running"] = agent_count
        except:
            pass

        # Check persistence manager
        try:
            for line in result.stdout.split("\n"):
                if "agent_persistence_system.py" in line:
                    status["persistence_active"] = True
                    break
        except:
            pass

        # Get resource usage
        try:
            import psutil

            status["resource_usage"] = {
                "cpu": psutil.cpu_percent(interval=0.1),
                "memory": psutil.virtual_memory().percent,
                "disk": psutil.disk_usage("/").percent,
            }
        except:
            pass

        # Runtime calculation
        if status["test_running"]:
            status["runtime_minutes"] = (time.time() - self.start_time) / 60

        # Get recent logs
        try:
            log_files = list(
                Path("/Users/nguythe/AiCan_2.0/logs").glob("comprehensive_88min_*.log")
            )
            if log_files:
                latest_log = max(log_files, key=lambda x: x.stat().st_mtime)
                with open(latest_log, "r") as f:
                    lines = f.readlines()
                    status["recent_logs"] = [line.strip() for line in lines[-5:]]
        except:
            pass

        return status

    def display_status(self, status):
        """Display current status"""
        self.clear_screen()

        print("=" * 80)
        print("🤖 OPENAI DEPLOYMENT SYSTEM - REAL-TIME MONITOR")
        print("=" * 80)
        print(f"Time: {status['timestamp']}")

        # Test Status
        print(f"\n📊 88-MINUTE TEST STATUS:")
        if status["test_running"]:
            print(f"   ✅ RUNNING (PID: {status['test_pid']})")
            print(f"   ⏱️  Runtime: {status['runtime_minutes']:.1f} minutes")
            remaining = 88 - status["runtime_minutes"]
            print(
                f"   ⏳ Remaining: {remaining:.1f} minutes ({remaining/88*100:.1f}% complete)"
            )
        else:
            print("   ❌ NOT RUNNING")

        # Agent Status
        print(f"\n🚀 AGENT STATUS:")
        print(f"   Agents Running: {status['agents_running']}")
        print(
            f"   Persistence Manager: {'✅ Active' if status['persistence_active'] else '❌ Inactive'}"
        )

        # Resource Usage
        if status["resource_usage"]:
            resources = status["resource_usage"]
            print(f"\n📈 RESOURCE USAGE:")
            print(f"   CPU: {resources.get('cpu', 0):.1f}%")
            print(f"   Memory: {resources.get('memory', 0):.1f}%")
            print(f"   Disk: {resources.get('disk', 0):.1f}%")

            # Resource status indicators
            cpu_status = (
                "🟢"
                if resources.get("cpu", 0) < 80
                else "🟡"
                if resources.get("cpu", 0) < 90
                else "🔴"
            )
            mem_status = (
                "🟢"
                if resources.get("memory", 0) < 80
                else "🟡"
                if resources.get("memory", 0) < 90
                else "🔴"
            )
            print(f"   Status: CPU {cpu_status} Memory {mem_status}")

        # Recent Logs
        print(f"\n📝 RECENT LOG ENTRIES:")
        for log_line in status.get("recent_logs", [])[-3:]:
            if log_line:
                # Extract relevant parts from log line
                if " - " in log_line:
                    parts = log_line.split(" - ")
                    if len(parts) >= 3:
                        timestamp = parts[0]
                        level = parts[2] if len(parts) > 2 else ""
                        message = parts[-1]
                        print(f"   {timestamp[-8:]} {level}: {message[:60]}")

        print("\n" + "=" * 80)
        print("Press Ctrl+C to stop monitoring")
        print("Updates every 5 seconds")

    async def run(self, duration_minutes: int = 88):
        """Run real-time monitoring"""
        print("Starting real-time monitoring...")
        print("This will run alongside the 88-minute test")

        end_time = time.time() + (duration_minutes * 60)

        try:
            while time.time() < end_time:
                status = self.get_test_status()
                self.display_status(status)

                # If test is not running, show message and check less frequently
                if not status["test_running"]:
                    print(
                        "\n⚠️  88-minute test not detected, checking every 10 seconds..."
                    )
                    await asyncio.sleep(10)
                else:
                    await asyncio.sleep(5)

        except KeyboardInterrupt:
            print("\n\nMonitoring stopped by user")
        except Exception as e:
            print(f"\nMonitoring error: {e}")


async def main():
    """Main monitoring function"""
    monitor = RealtimeMonitor()
    await monitor.run()


if __name__ == "__main__":
    asyncio.run(main())
