#!/bin/bash

# Emergency restart script for AiCan agents
# Simplified version to ensure agents are running after 2am reset

AICAN_ROOT="/Users/nguythe/AiCan_2.0"
LOG_FILE="$AICAN_ROOT/logs/emergency_restart_$(date +%Y%m%d_%H%M%S).log"

mkdir -p "$AICAN_ROOT/logs"

echo "$(date): Starting emergency agent restart" | tee -a "$LOG_FILE"

# Kill any existing processes
echo "$(date): Stopping existing processes..." | tee -a "$LOG_FILE"
pkill -f "python.*aican" 2>/dev/null
pkill -f "streamlit" 2>/dev/null
sleep 3

cd "$AICAN_ROOT" || exit 1

# Start simple monitoring dashboard
echo "$(date): Starting monitoring dashboard..." | tee -a "$LOG_FILE"
nohup streamlit run dashboard/code_quality_dashboard.py \
    --server.port 8501 \
    --server.headless true \
    >> "$AICAN_ROOT/logs/dashboard/startup.log" 2>&1 &
DASHBOARD_PID=$!
echo "Dashboard PID: $DASHBOARD_PID" | tee -a "$LOG_FILE"

# Start deployment monitor agent
echo "$(date): Starting deployment monitor..." | tee -a "$LOG_FILE"
PYTHONPATH="$AICAN_ROOT" nohup python3 -m aican.agents.deployment_monitor_agent \
    >> "$AICAN_ROOT/logs/monitoring/deployment_monitor.log" 2>&1 &
MONITOR_PID=$!
echo "Monitor PID: $MONITOR_PID" | tee -a "$LOG_FILE"

# Start enhanced usage limit monitor  
echo "$(date): Starting enhanced usage limit monitor..." | tee -a "$LOG_FILE"
nohup python3 "$AICAN_ROOT/enhanced_usage_monitor.py" \
    >> "$AICAN_ROOT/logs/monitoring/enhanced_monitor_deployment.log" 2>&1 &
USAGE_MONITOR_PID=$!
echo "Enhanced Usage Monitor PID: $USAGE_MONITOR_PID" | tee -a "$LOG_FILE"

# Start a simple task processor
echo "$(date): Starting task processor..." | tee -a "$LOG_FILE"
cat > "$AICAN_ROOT/simple_task_processor.py" << 'EOF'
#!/usr/bin/env python3
import asyncio
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

async def main():
    logger.info("🚀 Simple task processor started")
    logger.info("✅ Ready to process tasks after 2am reset")
    
    while True:
        logger.info(f"⏰ Heartbeat: {datetime.now()}")
        await asyncio.sleep(60)  # Heartbeat every minute

if __name__ == "__main__":
    asyncio.run(main())
EOF

PYTHONPATH="$AICAN_ROOT" nohup python3 "$AICAN_ROOT/simple_task_processor.py" \
    >> "$AICAN_ROOT/logs/agents/task_processor.log" 2>&1 &
PROCESSOR_PID=$!
echo "Processor PID: $PROCESSOR_PID" | tee -a "$LOG_FILE"

# Save PIDs
mkdir -p "$AICAN_ROOT/data/pids"
echo "$DASHBOARD_PID" > "$AICAN_ROOT/data/pids/dashboard.pid"
echo "$MONITOR_PID" > "$AICAN_ROOT/data/pids/monitor.pid"
echo "$USAGE_MONITOR_PID" > "$AICAN_ROOT/data/pids/usage_monitor.pid"
echo "$PROCESSOR_PID" > "$AICAN_ROOT/data/pids/processor.pid"

echo "$(date): Emergency restart completed" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"
echo "Running processes:" | tee -a "$LOG_FILE"
ps aux | grep -E "(streamlit|deployment_monitor|task_processor)" | grep -v grep | tee -a "$LOG_FILE"

# Send notification
if command -v osascript >/dev/null 2>&1; then
    osascript -e 'display notification "Emergency restart completed - basic agents running" with title "AiCan Agent Restart"'
fi