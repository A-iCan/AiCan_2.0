#!/usr/bin/env bash
# AiCan S2 SRE Health Monitoring
# Based on Google SRE golden signals: Latency, Traffic, Errors, Saturation

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
LOG_FILE="$PROJECT_ROOT/logs/sre-monitor.log"

mkdir -p "$(dirname "$LOG_FILE")"

log_metric() {
    echo "[$(date -Iseconds)] $*" | tee -a "$LOG_FILE"
}

check_health_endpoint() {
    local endpoint="$1"
    local name="$2"
    
    if response=$(curl -s -w ",%{http_code},%{time_total}" "$endpoint" 2>/dev/null); then
        http_code=$(echo "$response" | cut -d',' -f2)
        time_total=$(echo "$response" | cut -d',' -f3)
        
        if [[ "$http_code" == "200" ]]; then
            log_metric "HEALTH_OK $name http_code=$http_code latency=${time_total}s"
            return 0
        else
            log_metric "HEALTH_ERROR $name http_code=$http_code"
            return 1
        fi
    else
        log_metric "HEALTH_ERROR $name connection_failed"
        return 1
    fi
}

main() {
    log_metric "SRE_MONITOR_START version=1.0"
    
    # Golden Signal 1: Latency & Errors
    check_health_endpoint "http://localhost:3000/api/enterprise/health" "enterprise-api"
    check_health_endpoint "http://localhost:9004/live" "tu-control"
    
    # Golden Signal 2: Traffic (placeholder for request rates)
    log_metric "TRAFFIC_METRIC placeholder=1"
    
    # Golden Signal 3: Saturation (system resources)
    if command -v top >/dev/null 2>&1; then
        cpu_usage=$(top -l 1 -n 0 | grep "CPU usage" | awk '{print $3}' | sed 's/%//')
        log_metric "SATURATION_CPU usage=${cpu_usage:-unknown}%"
    fi
    
    # Test Ollama if available
    if command -v ./bin/aican-llama >/dev/null 2>&1; then
        if ./bin/aican-llama health >/dev/null 2>&1; then
            log_metric "HEALTH_OK ollama-local"
        else
            log_metric "HEALTH_ERROR ollama-local"
        fi
    fi
    
    log_metric "SRE_MONITOR_COMPLETE"
}

main "$@"
