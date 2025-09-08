#!/bin/bash
# Monitoring script for AiCan 2.0 Autonomous System

echo "📊 AiCan 2.0 Autonomous System Monitor"
echo "======================================"

# Check if PIDs exist
if [ ! -d ".autonomous_pids" ]; then
    echo "❌ No autonomous system PIDs found. System may not be running."
    exit 1
fi

# Function to check if process is running
check_process() {
    local pid_file=$1
    local process_name=$2

    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            echo "✅ $process_name is running (PID: $pid)"
            return 0
        else
            echo "❌ $process_name is not running (PID: $pid)"
            return 1
        fi
    else
        echo "❌ $process_name PID file not found"
        return 1
    fi
}

# Check all processes
echo "🔍 Checking processes..."
check_process ".autonomous_pids/cli_coord.pid" "CLI Coordination"
check_process ".autonomous_pids/collab_dev.pid" "Collaborative Development"
check_process ".autonomous_pids/autonomous.pid" "Autonomous System"

echo ""

# Check system resources
echo "💻 System Resources:"
python3 -c "
import psutil
import sys

cpu_percent = psutil.cpu_percent(interval=1)
memory = psutil.virtual_memory()
disk = psutil.disk_usage('/')

print(f'CPU Usage: {cpu_percent}%')
print(f'Memory Usage: {memory.percent}%')
print(f'Disk Usage: {disk.percent}%')

# Check Python processes
python_processes = []
for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if 'python' in proc.info['name'].lower():
            python_processes.append(proc.info['pid'])
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        continue

print(f'Python Processes: {len(python_processes)}')
"

echo ""

# Check log files
echo "📁 Recent Log Activity:"
if [ -d "logs/autonomous_system" ]; then
    echo "Autonomous System Logs:"
    ls -la logs/autonomous_system/ | head -5
    echo ""

    echo "Recent Errors:"
    grep -i "error" logs/autonomous_system/*.log 2>/dev/null | tail -5 || echo "No errors found"
    echo ""

    echo "Recent Activity:"
    tail -5 logs/autonomous_system/autonomous_system.log 2>/dev/null || echo "No log file found"
else
    echo "❌ No log directory found"
fi

echo ""

# Check coordination files
echo "🤝 Coordination Status:"
if [ -f "cli_coordination.json" ]; then
    echo "CLI Coordination Status:"
    python3 -c "
import json
try:
    with open('cli_coordination.json', 'r') as f:
        data = json.load(f)
    print(f'  Status: {data.get(\"workflow_status\", \"unknown\")}')
    print(f'  Last Update: {data.get(\"last_update\", \"unknown\")}')
    print(f'  CLI Status: {data.get(\"cli_status\", {}).get(\"status\", \"unknown\")}')
except Exception as e:
    print(f'  Error reading coordination file: {e}')
"
else
    echo "❌ No coordination file found"
fi

echo ""

# Check task queue
echo "📋 Task Queue Status:"
if [ -f "task_queue.json" ]; then
    echo "Task Queue:"
    python3 -c "
import json
try:
    with open('task_queue.json', 'r') as f:
        tasks = json.load(f)
    print(f'  Total Tasks: {len(tasks)}')
    completed = len([t for t in tasks if t.get('status') == 'completed'])
    pending = len([t for t in tasks if t.get('status') == 'pending'])
    assigned = len([t for t in tasks if t.get('status') == 'assigned'])
    print(f'  Completed: {completed}')
    print(f'  Pending: {pending}')
    print(f'  Assigned: {assigned}')
except Exception as e:
    print(f'  Error reading task queue: {e}')
"
else
    echo "❌ No task queue file found"
fi

echo ""

# Check system status
echo "📈 System Status:"
if [ -f "monitoring/autonomous_system/system_status.json" ]; then
    echo "System Status:"
    python3 -c "
import json
try:
    with open('monitoring/autonomous_system/system_status.json', 'r') as f:
        data = json.load(f)
    print(f'  Status: {data.get(\"system_status\", \"unknown\")}')
    print(f'  Health: {data.get(\"health_status\", {}).get(\"status\", \"unknown\")}')
    print(f'  Health Score: {data.get(\"health_status\", {}).get(\"health_score\", \"unknown\")}')
    print(f'  Restart Count: {data.get(\"restart_count\", \"unknown\")}')
    print(f'  Error Count: {data.get(\"error_count\", \"unknown\")}')
except Exception as e:
    print(f'  Error reading system status: {e}')
"
else
    echo "❌ No system status file found"
fi

echo ""
echo "🔧 To stop the system, run: ./stop_autonomous_system.sh"
echo "🔄 To restart the system, run: ./start_autonomous_system.sh"
