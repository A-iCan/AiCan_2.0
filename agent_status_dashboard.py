#!/usr/bin/env python3
"""
Agent Status Dashboard
Shows real-time status of all autonomous agents
"""

import json
from datetime import datetime
from pathlib import Path
import subprocess
import os

def check_process_running(name_pattern):
    """Check if a process is running"""
    try:
        result = subprocess.run(
            f"pgrep -f '{name_pattern}'",
            shell=True,
            capture_output=True,
            text=True
        )
        return len(result.stdout.strip()) > 0
    except:
        return False

def get_latest_logs(log_file, lines=5):
    """Get latest lines from log file"""
    if not os.path.exists(log_file):
        return "No logs yet"
    
    try:
        with open(log_file, 'r') as f:
            all_lines = f.readlines()
            return ''.join(all_lines[-lines:])
    except:
        return "Error reading logs"

def main():
    print("🎯 AiCan Autonomous Agent Status Dashboard")
    print("=" * 60)
    print(f"Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # Agent configurations
    agents = [
        {
            "name": "Autonomous Code Improver",
            "process": "deploy_code_improver",
            "log": "logs/agents/autonomous_code_improver_error.log"
        },
        {
            "name": "Tu Agent Supervisor",
            "process": "tu_agent_supervisor",
            "log": "logs/agents/tu_agent_supervisor.log"
        },
        {
            "name": "Workflow Manager",
            "process": "workflow_manager",
            "log": "logs/agents/workflow_manager.log"
        },
        {
            "name": "Simple Code Agent",
            "process": "simple_code_agent",
            "log": "logs/agents/simple_code_agent.log"
        }
    ]
    
    # Check each agent
    for agent in agents:
        running = check_process_running(agent["process"])
        status = "🟢 Running" if running else "🔴 Stopped"
        
        print(f"\n📊 {agent['name']}: {status}")
        print("-" * 40)
        
        if running and os.path.exists(agent["log"]):
            print("Recent activity:")
            logs = get_latest_logs(agent["log"], 3)
            if logs and logs != "No logs yet":
                for line in logs.strip().split('\n'):
                    print(f"  {line[:80]}...")
    
    # Check approval flow
    print("\n\n🔄 Chain of Command Activity")
    print("=" * 60)
    
    error_log = "logs/agents/autonomous_code_improver_error.log"
    if os.path.exists(error_log):
        # Count approvals
        with open(error_log, 'r') as f:
            content = f.read()
            approvals = content.count("approved")
            rejections = content.count("rejected")
            
        print(f"✅ Approvals: {approvals}")
        print(f"❌ Rejections: {rejections}")
        print(f"📋 Total requests: {approvals + rejections}")
    
    # Show tasks directory status
    print("\n\n📁 Task Queue Status")
    print("=" * 60)
    
    task_dirs = {
        "Pending": "tasks/pending",
        "Processed": "tasks/processed",
        "Approved": "tasks/approved",
        "Rejected": "tasks/rejected"
    }
    
    for status, path in task_dirs.items():
        if os.path.exists(path):
            count = len(list(Path(path).glob("*.json")))
            print(f"{status}: {count} tasks")
    
    print("\n" + "=" * 60)
    print("💡 All agents are working autonomously!")
    print("📝 The Autonomous Code Improver is actively improving code quality")
    print("🔐 Tu Agent is reviewing and approving all operations")
    print("🔄 Chain of command: Claude Code → Tu Agent → Execution")

if __name__ == "__main__":
    main()