#!/usr/bin/env python3
"""
Show a snapshot of the real-time dashboard data
"""

import json
import psutil
from datetime import datetime
from pathlib import Path

def show_dashboard():
    """Display dashboard snapshot"""
    data_dir = Path("/Users/nguythe/AiCan_2.0/data/claude_orchestrator")
    
    print("=" * 80)
    print(" 🚀 CLAUDE CODE ORCHESTRATOR - REAL-TIME DASHBOARD SNAPSHOT 🚀 ".center(80))
    print("=" * 80)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Load status
    status_file = data_dir / "status.json"
    if status_file.exists():
        with open(status_file) as f:
            status = json.load(f)
        
        # Orchestrator info
        print("═══ ORCHESTRATOR STATUS ═══")
        orch = status.get("orchestrator", {})
        if orch.get("pid"):
            print(f"  PID: {orch['pid']} | Status: {orch.get('status', 'unknown')}")
            print(f"  CPU: {orch.get('cpu_percent', 0):.1f}% | Memory: {orch.get('memory_mb', 0):.1f} MB")
        else:
            print("  Status: Not running")
        print()
        
        # Claude instances
        print("═══ CLAUDE INSTANCES ═══")
        instances = status.get("instances", {})
        if instances:
            print("  ID         Type          Status    Tasks  Current Task")
            print("  " + "-" * 55)
            for inst_id, inst in instances.items():
                line = f"  {inst_id[:8]:10} {inst.get('task_type', 'unknown'):13} "
                line += f"{inst.get('status', 'unknown'):9} "
                line += f"{inst.get('completed_tasks', 0):5}  "
                current = inst.get('current_task', 'None')
                if current and current != 'None':
                    current = current[:20] + "..." if len(current) > 20 else current
                else:
                    current = "-"
                line += current
                print(line)
        else:
            print("  No active instances")
        print()
        
        # Task queue
        print("═══ TASK QUEUE ═══")
        queue_file = data_dir / "task_queue.json"
        if queue_file.exists():
            with open(queue_file) as f:
                queue = json.load(f)
            
            if queue:
                for i, task in enumerate(queue[:5]):
                    priority = task.get('priority', 'normal')
                    symbol = "🔴" if priority == "high" else "🟡" if priority == "normal" else "🔵"
                    print(f"  [{i+1}] {symbol} {task.get('type', 'unknown'):15} Priority: {priority}")
                if len(queue) > 5:
                    print(f"  ... and {len(queue) - 5} more tasks")
            else:
                print("  Queue empty")
        else:
            print("  No queue data")
        print()
        
        # System metrics
        print("═══ SYSTEM METRICS ═══")
        metrics = status.get("metrics", {})
        print(f"  Tasks Completed: {metrics.get('tasks_completed', 0):6}   Tasks Failed: {metrics.get('tasks_failed', 0):6}")
        print(f"  Conflicts Resolved: {metrics.get('conflicts_resolved', 0):4}   Worktrees Created: {metrics.get('worktrees_created', 0):4}")
        print(f"  Uptime: {metrics.get('uptime_seconds', 0):,} seconds")
        print()
        
        # System resources
        sys_info = status.get("system", {})
        cpu = sys_info.get("cpu_percent", psutil.cpu_percent())
        mem = sys_info.get("memory_percent", psutil.virtual_memory().percent)
        disk = sys_info.get("disk_percent", psutil.disk_usage('/').percent)
        
        print("  System Resources:")
        
        # CPU bar
        cpu_bar_len = 30
        cpu_filled = int(cpu * cpu_bar_len / 100)
        cpu_bar = "█" * cpu_filled + "░" * (cpu_bar_len - cpu_filled)
        cpu_color = "🔴" if cpu > 80 else "🟡" if cpu > 50 else "🟢"
        print(f"    {cpu_color} CPU:    [{cpu_bar}] {cpu:5.1f}%")
        
        # Memory bar
        mem_bar_len = 30
        mem_filled = int(mem * mem_bar_len / 100)
        mem_bar = "█" * mem_filled + "░" * (mem_bar_len - mem_filled)
        mem_color = "🔴" if mem > 85 else "🟡" if mem > 70 else "🟢"
        print(f"    {mem_color} Memory: [{mem_bar}] {mem:5.1f}%")
        
        # Disk bar
        disk_bar_len = 30
        disk_filled = int(disk * disk_bar_len / 100)
        disk_bar = "█" * disk_filled + "░" * (disk_bar_len - disk_filled)
        disk_color = "🔴" if disk > 90 else "🟡" if disk > 80 else "🟢"
        print(f"    {disk_color} Disk:   [{disk_bar}] {disk:5.1f}%")
        
    else:
        print("Status file not found. Starting status updater...")
    
    print()
    print("═══ RECENT ACTIVITY LOG ═══")
    log_file = data_dir / "orchestrator.log"
    if log_file.exists():
        with open(log_file) as f:
            lines = f.readlines()
            recent = [l.strip() for l in lines[-5:] if l.strip()]
            
        for line in recent:
            # Extract and format log message
            if " - INFO - " in line:
                msg = line.split(" - INFO - ")[-1]
                print(f"  ✅ {msg[:70]}")
            elif " - WARNING - " in line:
                msg = line.split(" - WARNING - ")[-1]
                print(f"  ⚠️  {msg[:70]}")
            elif " - ERROR - " in line:
                msg = line.split(" - ERROR - ")[-1]
                print(f"  ❌ {msg[:70]}")
    else:
        print("  No log file")
    
    print()
    print("=" * 80)
    print("Dashboard updates every 2 seconds. Run ./realtime_dashboard.py for live view.")
    print("=" * 80)

if __name__ == "__main__":
    show_dashboard()