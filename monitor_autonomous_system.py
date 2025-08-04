#!/usr/bin/env python3
"""
Real-time monitoring dashboard for autonomous agents
"""

import os
import time
import subprocess
from datetime import datetime
from pathlib import Path

def clear_screen():
    os.system('clear' if os.name == 'posix' else 'cls')

def get_process_status(pid_file):
    """Check if a process is running using PID file"""
    try:
        if os.path.exists(pid_file):
            with open(pid_file, 'r') as f:
                pid = f.read().strip()
            
            # Check if process is running
            result = subprocess.run(f"ps -p {pid}", shell=True, capture_output=True, text=True)
            if result.returncode == 0:
                return True, pid
    except:
        pass
    return False, None

def get_log_tail(log_file, lines=5):
    """Get last few lines from log file"""
    try:
        if os.path.exists(log_file):
            with open(log_file, 'r') as f:
                all_lines = f.readlines()
                return all_lines[-lines:] if all_lines else []
    except:
        pass
    return []

def count_log_events(log_file, keyword):
    """Count occurrences of keyword in log file"""
    try:
        if os.path.exists(log_file):
            with open(log_file, 'r') as f:
                content = f.read()
                return content.count(keyword)
    except:
        pass
    return 0

def monitor_system():
    """Monitor autonomous system in real-time"""
    
    agents = [
        {
            "name": "Autonomous Code Improver",
            "pid_file": ".code_improver.pid",
            "log_file": "logs/agents/code_improver.log",
            "error_log": "logs/agents/autonomous_code_improver_error.log"
        },
        {
            "name": "Tu Agent Supervisor",
            "pid_file": ".tu_agent.pid",
            "log_file": "logs/agents/tu_supervisor.log"
        },
        {
            "name": "Workflow Manager",
            "pid_file": ".workflow.pid",
            "log_file": "logs/agents/workflow_manager.log"
        },
        {
            "name": "Task Processor",
            "pid_file": ".task_processor.pid",
            "log_file": "logs/agents/task_processor.log"
        }
    ]
    
    while True:
        clear_screen()
        
        print("🤖 AiCan Autonomous System Monitor")
        print("=" * 70)
        print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 70)
        
        # Agent Status
        print("\n📊 Agent Status:")
        print("-" * 70)
        
        all_running = True
        for agent in agents:
            running, pid = get_process_status(agent["pid_file"])
            status = f"🟢 Running (PID: {pid})" if running else "🔴 Stopped"
            print(f"{agent['name']:<30} {status}")
            
            if not running:
                all_running = False
        
        # Activity Metrics
        print("\n📈 Activity Metrics:")
        print("-" * 70)
        
        # Count approvals
        error_log = "logs/agents/autonomous_code_improver_error.log"
        approvals = count_log_events(error_log, "approved")
        rejections = count_log_events(error_log, "rejected")
        tasks = count_log_events(error_log, "Task")
        
        print(f"Approval Requests:    {approvals + rejections}")
        print(f"Approved:            {approvals}")
        print(f"Rejected:            {rejections}")
        print(f"Tasks Processed:     {tasks}")
        
        # Task Queue Status
        print("\n📁 Task Queue Status:")
        print("-" * 70)
        
        queues = {
            "Pending": "tasks/pending",
            "Processed": "tasks/processed",
            "Approved": "tasks/approved",
            "Rejected": "tasks/rejected"
        }
        
        for name, path in queues.items():
            if os.path.exists(path):
                count = len(list(Path(path).glob("*.json")))
                print(f"{name:<15} {count:>3} tasks")
        
        # Recent Activity
        print("\n📜 Recent Activity:")
        print("-" * 70)
        
        # Show last few log entries
        if os.path.exists(error_log):
            recent_logs = get_log_tail(error_log, 3)
            for log in recent_logs:
                log = log.strip()
                if len(log) > 67:
                    print(f"{log[:67]}...")
                else:
                    print(log)
        
        # System Health
        print("\n💚 System Health:")
        print("-" * 70)
        
        if all_running:
            print("✅ All agents operational")
            print("✅ Chain of command active: Claude Code → Tu Agent → Execution")
            print("✅ Autonomous processing enabled")
        else:
            print("⚠️  Some agents are not running")
            print("   Run ./deploy_autonomous_system.sh to restart")
        
        print("\n" + "=" * 70)
        print("Press Ctrl+C to exit | Refreshing every 5 seconds...")
        
        try:
            time.sleep(5)
        except KeyboardInterrupt:
            print("\n\n👋 Monitoring stopped")
            break

if __name__ == "__main__":
    monitor_system()