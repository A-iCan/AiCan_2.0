#!/bin/bash
echo "📊 Tu Agent Status"
echo "=================="
if [ -f tu_agent_services.pid ]; then
    PIDS=$(cat tu_agent_services.pid | grep -E '"[0-9]+"' | grep -oE '[0-9]+')
    for PID in $PIDS; do
        if ps -p $PID > /dev/null 2>&1; then
            echo "✅ Service $PID: RUNNING"
        else
            echo "❌ Service $PID: STOPPED"
        fi
    done
else
    echo "❌ No service PIDs found"
fi

if [ -f data/tu_agent/metrics/latest_health.json ]; then
    echo ""
    echo "📋 Latest Health Check:"
    cat data/tu_agent/metrics/latest_health.json | grep -E "timestamp|status" | sed 's/[",]//g'
fi
