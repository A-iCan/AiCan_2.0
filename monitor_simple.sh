#!/usr/bin/env bash
# Simple monitoring without JSON dependencies
while true; do
    sleep 300  # 5 minutes
    echo "$(date): Monitor heartbeat" >> logs/simple_monitor.log
    
    # Log GPS entry if available
    if [[ -f "scripts/lib/log_lane.sh" ]]; then
        ./scripts/lib/log_lane.sh "MONITOR" "heartbeat" 2>/dev/null || true
    fi
    
    # Simple service check
    if ! pgrep -f "relay.*5100" >/dev/null; then
        echo "$(date): WARNING - Relay service not found" >> logs/simple_monitor.log
    fi
done
