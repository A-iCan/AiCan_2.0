#!/bin/bash
# Startup script for AiCan 2.0 Autonomous System
# Coordinates with Claude Code CLI in Terminal

echo "🤖 Starting AiCan 2.0 Autonomous System"
echo "========================================"

# Set environment variables
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
export AICAN_ENV="production"
export AICAN_MODE="autonomous"

# Create necessary directories
mkdir -p logs/autonomous_system
mkdir -p data/autonomous_system
mkdir -p artifacts/autonomous_system
mkdir -p monitoring/autonomous_system

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed or not in PATH"
    exit 1
fi

# Check if required packages are installed
echo "📦 Checking dependencies..."
python3 -c "
import sys
required_packages = ['asyncio', 'json', 'logging', 'pathlib', 'yaml', 'psutil']
missing_packages = []

for package in required_packages:
    try:
        __import__(package)
    except ImportError:
        missing_packages.append(package)

if missing_packages:
    print(f'❌ Missing packages: {missing_packages}')
    print('Installing missing packages...')
    import subprocess
    subprocess.run([sys.executable, '-m', 'pip', 'install'] + missing_packages)
else:
    print('✅ All required packages are available')
"

# Check system resources
echo "💻 Checking system resources..."
python3 -c "
import psutil
import sys

cpu_percent = psutil.cpu_percent(interval=1)
memory = psutil.virtual_memory()
disk = psutil.disk_usage('/')

print(f'CPU Usage: {cpu_percent}%')
print(f'Memory Usage: {memory.percent}%')
print(f'Disk Usage: {disk.percent}%')

if cpu_percent > 90:
    print('⚠️  High CPU usage detected')
if memory.percent > 90:
    print('⚠️  High memory usage detected')
if disk.percent > 90:
    print('⚠️  High disk usage detected')
"

# Check for existing processes
echo "🔍 Checking for existing processes..."
if pgrep -f "production_autonomous_system.py" > /dev/null; then
    echo "⚠️  Autonomous system is already running"
    echo "Stopping existing process..."
    pkill -f "production_autonomous_system.py"
    sleep 2
fi

if pgrep -f "cli_coordination_autonomous_workflow.py" > /dev/null; then
    echo "⚠️  CLI coordination workflow is already running"
    echo "Stopping existing process..."
    pkill -f "cli_coordination_autonomous_workflow.py"
    sleep 2
fi

# Start the autonomous system
echo "🚀 Starting autonomous system..."

# Start CLI coordination workflow in background
echo "Starting CLI coordination workflow..."
nohup python3 cli_coordination_autonomous_workflow.py > logs/autonomous_system/cli_coordination.log 2>&1 &
CLI_COORD_PID=$!

# Start collaborative development script in background
echo "Starting collaborative development script..."
nohup python3 collaborative_dev_script.py > logs/autonomous_system/collaborative_dev.log 2>&1 &
COLLAB_DEV_PID=$!

# Start production autonomous system
echo "Starting production autonomous system..."
python3 production_autonomous_system.py &
AUTONOMOUS_PID=$!

# Save PIDs for later reference
echo $CLI_COORD_PID > .autonomous_pids/cli_coord.pid
echo $COLLAB_DEV_PID > .autonomous_pids/collab_dev.pid
echo $AUTONOMOUS_PID > .autonomous_pids/autonomous.pid

# Create PID directory
mkdir -p .autonomous_pids

echo "✅ Autonomous system started successfully!"
echo "📊 Process IDs:"
echo "   CLI Coordination: $CLI_COORD_PID"
echo "   Collaborative Dev: $COLLAB_DEV_PID"
echo "   Autonomous System: $AUTONOMOUS_PID"
echo ""
echo "📁 Logs are available in:"
echo "   - logs/autonomous_system/"
echo "   - logs/cli_coordination.log"
echo "   - logs/collaborative_dev.log"
echo ""
echo "🔧 To stop the system, run: ./stop_autonomous_system.sh"
echo "📈 To monitor the system, run: ./monitor_autonomous_system.sh"

# Wait for the main process
wait $AUTONOMOUS_PID
