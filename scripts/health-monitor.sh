#!/bin/bash
# Continuous Health Monitoring Script

while true; do
    TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
    AGENTS=$(ps aux | grep -E "(claude_code|workflow_manager|general_purpose)" | grep -v grep | wc -l)
    MEMORY=$(ps aux | grep -E "(python3.*agents|node.*AiCan)" | awk '{sum+=$4} END {printf "%.1f", sum}')

    echo "[$TIMESTAMP] Agents: $AGENTS, Memory: ${MEMORY}%"

    # Log to monitoring file
    echo "[$TIMESTAMP],agents:$AGENTS,memory:${MEMORY}%" >> "/Users/nguythe/AiCan_2.0/logs/health-metrics.csv"

    sleep 30
done
