#!/bin/bash
# System and Internet Performance Monitor
# Monitors bus autopilot and critical services

LOG_FILE="/tmp/system_performance.log"
AUTOPILOT_PID=$(cat /tmp/bus_autopilot.pid 2>/dev/null)

echo "=== SYSTEM PERFORMANCE MONITOR STARTED $(date) ===" | tee -a $LOG_FILE

while true; do
    TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)
    
    # Bus autopilot metrics
    if [ -n "$AUTOPILOT_PID" ]; then
        AUTOPILOT_CPU=$(ps -p $AUTOPILOT_PID -o %cpu= 2>/dev/null | tr -d ' ')
        AUTOPILOT_MEM=$(ps -p $AUTOPILOT_PID -o %mem= 2>/dev/null | tr -d ' ')
        AUTOPILOT_STATUS=$(ps -p $AUTOPILOT_PID -o stat= 2>/dev/null | tr -d ' ')
        
        if [ -z "$AUTOPILOT_CPU" ]; then
            echo "[$TIMESTAMP] ❌ Bus autopilot STOPPED (PID $AUTOPILOT_PID not found)" | tee -a $LOG_FILE
            exit 1
        else
            echo "[$TIMESTAMP] ✅ Autopilot: CPU=${AUTOPILOT_CPU}% MEM=${AUTOPILOT_MEM}% STATUS=$AUTOPILOT_STATUS" | tee -a $LOG_FILE
        fi
    fi
    
    # System metrics
    CPU_TOTAL=$(top -l 1 | grep "CPU usage" | awk '{print $3}' | sed 's/%//')
    MEM_USED=$(top -l 1 | grep "PhysMem" | awk '{print $2}')
    
    echo "[$TIMESTAMP] System: CPU=${CPU_TOTAL}% MEM=${MEM_USED}" | tee -a $LOG_FILE
    
    # Internet connectivity (every 5th iteration)
    if [ $((SECONDS % 300)) -lt 60 ]; then
        GITHUB_TIME=$(curl -s -o /dev/null -w "%{time_total}" -m 5 https://api.github.com/ 2>/dev/null || echo "TIMEOUT")
        GEMINI_TIME=$(curl -s -o /dev/null -w "%{time_total}" -m 5 https://generativelanguage.googleapis.com/ 2>/dev/null || echo "TIMEOUT")
        
        echo "[$TIMESTAMP] Internet: GitHub=${GITHUB_TIME}s Gemini=${GEMINI_TIME}s" | tee -a $LOG_FILE
        
        # Alert if latency > 2 seconds
        if [ "$GITHUB_TIME" != "TIMEOUT" ] && (( $(echo "$GITHUB_TIME > 2.0" | bc -l 2>/dev/null || echo 0) )); then
            echo "[$TIMESTAMP] ⚠️ HIGH LATENCY: GitHub API ${GITHUB_TIME}s (threshold: 2.0s)" | tee -a $LOG_FILE
        fi
    fi
    
    # Bus activity metrics
    if [ -f /Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl ]; then
        OUTBOX_COUNT=$(wc -l < /Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl)
        echo "[$TIMESTAMP] Bus: Outbox messages=${OUTBOX_COUNT}" | tee -a $LOG_FILE
    fi
    
    # Sleep 60 seconds between checks
    sleep 60
done

