#!/bin/bash

# Agent Relaunch Script for 2am Reset
# Automatically restarts all AiCan agents when usage limit resets

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AICAN_ROOT="/Users/nguythe/AiCan_2.0"
LOG_FILE="$AICAN_ROOT/logs/relaunch_$(date +%Y%m%d_%H%M%S).log"

# Create logs directory if it doesn't exist
mkdir -p "$AICAN_ROOT/logs"

echo "$(date): Starting 2am agent relaunch process" >> "$LOG_FILE"

# Install missing dependencies
echo "$(date): Checking and installing dependencies..." >> "$LOG_FILE"
cd "$AICAN_ROOT" || exit 1
pip3 install langgraph >> "$LOG_FILE" 2>&1

# Clean up any problematic temp directories
echo "$(date): Cleaning up temporary directories..." >> "$LOG_FILE"
rm -rf /tmp/aican_* 2>/dev/null

# Stop all existing agents
echo "$(date): Stopping existing agents..." >> "$LOG_FILE"
pkill -f "python.*aican" 2>/dev/null
pkill -f "tu_orchestration" 2>/dev/null
pkill -f "autonomous" 2>/dev/null
pkill -f "streamlit" 2>/dev/null

# Wait for processes to terminate
sleep 5

# Change to AiCan directory
cd "$AICAN_ROOT" || exit 1

# Restart Tu Orchestration System
echo "$(date): Starting Tu Orchestration..." >> "$LOG_FILE"
if [ -f "./start_tu_orchestration.sh" ]; then
    ./start_tu_orchestration.sh >> "$LOG_FILE" 2>&1 &
fi

# Restart Autonomous Agents
echo "$(date): Starting Autonomous Agents..." >> "$LOG_FILE"
if [ -f "./start_autonomous.sh" ]; then
    ./start_autonomous.sh >> "$LOG_FILE" 2>&1 &
fi

# Restart main deployment
echo "$(date): Starting main deployment..." >> "$LOG_FILE"
if [ -f "./deployment/scripts/start_all.sh" ]; then
    ./deployment/scripts/start_all.sh >> "$LOG_FILE" 2>&1 &
fi

# Wait for services to start
sleep 10

# Verify agents are running
echo "$(date): Verifying agent status..." >> "$LOG_FILE"
pgrep -f "python.*aican" >> "$LOG_FILE" 2>&1
pgrep -f "tu_orchestration" >> "$LOG_FILE" 2>&1

echo "$(date): Agent relaunch process completed" >> "$LOG_FILE"

# Send notification (if available)
if command -v osascript >/dev/null 2>&1; then
    osascript -e 'display notification "All AiCan agents have been relaunched for 2am reset" with title "Agent Relaunch Complete"'
fi
