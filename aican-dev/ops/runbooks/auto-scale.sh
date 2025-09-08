#!/bin/bash
# Automated scaling runbook for AiCan Fly

set -euo pipefail

THRESHOLD_CPU=80
THRESHOLD_MEMORY=85
MAX_REPLICAS=10
MIN_REPLICAS=2

echo "🔍 Checking system resources..."

# Get current CPU and memory usage
CPU_USAGE=$(docker stats --no-stream --format "table {{.CPUPerc}}" | grep -v CPU | sed 's/%//' | awk '{sum += $1} END {print sum/NR}')
MEMORY_USAGE=$(docker stats --no-stream --format "table {{.MemPerc}}" | grep -v MEM | sed 's/%//' | awk '{sum += $1} END {print sum/NR}')

echo "Current CPU usage: ${CPU_USAGE}%"
echo "Current Memory usage: ${MEMORY_USAGE}%"

# Scale up if thresholds exceeded
if (( $(echo "$CPU_USAGE > $THRESHOLD_CPU" | bc -l) )) || (( $(echo "$MEMORY_USAGE > $THRESHOLD_MEMORY" | bc -l) )); then
    echo "⚠️ Thresholds exceeded - scaling up services"

    # Get current replica count
    CURRENT_REPLICAS=$(docker service ls --filter name=aican-fly_api-gateway --format "{{.Replicas}}" | cut -d'/' -f1)

    if [ "$CURRENT_REPLICAS" -lt "$MAX_REPLICAS" ]; then
        NEW_REPLICAS=$((CURRENT_REPLICAS + 1))
        echo "📈 Scaling API Gateway from $CURRENT_REPLICAS to $NEW_REPLICAS replicas"
        docker service scale aican-fly_api-gateway=$NEW_REPLICAS

        # Wait for health checks
        sleep 30

        # Verify scaling was successful
        docker service ps aican-fly_api-gateway --filter desired-state=running
    else
        echo "⚠️ Already at maximum replicas ($MAX_REPLICAS)"
    fi
else
    echo "✅ System resources within normal limits"
fi
