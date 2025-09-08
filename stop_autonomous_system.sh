#!/bin/bash
# Stop script for AiCan 2.0 Autonomous System

echo "🛑 Stopping AiCan 2.0 Autonomous System"
echo "======================================="

# Function to stop process
stop_process() {
    local pid_file=$1
    local process_name=$2

    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            echo "Stopping $process_name (PID: $pid)..."
            kill -TERM "$pid"
            sleep 2

            # Check if still running
            if ps -p "$pid" > /dev/null 2>&1; then
                echo "Force stopping $process_name..."
                kill -KILL "$pid"
                sleep 1
            fi

            if ps -p "$pid" > /dev/null 2>&1; then
                echo "❌ Failed to stop $process_name"
                return 1
            else
                echo "✅ $process_name stopped successfully"
                return 0
            fi
        else
            echo "⚠️  $process_name is not running (PID: $pid)"
            return 0
        fi
    else
        echo "⚠️  $process_name PID file not found"
        return 0
    fi
}

# Stop all processes
echo "🛑 Stopping processes..."

stop_process ".autonomous_pids/autonomous.pid" "Autonomous System"
stop_process ".autonomous_pids/collab_dev.pid" "Collaborative Development"
stop_process ".autonomous_pids/cli_coord.pid" "CLI Coordination"

echo ""

# Clean up PID files
echo "🧹 Cleaning up PID files..."
if [ -d ".autonomous_pids" ]; then
    rm -f .autonomous_pids/*.pid
    echo "✅ PID files cleaned up"
else
    echo "⚠️  No PID directory found"
fi

echo ""

# Check for any remaining processes
echo "🔍 Checking for remaining processes..."
remaining_processes=$(pgrep -f "production_autonomous_system.py\|cli_coordination_autonomous_workflow.py\|collaborative_dev_script.py" | wc -l)

if [ "$remaining_processes" -gt 0 ]; then
    echo "⚠️  Found $remaining_processes remaining processes"
    echo "Force stopping remaining processes..."
    pkill -f "production_autonomous_system.py"
    pkill -f "cli_coordination_autonomous_workflow.py"
    pkill -f "collaborative_dev_script.py"
    sleep 2

    # Check again
    remaining_processes=$(pgrep -f "production_autonomous_system.py\|cli_coordination_autonomous_workflow.py\|collaborative_dev_script.py" | wc -l)
    if [ "$remaining_processes" -gt 0 ]; then
        echo "❌ Some processes could not be stopped"
    else
        echo "✅ All remaining processes stopped"
    fi
else
    echo "✅ No remaining processes found"
fi

echo ""

# Save final status
echo "💾 Saving final status..."
python3 -c "
import json
from datetime import datetime

final_status = {
    'timestamp': datetime.now().isoformat(),
    'status': 'stopped',
    'message': 'Autonomous system stopped gracefully'
}

try:
    with open('monitoring/autonomous_system/final_status.json', 'w') as f:
        json.dump(final_status, f, indent=2)
    print('✅ Final status saved')
except Exception as e:
    print(f'❌ Error saving final status: {e}')
"

echo ""
echo "✅ AiCan 2.0 Autonomous System stopped successfully!"
echo "📁 Logs are available in: logs/autonomous_system/"
echo "🔄 To restart the system, run: ./start_autonomous_system.sh"
