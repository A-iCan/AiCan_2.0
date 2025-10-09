#!/usr/bin/env bash
# System health monitor - runs every 60s
while true; do
  DISK=$(df -h /System/Volumes/Data | tail -1 | awk '{print $5}' | tr -d '%')
  CPU=$(ps aux | awk '{sum+=$3} END {print int(sum)}')
  MEM=$(ps aux | awk '{sum+=$4} END {print int(sum)}')
  
  echo "{\"ts\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",\"disk_pct\":$DISK,\"cpu_pct\":$CPU,\"mem_pct\":$MEM}" >> ~/DevAge/s23g/bus/system_health.jsonl
  
  [ $DISK -gt 95 ] && echo "ALERT: Disk ${DISK}%" >> ~/DevAge/s23g/bus/alerts.jsonl
  sleep 60
done
