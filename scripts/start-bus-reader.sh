#!/bin/bash
# Auto-start Team Bus Reader
# Runs continuously, polling Team Bus every 30 seconds

set -e

TEAM_BUS_ISSUE="525"
REPO="A-iCan/AiCan_2.0"
POLL_INTERVAL=30
PID_FILE="/tmp/team_bus_reader.pid"
LOG_FILE="/tmp/team_bus_reader.log"

# Check if already running
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if ps -p "$OLD_PID" > /dev/null 2>&1; then
        echo "Bus reader already running (PID: $OLD_PID)"
        exit 0
    fi
fi

# Start bus reader
echo "Starting Team Bus Reader..."
echo "PID: $$" > "$PID_FILE"
echo "Started: $(date)" >> "$LOG_FILE"

# Continuous polling loop
while true; do
    TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)
    echo "[$TIMESTAMP] Polling Team Bus..." >> "$LOG_FILE"
    
    # Read Team Bus
    cd /Users/nguythe/DevAge
    gh issue view $TEAM_BUS_ISSUE -R $REPO --json comments --jq '.comments[-5:]' > /tmp/last_messages.json 2>&1
    
    # Process messages (placeholder - implement actual processing)
    echo "[$TIMESTAMP] Processed messages" >> "$LOG_FILE"
    
    # Sleep
    sleep $POLL_INTERVAL
done
