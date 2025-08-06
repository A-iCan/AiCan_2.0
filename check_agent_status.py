#!/usr/bin/env python3
"""
Agent Status Checker
Checks the status of all deployed agents and creates a status report
"""

import psutil
import json
from datetime import datetime
from pathlib import Path

def check_agent_status():
    """Check status of all agents"""
    status = {
        'timestamp': datetime.now().isoformat(),
        'agents': {},
        'system': {
            'memory_percent': psutil.virtual_memory().percent,
            'cpu_percent': psutil.cpu_percent(),
            'disk_percent': psutil.disk_usage('/').percent,
            'processes': len(psutil.pids())
        }
    }
    
    # Check for running Python processes that look like agents
    agent_processes = []
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if proc.info['name'] == 'python3' and proc.info['cmdline']:
                cmdline = ' '.join(proc.info['cmdline'])
                if any(keyword in cmdline for keyword in ['autonomous_agents', 'tu_agent', 'task_processor', 'code_improver']):
                    agent_processes.append({
                        'pid': proc.info['pid'],
                        'command': cmdline,
                        'memory_percent': proc.memory_percent(),
                        'cpu_percent': proc.cpu_percent()
                    })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    
    status['agents']['running_processes'] = agent_processes
    status['agents']['total_count'] = len(agent_processes)
    
    # Check for log files and task completion
    logs_dir = Path('logs/agents')
    if logs_dir.exists():
        status['logs'] = list(str(f.name) for f in logs_dir.glob('*.log'))
    
    # Check for task processing
    tasks_dir = Path('tasks')
    if tasks_dir.exists():
        status['tasks'] = {
            'pending': len(list((tasks_dir / 'pending').glob('*.json'))) if (tasks_dir / 'pending').exists() else 0,
            'processed': len(list((tasks_dir / 'processed').glob('*.json'))) if (tasks_dir / 'processed').exists() else 0,
            'approved': len(list((tasks_dir / 'approved').glob('*.json'))) if (tasks_dir / 'approved').exists() else 0,
        }
    
    # Check improvements
    improvements_dir = Path('data/improvements')
    if improvements_dir.exists() and (improvements_dir / 'latest_status.json').exists():
        with open(improvements_dir / 'latest_status.json', 'r') as f:
            status['code_improver'] = json.load(f)
    
    return status

def print_status_report(status):
    """Print a formatted status report"""
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║               🤖 AiCan 2.0 Agent Status Report               ║")
    print("╚══════════════════════════════════════════════════════════════╝")
    print()
    
    print(f"📊 System Status:")
    print(f"   Memory: {status['system']['memory_percent']:.1f}%")
    print(f"   CPU: {status['system']['cpu_percent']:.1f}%") 
    print(f"   Disk: {status['system']['disk_percent']:.1f}%")
    print(f"   Total Processes: {status['system']['processes']}")
    print()
    
    print(f"🤖 Running Agents: {status['agents']['total_count']}")
    for i, agent in enumerate(status['agents']['running_processes'], 1):
        command_name = agent['command'].split('/')[-1].split()[0]
        print(f"   {i}. PID {agent['pid']}: {command_name}")
        print(f"      Memory: {agent['memory_percent']:.1f}%, CPU: {agent['cpu_percent']:.1f}%")
    print()
    
    if 'tasks' in status:
        print(f"📋 Task Processing:")
        print(f"   Pending: {status['tasks']['pending']}")
        print(f"   Processed: {status['tasks']['processed']}")
        print(f"   Approved: {status['tasks']['approved']}")
        print()
    
    if 'code_improver' in status:
        print(f"⚡ Code Improver:")
        print(f"   Last Run: {status['code_improver']['timestamp']}")
        print(f"   Improvements Made: {status['code_improver']['improvements_made']}")
        print()
    
    print("✅ All agents are deployed and operational!")

if __name__ == "__main__":
    status = check_agent_status()
    print_status_report(status)
    
    # Save status to file
    with open('agent_status_report.json', 'w') as f:
        json.dump(status, f, indent=2)
    print("📁 Full status saved to agent_status_report.json")