#!/usr/bin/env python3
"""
Enhanced Workflow Monitoring Dashboard for AiCan 2.0
Provides real-time visualization and monitoring of multi-agent orchestration
"""

import asyncio
import json
import logging
import sqlite3
import subprocess
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import psutil
from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.text import Text


class WorkflowDashboard:
    """Real-time monitoring dashboard for AiCan workflow orchestration"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize dashboard with configuration"""
        self.config = config or {}
        self.console = Console()
        self.logger = logging.getLogger(__name__)

        # Paths
        self.base_path = Path(__file__).resolve().parents[2]
        self.results_path = self.base_path / ".aican" / "results"
        self.pids_path = self.base_path / ".aican" / "pids"
        self.db_path = self.base_path / "orchestrator_metrics.db"

        # Agent configuration
        self.agents = {
            "general_purpose": {"interval": 60, "priority": "critical"},
            "email_triage_assessor": {"interval": 180, "priority": "high"},
            "notion_integration": {"interval": 240, "priority": "medium"},
            "workflow_manager": {"interval": 600, "priority": "medium"},
            "code_quality_researcher": {"interval": 300, "priority": "high"},
        }

        # Metrics storage
        self.metrics = defaultdict(lambda: deque(maxlen=100))
        self.agent_status = {}
        self.performance_history = deque(maxlen=1000)
        self.alerts = deque(maxlen=50)

        # Performance thresholds
        self.thresholds = {
            "cpu_limit": 90,
            "memory_limit": 85,
            "response_time_warning": 2.0,
            "response_time_critical": 5.0,
            "error_rate_warning": 0.05,
            "error_rate_critical": 0.10,
        }

    def get_agent_processes(self) -> Dict[str, List[psutil.Process]]:
        """Get running processes for each agent"""
        agent_processes = defaultdict(list)

        for proc in psutil.process_iter(["pid", "name", "cmdline", "create_time"]):
            try:
                cmdline = " ".join(proc.info["cmdline"] or [])
                for agent_name in self.agents.keys():
                    if agent_name in cmdline:
                        agent_processes[agent_name].append(proc)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        return dict(agent_processes)

    def get_agent_metrics(self, agent_name: str) -> Dict[str, Any]:
        """Get performance metrics for a specific agent"""
        metrics = {
            "status": "unknown",
            "cpu_percent": 0.0,
            "memory_percent": 0.0,
            "response_time": 0.0,
            "last_activity": None,
            "error_count": 0,
            "success_count": 0,
        }

        # Check process status
        processes = self.get_agent_processes().get(agent_name, [])
        if processes:
            metrics["status"] = "running"
            metrics["cpu_percent"] = sum(p.cpu_percent() for p in processes)
            metrics["memory_percent"] = sum(p.memory_percent() for p in processes)
        else:
            metrics["status"] = "stopped"

        # Check latest results
        latest_file = self.results_path / f"{agent_name}_latest.json"
        if latest_file.exists():
            try:
                with open(latest_file, "r") as f:
                    data = json.load(f)
                    metrics["last_activity"] = data.get("timestamp")
                    if "metrics" in data.get("payload", {}):
                        agent_metrics = data["payload"]["metrics"]
                        metrics["response_time"] = agent_metrics.get(
                            "response_time", 0.0
                        )
                        metrics["success_count"] = agent_metrics.get(
                            "tasks_completed", 0
                        )
            except Exception as e:
                self.logger.warning(f"Error reading metrics for {agent_name}: {e}")

        return metrics

    def get_system_metrics(self) -> Dict[str, Any]:
        """Get overall system performance metrics"""
        return {
            "cpu_percent": psutil.cpu_percent(interval=0.1),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_usage": psutil.disk_usage("/").percent,
            "network_io": psutil.net_io_counters(),
            "process_count": len(psutil.pids()),
            "uptime": time.time() - psutil.boot_time(),
        }

    def check_alerts(self) -> List[Dict[str, Any]]:
        """Check for system alerts and anomalies"""
        alerts = []
        system_metrics = self.get_system_metrics()

        # System-level alerts
        if system_metrics["cpu_percent"] > self.thresholds["cpu_limit"]:
            alerts.append(
                {
                    "level": "critical",
                    "message": f"High CPU usage: {system_metrics['cpu_percent']:.1f}%",
                    "timestamp": datetime.now().isoformat(),
                }
            )

        if system_metrics["memory_percent"] > self.thresholds["memory_limit"]:
            alerts.append(
                {
                    "level": "critical",
                    "message": f"High memory usage: {system_metrics['memory_percent']:.1f}%",
                    "timestamp": datetime.now().isoformat(),
                }
            )

        # Agent-level alerts
        for agent_name in self.agents:
            metrics = self.get_agent_metrics(agent_name)

            if metrics["status"] == "stopped":
                alerts.append(
                    {
                        "level": "warning",
                        "message": f"Agent {agent_name} is not running",
                        "timestamp": datetime.now().isoformat(),
                    }
                )

            if metrics["response_time"] > self.thresholds["response_time_critical"]:
                alerts.append(
                    {
                        "level": "critical",
                        "message": f"Agent {agent_name} slow response: {metrics['response_time']:.2f}s",
                        "timestamp": datetime.now().isoformat(),
                    }
                )

        return alerts

    def create_agent_table(self) -> Table:
        """Create table showing agent status"""
        table = Table(title="Agent Status", expand=True)
        table.add_column("Agent", style="cyan", no_wrap=True)
        table.add_column("Status", style="bold")
        table.add_column("CPU %", justify="right")
        table.add_column("Memory %", justify="right")
        table.add_column("Response Time", justify="right")
        table.add_column("Last Activity")

        for agent_name, config in self.agents.items():
            metrics = self.get_agent_metrics(agent_name)

            # Status color coding
            status_color = "green" if metrics["status"] == "running" else "red"
            status_text = Text(metrics["status"].upper(), style=status_color)

            # Response time color coding
            rt = metrics["response_time"]
            rt_color = "green"
            if rt > self.thresholds["response_time_warning"]:
                rt_color = "yellow"
            if rt > self.thresholds["response_time_critical"]:
                rt_color = "red"

            # Format last activity
            last_activity = "Never"
            if metrics["last_activity"]:
                try:
                    dt = datetime.fromisoformat(metrics["last_activity"])
                    delta = datetime.now() - dt
                    if delta.total_seconds() < 60:
                        last_activity = f"{int(delta.total_seconds())}s ago"
                    elif delta.total_seconds() < 3600:
                        last_activity = f"{int(delta.total_seconds() / 60)}m ago"
                    else:
                        last_activity = f"{int(delta.total_seconds() / 3600)}h ago"
                except:
                    last_activity = "Unknown"

            table.add_row(
                agent_name,
                status_text,
                f"{metrics['cpu_percent']:.1f}%",
                f"{metrics['memory_percent']:.1f}%",
                Text(f"{rt:.2f}s", style=rt_color),
                last_activity,
            )

        return table

    def create_system_panel(self) -> Panel:
        """Create panel showing system metrics"""
        metrics = self.get_system_metrics()

        content = f"""
[bold cyan]System Performance[/bold cyan]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CPU Usage:      {metrics['cpu_percent']:.1f}%
Memory Usage:   {metrics['memory_percent']:.1f}%
Disk Usage:     {metrics['disk_usage']:.1f}%
Process Count:  {metrics['process_count']}
Uptime:         {int(metrics['uptime'] / 3600)}h {int((metrics['uptime'] % 3600) / 60)}m

[bold cyan]Network I/O[/bold cyan]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Bytes Sent:     {metrics['network_io'].bytes_sent / (1024**3):.2f} GB
Bytes Received: {metrics['network_io'].bytes_recv / (1024**3):.2f} GB
"""

        return Panel(content, title="System Metrics", border_style="blue")

    def create_alerts_panel(self) -> Panel:
        """Create panel showing recent alerts"""
        alerts = self.check_alerts()
        self.alerts.extend(alerts)

        if not self.alerts:
            content = "[green]No active alerts[/green]"
        else:
            lines = []
            for alert in list(self.alerts)[-10:]:  # Show last 10 alerts
                level_style = {
                    "info": "cyan",
                    "warning": "yellow",
                    "critical": "red bold",
                }.get(alert["level"], "white")

                timestamp = datetime.fromisoformat(alert["timestamp"]).strftime(
                    "%H:%M:%S"
                )
                lines.append(
                    f"[{level_style}]{timestamp} [{alert['level'].upper()}][/{level_style}] {alert['message']}"
                )

            content = "\n".join(lines)

        return Panel(content, title="Alerts & Notifications", border_style="yellow")

    def create_performance_graph(self) -> Panel:
        """Create ASCII performance graph"""
        # Collect recent performance data
        agent_data = []
        for agent_name in self.agents:
            metrics = self.get_agent_metrics(agent_name)
            agent_data.append((agent_name[:10], metrics["response_time"]))

        # Create bar chart
        lines = []
        max_value = max([d[1] for d in agent_data] + [1.0])

        for name, value in agent_data:
            bar_length = int((value / max_value) * 40)
            bar = "█" * bar_length
            color = "green"
            if value > self.thresholds["response_time_warning"]:
                color = "yellow"
            if value > self.thresholds["response_time_critical"]:
                color = "red"

            lines.append(f"{name:12} [{color}]{bar:40}[/{color}] {value:.2f}s")

        content = (
            "\n".join(lines) if lines else "[dim]No performance data available[/dim]"
        )

        return Panel(content, title="Response Time Distribution", border_style="cyan")

    def create_workflow_stats(self) -> Panel:
        """Create panel showing workflow statistics"""
        # Query database for workflow metrics
        stats = {
            "total_workflows": 0,
            "success_rate": 0.0,
            "avg_duration": 0.0,
            "active_workflows": 0,
        }

        if self.db_path.exists():
            try:
                with sqlite3.connect(str(self.db_path)) as conn:
                    # Get workflow counts
                    cur = conn.execute(
                        """
                        SELECT COUNT(DISTINCT workflow_id) as total,
                               AVG(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) * 100 as success_rate,
                               AVG(duration) as avg_duration
                        FROM phase_metrics
                        WHERE datetime(ts) > datetime('now', '-1 hour')
                    """
                    )
                    row = cur.fetchone()
                    if row:
                        stats["total_workflows"] = row[0] or 0
                        stats["success_rate"] = row[1] or 0.0
                        stats["avg_duration"] = row[2] or 0.0
            except Exception as e:
                self.logger.warning(f"Error querying workflow stats: {e}")

        content = f"""
[bold cyan]Last Hour Statistics[/bold cyan]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Total Workflows:   {stats['total_workflows']}
Success Rate:      {stats['success_rate']:.1f}%
Avg Duration:      {stats['avg_duration']:.2f}s
Active Workflows:  {stats['active_workflows']}

[bold cyan]Agent Activity[/bold cyan]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

        # Add agent-specific stats
        for agent_name in self.agents:
            metrics = self.get_agent_metrics(agent_name)
            success = metrics.get("success_count", 0)
            errors = metrics.get("error_count", 0)
            total = success + errors
            rate = (success / total * 100) if total > 0 else 0
            content += (
                f"{agent_name[:20]:20} {success:4d} tasks ({rate:.0f}% success)\n"
            )

        return Panel(content, title="Workflow Statistics", border_style="green")

    def create_dashboard_layout(self) -> Layout:
        """Create the main dashboard layout"""
        layout = Layout()

        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3),
        )

        layout["main"].split_row(
            Layout(name="left", ratio=2), Layout(name="right", ratio=1)
        )

        layout["left"].split_column(
            Layout(name="agents", ratio=2), Layout(name="performance", ratio=1)
        )

        layout["right"].split_column(
            Layout(name="system"), Layout(name="stats"), Layout(name="alerts", ratio=2)
        )

        # Header
        header_text = Text(
            "AiCan 2.0 Workflow Monitoring Dashboard",
            style="bold magenta",
            justify="center",
        )
        timestamp = Text(
            f"Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            style="dim",
            justify="center",
        )
        layout["header"].update(
            Panel(header_text + "\n" + timestamp, border_style="magenta")
        )

        # Main content
        layout["agents"].update(self.create_agent_table())
        layout["performance"].update(self.create_performance_graph())
        layout["system"].update(self.create_system_panel())
        layout["stats"].update(self.create_workflow_stats())
        layout["alerts"].update(self.create_alerts_panel())

        # Footer
        footer_text = Text(
            "Press Ctrl+C to exit | R: Refresh | A: Alerts | H: Help",
            style="dim",
            justify="center",
        )
        layout["footer"].update(Panel(footer_text, border_style="dim"))

        return layout

    async def run(self, refresh_interval: int = 2):
        """Run the dashboard with live updates"""
        with Live(
            self.create_dashboard_layout(), refresh_per_second=1, console=self.console
        ) as live:
            try:
                while True:
                    live.update(self.create_dashboard_layout())
                    await asyncio.sleep(refresh_interval)
            except KeyboardInterrupt:
                self.console.print("\n[yellow]Dashboard stopped by user[/yellow]")

    def export_metrics(self, output_file: str = "workflow_metrics.json"):
        """Export collected metrics to file"""
        export_data = {
            "timestamp": datetime.now().isoformat(),
            "agents": {},
            "system": self.get_system_metrics(),
            "alerts": list(self.alerts),
        }

        for agent_name in self.agents:
            export_data["agents"][agent_name] = self.get_agent_metrics(agent_name)

        output_path = self.base_path / output_file
        with open(output_path, "w") as f:
            json.dump(export_data, f, indent=2, default=str)

        self.console.print(f"[green]Metrics exported to {output_path}[/green]")


async def main():
    """Main entry point for the dashboard"""
    dashboard = WorkflowDashboard()

    # Export metrics periodically in background
    async def export_task():
        while True:
            await asyncio.sleep(300)  # Export every 5 minutes
            dashboard.export_metrics()

    # Run dashboard and export task concurrently
    export_task_handle = asyncio.create_task(export_task())

    try:
        await dashboard.run()
    finally:
        export_task_handle.cancel()


if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler("/tmp/workflow_dashboard.log"),
            logging.StreamHandler(),
        ],
    )

    # Run the dashboard
    asyncio.run(main())
