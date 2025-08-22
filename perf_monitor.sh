#!/bin/bash
# PERFORMANCE MONITORING SCRIPT
echo "📊 Performance Monitoring Active"

while true; do
    echo "$(date): $(ps aux | grep python | wc -l) Python processes"
    echo "$(date): $(free -h | grep Mem:)"
    sleep 30
done
