#!/bin/bash
#
# AiCan Service Status Checker
#

PID_DIR="/tmp/aican_pids"

echo "======================================================================="
echo "📊 AiCan 2.0 Service Status"
echo "======================================================================="
echo ""

total=0
running=0

for service in metrics_server orchestrator core_agents; do
    total=$((total + 1))
    pid_file="$PID_DIR/${service}.pid"

    if [ -f "$pid_file" ]; then
        pid=$(cat "$pid_file")

        if kill -0 $pid 2>/dev/null; then
            # Get uptime
            ps_time=$(ps -o etime= -p $pid 2>/dev/null | tr -d ' ')
            mem=$(ps -o rss= -p $pid 2>/dev/null | awk '{printf "%.1f", $1/1024}')
            echo "  ✅ $service"
            echo "     PID: $pid | Uptime: $ps_time | Memory: ${mem}MB"
            running=$((running + 1))
        else
            echo "  ❌ $service (PID $pid dead)"
        fi
    else
        echo "  ❌ $service (not started)"
    fi
    echo ""
done

echo "======================================================================="
echo "Status: $running/$total services running"
echo "======================================================================="

if [ $running -eq $total ]; then
    exit 0
else
    exit 1
fi
