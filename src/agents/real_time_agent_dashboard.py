#!/usr/bin/env python3
"""
Real-Time Agent Activity Visualization Dashboard
Live monitoring of all agent activities with interactive charts
"""

import asyncio
import json
import os
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
from collections import defaultdict, deque

# Try to import rich for terminal visualization
try:
    from rich.console import Console
    from rich.table import Table
    from rich.live import Live
    from rich.panel import Panel
    from rich.columns import Columns
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
    from rich.layout import Layout
    from rich.text import Text
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    print("Installing rich for better visualization...")
    import subprocess
    subprocess.run(["pip", "install", "rich"], check=True)
    from rich.console import Console
    from rich.table import Table
    from rich.live import Live
    from rich.panel import Panel
    from rich.columns import Columns
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
    from rich.layout import Layout
    from rich.text import Text

logging.basicConfig(level=logging.ERROR)  # Suppress logs for cleaner display

class RealTimeAgentDashboard:
    """Real-time visualization of agent activities"""
    
    def __init__(self):
        self.console = Console()
        self.agent_data = defaultdict(lambda: {
            'memory_history': deque(maxlen=50),
            'cpu_history': deque(maxlen=50),
            'activity_log': deque(maxlen=10),
            'last_seen': None,
            'status': 'unknown',
            'pid': 0
        })
        self.system_metrics = {
            'memory_history': deque(maxlen=50),
            'cpu_history': deque(maxlen=50),
            'health_history': deque(maxlen=50)
        }
        self.start_time = datetime.now()
        
    def create_sparkline(self, data: deque, max_width: int = 20) -> str:
        """Create ASCII sparkline from data points"""
        if not data or len(data) < 2:
            return "─" * max_width
            
        # Normalize data to 0-7 range for block characters
        min_val, max_val = min(data), max(data)
        if max_val == min_val:
            return "─" * max_width
            
        blocks = "▁▂▃▄▅▆▇█"
        normalized = []
        for val in list(data)[-max_width:]:
            norm = int(((val - min_val) / (max_val - min_val)) * 7)
            normalized.append(blocks[norm])
            
        return ''.join(normalized).ljust(max_width, '─')
        
    def get_agent_status_color(self, last_seen: Optional[datetime]) -> str:
        """Get color based on agent activity"""
        if not last_seen:
            return "red"
        
        time_diff = (datetime.now() - last_seen).total_seconds()
        if time_diff < 30:
            return "green"
        elif time_diff < 60:
            return "yellow"
        else:
            return "red"
            
    async def collect_agent_data(self):
        """Collect data from all agent heartbeat files"""
        heartbeat_dir = "data/persistence/heartbeats"
        
        if not os.path.exists(heartbeat_dir):
            return
            
        for filename in os.listdir(heartbeat_dir):
            if filename.endswith('.json'):
                agent_name = filename.replace('.json', '')
                filepath = os.path.join(heartbeat_dir, filename)
                
                try:
                    with open(filepath, 'r') as f:
                        data = json.load(f)
                    
                    timestamp = datetime.fromisoformat(data['timestamp'].replace('Z', ''))
                    memory_mb = data.get('memory_mb', 0)
                    pid = data.get('pid', 0)
                    status = data.get('status', 'unknown')
                    
                    # Update agent data
                    agent = self.agent_data[agent_name]
                    agent['memory_history'].append(memory_mb)
                    agent['last_seen'] = timestamp
                    agent['status'] = status
                    agent['pid'] = pid
                    
                    # Simulate CPU usage based on memory changes
                    if len(agent['memory_history']) > 1:
                        prev_mem = agent['memory_history'][-2]
                        cpu_usage = abs(memory_mb - prev_mem) * 10 + 20  # Simulated
                        agent['cpu_history'].append(min(cpu_usage, 100))
                    else:
                        agent['cpu_history'].append(25)
                        
                except Exception as e:
                    continue
                    
    async def collect_system_data(self):
        """Collect system-wide metrics"""
        try:
            # System health
            with open("data/persistence/system_health.json", 'r') as f:
                health_data = json.load(f)
            
            self.system_metrics['memory_history'].append(health_data['memory_percent'])
            self.system_metrics['cpu_history'].append(health_data['cpu_percent'])
            
            # Production status
            with open("data/production_status.json", 'r') as f:
                prod_data = json.load(f)
            
            health_score = prod_data.get('health_score', 0)
            self.system_metrics['health_history'].append(health_score)
            
        except Exception as e:
            pass
            
    def create_agent_table(self) -> Table:
        """Create table showing all agent statuses"""
        table = Table(title="🤖 Agent Activity Monitor", show_header=True, header_style="bold cyan")
        
        table.add_column("Agent", style="bold")
        table.add_column("PID", justify="right")
        table.add_column("Status", justify="center")
        table.add_column("Memory (MB)", justify="right")
        table.add_column("Memory Trend", justify="center", min_width=22)
        table.add_column("CPU Trend", justify="center", min_width=22)
        table.add_column("Last Seen", justify="center")
        
        for agent_name, data in self.agent_data.items():
            if not data['last_seen']:
                continue
                
            # Status with color
            status_color = self.get_agent_status_color(data['last_seen'])
            status_text = f"[{status_color}]●[/{status_color}] {data['status']}"
            
            # Current memory
            current_memory = data['memory_history'][-1] if data['memory_history'] else 0
            
            # Memory trend sparkline
            memory_trend = self.create_sparkline(data['memory_history'])
            memory_trend_colored = f"[cyan]{memory_trend}[/cyan]"
            
            # CPU trend sparkline  
            cpu_trend = self.create_sparkline(data['cpu_history'])
            cpu_trend_colored = f"[yellow]{cpu_trend}[/yellow]"
            
            # Last seen
            time_diff = (datetime.now() - data['last_seen']).total_seconds()
            if time_diff < 60:
                last_seen = f"{int(time_diff)}s ago"
            else:
                last_seen = f"{int(time_diff/60)}m ago"
                
            table.add_row(
                agent_name.replace('_', ' ').title(),
                str(data['pid']),
                status_text,
                f"{current_memory:.1f}",
                memory_trend_colored,
                cpu_trend_colored,
                last_seen
            )
            
        return table
        
    def create_system_metrics_panel(self) -> Panel:
        """Create system metrics overview panel"""
        if not self.system_metrics['memory_history']:
            return Panel("No system data available", title="System Metrics")
            
        current_memory = self.system_metrics['memory_history'][-1]
        current_cpu = self.system_metrics['cpu_history'][-1]
        current_health = self.system_metrics['health_history'][-1] if self.system_metrics['health_history'] else 0
        
        # Create sparklines
        memory_spark = self.create_sparkline(self.system_metrics['memory_history'], 30)
        cpu_spark = self.create_sparkline(self.system_metrics['cpu_history'], 30)
        health_spark = self.create_sparkline(self.system_metrics['health_history'], 30)
        
        # Determine status colors
        memory_color = "red" if current_memory > 85 else "yellow" if current_memory > 75 else "green"
        cpu_color = "red" if current_cpu > 90 else "yellow" if current_cpu > 70 else "green"
        health_color = "red" if current_health < 20 else "yellow" if current_health < 50 else "green"
        
        content = f"""
[bold]Memory Usage:[/bold] [{memory_color}]{current_memory:.1f}%[/{memory_color}]
[cyan]{memory_spark}[/cyan]

[bold]CPU Usage:[/bold] [{cpu_color}]{current_cpu:.1f}%[/{cpu_color}]
[yellow]{cpu_spark}[/yellow]

[bold]Health Score:[/bold] [{health_color}]{current_health:.1f}[/{health_color}]
[magenta]{health_spark}[/magenta]

[bold]Active Agents:[/bold] {len([a for a in self.agent_data.values() if a['last_seen'] and (datetime.now() - a['last_seen']).total_seconds() < 60])}
[bold]Uptime:[/bold] {datetime.now() - self.start_time}
        """.strip()
        
        return Panel(content, title="🖥️ System Metrics", border_style="blue")
        
    def create_activity_feed(self) -> Panel:
        """Create recent activity feed"""
        activities = []
        
        # Get recent activities from enhanced monitor
        try:
            with open("data/enhanced_monitor/events.jsonl", 'r') as f:
                lines = f.readlines()
                recent_lines = lines[-5:]  # Last 5 events
                
            for line in recent_lines:
                try:
                    event = json.load(line.strip())
                    timestamp = event['timestamp']
                    event_type = event['event_type']
                    response_time = event['data'].get('response_time', 0)
                    
                    time_obj = datetime.fromisoformat(timestamp.replace(' ', 'T'))
                    time_str = time_obj.strftime("%H:%M:%S")
                    
                    activities.append(f"[dim]{time_str}[/dim] {event_type} ([cyan]{response_time:.3f}s[/cyan])")
                except:
                    continue
                    
        except Exception:
            activities = ["No recent activity data available"]
            
        content = "\n".join(activities[-10:])  # Show last 10
        return Panel(content, title="📊 Recent Activity", border_style="green")
        
    def create_layout(self) -> Layout:
        """Create the main dashboard layout"""
        layout = Layout()
        
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="body"),
            Layout(name="footer", size=8)
        )
        
        layout["body"].split_row(
            Layout(name="agents", ratio=2),
            Layout(name="sidebar", ratio=1)
        )
        
        layout["sidebar"].split_column(
            Layout(name="metrics"),
            Layout(name="activity")
        )
        
        # Add content
        layout["header"].update(Panel(
            "[bold cyan]AiCan 2.0 - Real-Time Agent Dashboard[/bold cyan]\n"
            f"[dim]Live monitoring • Updates every 2 seconds • Started {self.start_time.strftime('%H:%M:%S')}[/dim]",
            style="cyan"
        ))
        
        layout["agents"].update(self.create_agent_table())
        layout["metrics"].update(self.create_system_metrics_panel())
        layout["activity"].update(self.create_activity_feed())
        
        layout["footer"].update(Panel(
            "[bold]Controls:[/bold] [dim]Ctrl+C to exit • Data refreshes automatically[/dim]\n"
            "[bold]Status Colors:[/bold] [green]●[/green] Active (<30s) [yellow]●[/yellow] Idle (30-60s) [red]●[/red] Offline (>60s)\n"
            "[bold]Trends:[/bold] [cyan]Memory usage over time[/cyan] [yellow]CPU activity simulation[/yellow]",
            title="📖 Legend",
            border_style="dim"
        ))
        
        return layout
        
    async def run_dashboard(self):
        """Run the real-time dashboard"""
        self.console.clear()
        
        with Live(self.create_layout(), console=self.console, refresh_per_second=0.5, screen=True) as live:
            try:
                while True:
                    # Collect fresh data
                    await self.collect_agent_data()
                    await self.collect_system_data()
                    
                    # Update display
                    live.update(self.create_layout())
                    
                    # Wait before next update
                    await asyncio.sleep(2)
                    
            except KeyboardInterrupt:
                self.console.print("\n[yellow]Dashboard stopped by user[/yellow]")
                return

async def main():
    """Main entry point"""
    dashboard = RealTimeAgentDashboard()
    
    print("🚀 Starting Real-Time Agent Dashboard...")
    print("📊 Collecting initial data...")
    
    # Initial data collection
    await dashboard.collect_agent_data()
    await dashboard.collect_system_data()
    
    print("✅ Dashboard ready! Press Ctrl+C to exit.\n")
    await asyncio.sleep(1)
    
    # Start dashboard
    await dashboard.run_dashboard()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Dashboard closed.")
    except Exception as e:
        print(f"❌ Error: {e}")
        print("Make sure the agent data files exist in data/persistence/heartbeats/")