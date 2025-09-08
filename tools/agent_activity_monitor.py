#!/usr/bin/env python3
"""
Agent Activity Monitor
Continuously monitors agent activity and creates real-time reports
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path

import psutil


class AgentActivityMonitor:
    def __init__(self):
        self.monitoring = True
        self.activity_log = []

    async def monitor_agents(self):
        """Monitor agent activity continuously"""
        print("🔍 Starting Agent Activity Monitor...")
        print("Press Ctrl+C to stop monitoring\n")

        last_processed_count = 0
        last_improvement_count = 0

        while self.monitoring:
            try:
                # Get current timestamp
                timestamp = datetime.now()

                # Count running agents
                agent_count = 0
                agent_memory = 0
                for proc in psutil.process_iter(
                    ["pid", "name", "cmdline", "memory_percent"]
                ):
                    try:
                        if proc.info["name"] == "python3" and proc.info["cmdline"]:
                            cmdline = " ".join(proc.info["cmdline"])
                            if any(
                                keyword in cmdline
                                for keyword in [
                                    "autonomous_agents",
                                    "tu_agent",
                                    "task_processor",
                                    "code_improver",
                                ]
                            ):
                                agent_count += 1
                                agent_memory += proc.info["memory_percent"]
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue

                # Check task processing
                processed_dir = Path("tasks/processed")
                processed_count = (
                    len(list(processed_dir.glob("*.json")))
                    if processed_dir.exists()
                    else 0
                )

                # Check code improvements
                improvements_file = Path("data/improvements/latest_status.json")
                improvement_count = 0
                if improvements_file.exists():
                    with open(improvements_file, "r") as f:
                        data = json.load(f)
                        improvement_count = data.get("improvements_made", 0)

                # Check for new activity
                new_tasks = processed_count - last_processed_count
                new_improvements = improvement_count - last_improvement_count

                # Print status
                system_mem = psutil.virtual_memory().percent
                system_cpu = psutil.cpu_percent()

                print(
                    f"⏰ {timestamp.strftime('%H:%M:%S')} | "
                    f"🤖 {agent_count} agents | "
                    f"📋 {processed_count} tasks (+{new_tasks}) | "
                    f"⚡ {improvement_count} improvements (+{new_improvements}) | "
                    f"🖥️ {system_mem:.1f}% mem, {system_cpu:.1f}% cpu"
                )

                # Log significant activity
                if new_tasks > 0:
                    print(f"   ✅ {new_tasks} new tasks processed")
                if new_improvements > 0:
                    print(f"   ⚡ {new_improvements} new improvements made")

                # Update counters
                last_processed_count = processed_count
                last_improvement_count = improvement_count

                # Log activity
                activity = {
                    "timestamp": timestamp.isoformat(),
                    "agents_running": agent_count,
                    "agent_memory_total": agent_memory,
                    "tasks_processed": processed_count,
                    "improvements_made": improvement_count,
                    "system_memory": system_mem,
                    "system_cpu": system_cpu,
                }
                self.activity_log.append(activity)

                # Save activity log
                if len(self.activity_log) > 100:  # Keep last 100 entries
                    self.activity_log = self.activity_log[-100:]

                with open("agent_activity_log.json", "w") as f:
                    json.dump(self.activity_log, f, indent=2)

                await asyncio.sleep(10)  # Check every 10 seconds

            except KeyboardInterrupt:
                self.monitoring = False
                print("\n🛑 Monitoring stopped")
            except Exception as e:
                print(f"❌ Monitor error: {e}")
                await asyncio.sleep(5)


if __name__ == "__main__":
    monitor = AgentActivityMonitor()
    asyncio.run(monitor.monitor_agents())
