#!/usr/bin/env python3
"""
Real-time Activity Dashboard for Claude Code Orchestrator
Shows live status of all Claude instances, tasks, and system metrics
"""

import asyncio
import json
import os
import time
from datetime import datetime
from pathlib import Path
import curses
import psutil
from typing import Dict, List, Any, Optional

class RealtimeDashboard:
    def __init__(self):
        self.data_dir = Path("/Users/nguythe/AiCan_2.0/data")
        self.orchestrator_dir = self.data_dir / "claude_orchestrator"
        self.agents_dir = self.data_dir / "agents"
        self.persistence_dir = self.data_dir / "persistence"
        
        # Dashboard state
        self.instances = {}
        self.tasks = []
        self.metrics = {}
        self.logs = []
        self.alerts = []
        
        # Colors
        self.colors = {}
        
    def init_colors(self):
        """Initialize color pairs for the dashboard"""
        curses.start_color()
        curses.init_pair(1, curses.COLOR_GREEN, curses.COLOR_BLACK)   # Success
        curses.init_pair(2, curses.COLOR_RED, curses.COLOR_BLACK)     # Error
        curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)  # Warning
        curses.init_pair(4, curses.COLOR_CYAN, curses.COLOR_BLACK)    # Info
        curses.init_pair(5, curses.COLOR_WHITE, curses.COLOR_BLUE)    # Header
        curses.init_pair(6, curses.COLOR_MAGENTA, curses.COLOR_BLACK) # Highlight
        
    def load_orchestrator_status(self) -> Dict:
        """Load current orchestrator status"""
        status_file = self.orchestrator_dir / "status.json"
        if status_file.exists():
            with open(status_file) as f:
                return json.load(f)
        return {}
    
    def load_instance_metrics(self) -> Dict:
        """Load metrics for all instances"""
        metrics = {}
        metrics_dir = self.agents_dir / "monitoring"
        if metrics_dir.exists():
            for file in sorted(metrics_dir.glob("metrics_*.json"))[-5:]:
                with open(file) as f:
                    data = json.load(f)
                    metrics[file.stem] = data
        return metrics
    
    def load_task_queue(self) -> List:
        """Load current task queue"""
        queue_file = self.orchestrator_dir / "task_queue.json"
        if queue_file.exists():
            with open(queue_file) as f:
                return json.load(f)
        return []
    
    def load_system_health(self) -> Dict:
        """Load system health metrics"""
        health_file = self.persistence_dir / "system_health.json"
        if health_file.exists():
            with open(health_file) as f:
                return json.load(f)
        return {}
    
    def get_process_info(self, pid: int) -> Dict:
        """Get process information"""
        try:
            process = psutil.Process(pid)
            return {
                "cpu_percent": process.cpu_percent(interval=0.1),
                "memory_mb": process.memory_info().rss / 1024 / 1024,
                "status": process.status(),
                "num_threads": process.num_threads()
            }
        except:
            return {"status": "not_found"}
    
    def draw_header(self, stdscr, y: int) -> int:
        """Draw dashboard header"""
        header = " 🚀 CLAUDE CODE ORCHESTRATOR - REAL-TIME DASHBOARD 🚀 "
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Draw header bar
        max_y, max_x = stdscr.getmaxyx()
        stdscr.attron(curses.color_pair(5))
        stdscr.addstr(y, 0, " " * (max_x - 1))
        stdscr.addstr(y, (max_x - len(header)) // 2, header)
        stdscr.addstr(y, max_x - len(timestamp) - 2, timestamp)
        stdscr.attroff(curses.color_pair(5))
        
        return y + 2
    
    def draw_instances(self, stdscr, y: int) -> int:
        """Draw Claude instances section"""
        stdscr.attron(curses.color_pair(4))
        stdscr.addstr(y, 0, "═══ CLAUDE INSTANCES ═══")
        stdscr.attroff(curses.color_pair(4))
        y += 1
        
        # Load orchestrator status
        status = self.load_orchestrator_status()
        instances = status.get("instances", {})
        
        if not instances:
            stdscr.addstr(y, 2, "No active instances")
            y += 1
        else:
            # Header
            stdscr.addstr(y, 2, "ID         Type          Status    Tasks  CPU%  Mem(MB)")
            y += 1
            stdscr.addstr(y, 2, "-" * 55)
            y += 1
            
            for inst_id, inst_data in instances.items():
                # Get process info if available
                proc_info = {}
                if "pid" in inst_data:
                    proc_info = self.get_process_info(inst_data["pid"])
                
                # Format status with color
                status = inst_data.get("status", "unknown")
                if status == "running":
                    color = curses.color_pair(1)  # Green
                elif status == "idle":
                    color = curses.color_pair(3)  # Yellow
                else:
                    color = curses.color_pair(2)  # Red
                
                # Display instance info
                line = f"{inst_id[:8]:10} {inst_data.get('task_type', 'general'):13} "
                stdscr.addstr(y, 2, line)
                
                stdscr.attron(color)
                stdscr.addstr(f"{status:9}")
                stdscr.attroff(color)
                
                tasks = inst_data.get("completed_tasks", 0)
                cpu = proc_info.get("cpu_percent", 0)
                mem = proc_info.get("memory_mb", 0)
                
                stdscr.addstr(f" {tasks:5} {cpu:5.1f} {mem:7.1f}")
                y += 1
        
        return y + 1
    
    def draw_task_queue(self, stdscr, y: int) -> int:
        """Draw task queue section"""
        stdscr.attron(curses.color_pair(4))
        stdscr.addstr(y, 0, "═══ TASK QUEUE ═══")
        stdscr.attroff(curses.color_pair(4))
        y += 1
        
        tasks = self.load_task_queue()
        
        if not tasks:
            stdscr.addstr(y, 2, "Queue empty")
            y += 1
        else:
            max_tasks = 5
            for i, task in enumerate(tasks[:max_tasks]):
                task_type = task.get("type", "unknown")
                priority = task.get("priority", "normal")
                
                # Color based on priority
                if priority == "high":
                    color = curses.color_pair(2)  # Red
                elif priority == "low":
                    color = curses.color_pair(4)  # Cyan
                else:
                    color = 0  # Default
                
                if color:
                    stdscr.attron(color)
                stdscr.addstr(y, 2, f"[{i+1}] {task_type:15} Priority: {priority}")
                if color:
                    stdscr.attroff(color)
                y += 1
            
            if len(tasks) > max_tasks:
                stdscr.addstr(y, 2, f"... and {len(tasks) - max_tasks} more tasks")
                y += 1
        
        return y + 1
    
    def draw_metrics(self, stdscr, y: int) -> int:
        """Draw system metrics section"""
        stdscr.attron(curses.color_pair(4))
        stdscr.addstr(y, 0, "═══ SYSTEM METRICS ═══")
        stdscr.attroff(curses.color_pair(4))
        y += 1
        
        # System resources
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # CPU bar
        cpu_bar_len = 30
        cpu_filled = int(cpu_percent * cpu_bar_len / 100)
        cpu_bar = "█" * cpu_filled + "░" * (cpu_bar_len - cpu_filled)
        
        if cpu_percent > 80:
            color = curses.color_pair(2)  # Red
        elif cpu_percent > 50:
            color = curses.color_pair(3)  # Yellow
        else:
            color = curses.color_pair(1)  # Green
        
        stdscr.addstr(y, 2, f"CPU:    ")
        stdscr.attron(color)
        stdscr.addstr(f"[{cpu_bar}] {cpu_percent:5.1f}%")
        stdscr.attroff(color)
        y += 1
        
        # Memory bar
        mem_bar_len = 30
        mem_filled = int(memory.percent * mem_bar_len / 100)
        mem_bar = "█" * mem_filled + "░" * (mem_bar_len - mem_filled)
        
        if memory.percent > 85:
            color = curses.color_pair(2)  # Red
        elif memory.percent > 70:
            color = curses.color_pair(3)  # Yellow
        else:
            color = curses.color_pair(1)  # Green
        
        stdscr.addstr(y, 2, f"Memory: ")
        stdscr.attron(color)
        stdscr.addstr(f"[{mem_bar}] {memory.percent:5.1f}% ({memory.used/1024/1024/1024:.1f}GB/{memory.total/1024/1024/1024:.1f}GB)")
        stdscr.attroff(color)
        y += 1
        
        # Orchestrator metrics
        status = self.load_orchestrator_status()
        if "metrics" in status:
            metrics = status["metrics"]
            y += 1
            stdscr.addstr(y, 2, "Orchestrator Stats:")
            y += 1
            stdscr.addstr(y, 4, f"Tasks Completed: {metrics.get('tasks_completed', 0):6}")
            stdscr.addstr(y, 30, f"Tasks Failed: {metrics.get('tasks_failed', 0):6}")
            y += 1
            stdscr.addstr(y, 4, f"Conflicts Resolved: {metrics.get('conflicts_resolved', 0):4}")
            stdscr.addstr(y, 30, f"Worktrees: {metrics.get('worktrees_created', 0):4}")
            y += 1
        
        return y + 1
    
    def draw_activity_log(self, stdscr, y: int, max_y: int) -> int:
        """Draw activity log section"""
        stdscr.attron(curses.color_pair(4))
        stdscr.addstr(y, 0, "═══ ACTIVITY LOG ═══")
        stdscr.attroff(curses.color_pair(4))
        y += 1
        
        # Read recent log entries
        log_file = self.orchestrator_dir / "orchestrator.log"
        if log_file.exists():
            with open(log_file) as f:
                lines = f.readlines()
                recent_lines = lines[-10:]  # Last 10 lines
                
            for line in recent_lines:
                if y >= max_y - 2:
                    break
                    
                # Parse log line
                line = line.strip()
                if not line:
                    continue
                    
                # Color based on log level
                if "ERROR" in line:
                    color = curses.color_pair(2)  # Red
                elif "WARNING" in line:
                    color = curses.color_pair(3)  # Yellow
                elif "SUCCESS" in line or "✓" in line:
                    color = curses.color_pair(1)  # Green
                else:
                    color = 0
                
                # Truncate if too long
                max_x = stdscr.getmaxyx()[1]
                if len(line) > max_x - 4:
                    line = line[:max_x - 7] + "..."
                
                if color:
                    stdscr.attron(color)
                stdscr.addstr(y, 2, line)
                if color:
                    stdscr.attroff(color)
                y += 1
        else:
            stdscr.addstr(y, 2, "No log file found")
            y += 1
        
        return y
    
    def draw_footer(self, stdscr, y: int):
        """Draw dashboard footer"""
        max_y, max_x = stdscr.getmaxyx()
        
        # Commands
        footer = " [Q]uit | [R]efresh | [C]lear | [S]pawn Instance | [T]erminate | [D]istribute Task "
        
        stdscr.attron(curses.color_pair(5))
        stdscr.addstr(max_y - 1, 0, " " * (max_x - 1))
        stdscr.addstr(max_y - 1, (max_x - len(footer)) // 2, footer)
        stdscr.attroff(curses.color_pair(5))
    
    def run(self, stdscr):
        """Main dashboard loop"""
        # Initialize
        curses.curs_set(0)  # Hide cursor
        stdscr.nodelay(1)    # Non-blocking input
        stdscr.timeout(1000) # Refresh every second
        self.init_colors()
        
        while True:
            try:
                # Clear screen
                stdscr.clear()
                max_y, max_x = stdscr.getmaxyx()
                
                # Draw sections
                y = 0
                y = self.draw_header(stdscr, y)
                y = self.draw_instances(stdscr, y)
                y = self.draw_task_queue(stdscr, y)
                y = self.draw_metrics(stdscr, y)
                y = self.draw_activity_log(stdscr, y, max_y - 1)
                self.draw_footer(stdscr, y)
                
                # Refresh display
                stdscr.refresh()
                
                # Handle input
                key = stdscr.getch()
                if key == ord('q') or key == ord('Q'):
                    break
                elif key == ord('r') or key == ord('R'):
                    continue  # Force refresh
                elif key == ord('c') or key == ord('C'):
                    # Clear logs
                    self.logs.clear()
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                # Show error but keep running
                stdscr.addstr(max_y - 2, 2, f"Error: {str(e)[:50]}")
                stdscr.refresh()
                time.sleep(2)

def main():
    """Main entry point"""
    dashboard = RealtimeDashboard()
    
    print("Starting Real-time Dashboard...")
    print("Press 'Q' to quit")
    time.sleep(1)
    
    try:
        curses.wrapper(dashboard.run)
    except Exception as e:
        print(f"Dashboard error: {e}")
    
    print("\nDashboard closed.")

if __name__ == "__main__":
    main()