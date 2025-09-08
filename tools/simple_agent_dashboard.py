#!/usr/bin/env python3
"""
Simple Autonomous Agent Dashboard
Real-time monitoring for AiCan 2.0 autonomous agents
"""

import os
import time
from datetime import datetime
from pathlib import Path

import psutil


def clear_screen():
    """Clear terminal screen"""
    os.system("cls" if os.name == "nt" else "clear")


def get_agent_processes():
    """Find running agent processes"""
    agent_processes = []

    for proc in psutil.process_iter(
        ["pid", "name", "cmdline", "memory_percent", "cpu_percent"]
    ):
        try:
            cmdline = " ".join(proc.info["cmdline"] or [])
            if any(
                keyword in cmdline.lower()
                for keyword in [
                    "autonomous",
                    "agent",
                    "deploy_all_agents",
                    "aican",
                    "tu_agent",
                ]
            ):
                agent_processes.append(
                    {
                        "pid": proc.info["pid"],
                        "name": proc.info["name"],
                        "memory": proc.info["memory_percent"],
                        "cpu": proc.info["cpu_percent"],
                        "cmdline": (
                            cmdline[:60] + "..." if len(cmdline) > 60 else cmdline
                        ),
                    }
                )
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    return agent_processes


def display_dashboard():
    """Display the main dashboard"""
    clear_screen()

    print(
        "╔════════════════════════════════════════════════════════════════════════════════╗"
    )
    print(
        "║                    🤖 AiCan 2.0 Autonomous Agent Dashboard                     ║"
    )
    print(
        "║                              Real-Time System Monitor                          ║"
    )
    print(
        "╚════════════════════════════════════════════════════════════════════════════════╝"
    )
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Press Ctrl+C to exit")
    print("")

    # System Metrics
    memory = psutil.virtual_memory()
    cpu = psutil.cpu_percent(interval=1)
    disk = psutil.disk_usage("/")

    # Format memory
    def format_bytes(bytes_val):
        for unit in ["B", "KB", "MB", "GB"]:
            if bytes_val < 1024:
                return f"{bytes_val:.1f}{unit}"
            bytes_val /= 1024
        return f"{bytes_val:.1f}TB"

    # Status colors
    mem_color = (
        "\033[92m"
        if memory.percent < 70
        else "\033[93m"
        if memory.percent < 85
        else "\033[91m"
    )
    cpu_color = "\033[92m" if cpu < 50 else "\033[93m" if cpu < 80 else "\033[91m"

    print(
        f"💾 Memory: {mem_color}{memory.percent:.1f}%\033[0m "
        f"({format_bytes(memory.used)}/{format_bytes(memory.total)})"
    )
    print(f"🔥 CPU: {cpu_color}{cpu:.1f}%\033[0m")
    print(
        f"💽 Disk: {disk.percent:.1f}% ({format_bytes(disk.used)}/{format_bytes(disk.total)})"
    )
    print(f"🔢 Processes: {len(psutil.pids())}")
    print("")

    # Agent Processes
    print("🤖 AUTONOMOUS AGENTS STATUS")
    print("─" * 80)

    agent_processes = get_agent_processes()

    if agent_processes:
        print(f"{'PID':<8} {'Process':<15} {'Memory':<8} {'CPU':<8} {'Command'}")
        print("─" * 80)

        for proc in agent_processes:
            mem_color = (
                "\033[92m"
                if proc["memory"] < 5
                else "\033[93m"
                if proc["memory"] < 10
                else "\033[91m"
            )
            cpu_color = (
                "\033[92m"
                if (proc["cpu"] or 0) < 20
                else "\033[93m"
                if (proc["cpu"] or 0) < 50
                else "\033[91m"
            )

            print(
                f"{proc['pid']:<8} {proc['name']:<15} "
                f"{mem_color}{proc['memory']:.1f}%\033[0m    "
                f"{cpu_color}{proc['cpu'] or 0:.1f}%\033[0m    "
                f"{proc['cmdline']}"
            )
    else:
        print("❌ No autonomous agents currently running")

    print("")

    # Recent Logs
    print("📝 RECENT ACTIVITY")
    print("─" * 80)

    log_file = Path("logs/autonomous_deployment.log")
    if log_file.exists():
        try:
            with open(log_file, "r") as f:
                lines = f.readlines()[-6:]  # Last 6 lines
                for line in lines:
                    line = line.strip()
                    if line:
                        if "ERROR" in line or "❌" in line:
                            print(f"\033[91m{line}\033[0m")  # Red
                        elif "WARNING" in line or "⚠️" in line:
                            print(f"\033[93m{line}\033[0m")  # Yellow
                        elif "INFO" in line or "✅" in line:
                            print(f"\033[92m{line}\033[0m")  # Green
                        else:
                            print(line)
        except Exception as e:
            print(f"Error reading logs: {e}")
    else:
        print("No deployment logs found")

    print("")

    # Control Commands
    print("🎮 CONTROL COMMANDS")
    print("─" * 80)
    print("• Launch All Agents:  ./launch_all_autonomous_agents.sh")
    print("• View Full Logs:     tail -f logs/autonomous_deployment.log")
    print("• Stop All Agents:    pkill -f autonomous")

    # Summary
    active_agents = len(agent_processes)
    if active_agents > 0:
        total_memory = sum(p["memory"] for p in agent_processes)
        avg_cpu = sum(p["cpu"] or 0 for p in agent_processes) / active_agents
        print(
            f"\n📊 SUMMARY: {active_agents} agents active | "
            f"Memory: {total_memory:.1f}% | CPU: {avg_cpu:.1f}%"
        )
    else:
        print("\n📊 SUMMARY: No autonomous agents running")

    print("─" * 80)


def main():
    """Main dashboard function"""
    print("🚀 Starting AiCan 2.0 Autonomous Agent Dashboard...")
    print("⏱️  Dashboard will refresh every 5 seconds")
    print("🛑 Press Ctrl+C to exit")
    print("")

    try:
        while True:
            display_dashboard()
            time.sleep(5)
    except KeyboardInterrupt:
        print("\n\n🛑 Dashboard stopped by user")


if __name__ == "__main__":
    main()
