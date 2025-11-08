#!/bin/bash
# health_check.sh - Collect and report C³ protocol health metrics (Golden Signals)
#
# Implements SOP v24.0 Golden Signals metrics collection:
# - Latency (P95 response time)
# - Error rate (failed operations / total)
# - Throughput (operations per second)
# - CPU saturation (CPU usage %)
#
# Usage: health_check.sh [--detailed] [--output json|text]
# Output to Team Bus: Team Bus health update with metrics every 60 seconds

set -euo pipefail

# Configuration
REPO="A-iCan/AiCan_2.0"
BUS_ISSUE=216
AGENT_NAME="Claude Code"
METRICS_INTERVAL=60  # seconds
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'  # No Color

# Flags
DETAILED=false
OUTPUT_FORMAT="text"

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --detailed)
            DETAILED=true
            shift
            ;;
        --output)
            OUTPUT_FORMAT="$2"
            shift 2
            ;;
        --interval)
            METRICS_INTERVAL="$2"
            shift 2
            ;;
        *)
            echo "Unknown option: $1" >&2
            exit 1
            ;;
    esac
done

# Logging functions
log() {
    echo -e "${GREEN}[$(date -u +'%Y-%m-%dT%H:%M:%SZ')]${NC} $*"
}

warn() {
    echo -e "${YELLOW}[WARN]${NC} $*"
}

error() {
    echo -e "${RED}[ERROR]${NC} $*" >&2
}

# Collect latency metrics (C³ protocol response time)
collect_latency_metrics() {
    local latency_file="/tmp/c3_latency_samples.jsonl"
    local p95_latency=0
    local median_latency=0
    local max_latency=0

    if [[ -f "$latency_file" && $(wc -l < "$latency_file") -gt 0 ]]; then
        # Extract latency values from recorded samples
        local latencies=$(jq -r '.latency_ms' "$latency_file" 2>/dev/null | sort -n)
        local count=$(echo "$latencies" | wc -l)

        if [[ $count -gt 0 ]]; then
            # Calculate P95 (95th percentile)
            local p95_index=$((count * 95 / 100))
            p95_latency=$(echo "$latencies" | sed -n "${p95_index}p")

            # Calculate median (50th percentile)
            local median_index=$((count / 2))
            median_latency=$(echo "$latencies" | sed -n "${median_index}p")

            # Get max
            max_latency=$(echo "$latencies" | tail -1)
        fi
    fi

    echo "p95_ms:$((p95_latency > 0 ? p95_latency : 0)),median_ms:$((median_latency > 0 ? median_latency : 0)),max_ms:$((max_latency > 0 ? max_latency : 0))"
}

# Collect error rate metrics
collect_error_metrics() {
    local history_file="$PROJECT_ROOT/aican/bus/execution_history.jsonl"
    local total_operations=0
    local failed_operations=0
    local error_rate=0

    if [[ -f "$history_file" && $(wc -l < "$history_file") -gt 0 ]]; then
        total_operations=$(wc -l < "$history_file")
        failed_operations=$(grep -c '"status": "FAILED"' "$history_file" || true)

        if [[ $total_operations -gt 0 ]]; then
            error_rate=$(echo "scale=2; $failed_operations * 100 / $total_operations" | bc)
        fi
    fi

    echo "total:$total_operations,failed:$failed_operations,error_rate:$error_rate%"
}

# Collect throughput metrics (operations per second)
collect_throughput_metrics() {
    local history_file="$PROJECT_ROOT/aican/bus/execution_history.jsonl"
    local uptime_seconds=$(($(date +%s) - $(stat -f%B "$history_file" 2>/dev/null || echo 0)))
    local total_operations=0
    local throughput=0

    if [[ -f "$history_file" ]]; then
        total_operations=$(wc -l < "$history_file")

        if [[ $uptime_seconds -gt 0 ]]; then
            throughput=$(echo "scale=2; $total_operations / $uptime_seconds" | bc)
        fi
    fi

    echo "ops_total:$total_operations,uptime_seconds:$uptime_seconds,throughput:$throughput ops/sec"
}

# Collect CPU saturation metrics
collect_cpu_metrics() {
    local cpu_percent=0
    local memory_percent=0

    # Get current process CPU and memory usage (this script + orchestrator)
    if command -v ps &>/dev/null; then
        # macOS/BSD ps format
        local ps_output=$(ps aux | grep -E "[p]ython.*c3_orchestrator|[b]ash.*health_check" | head -1)

        if [[ ! -z "$ps_output" ]]; then
            cpu_percent=$(echo "$ps_output" | awk '{print $3}')
            memory_percent=$(echo "$ps_output" | awk '{print $4}')
        fi
    fi

    echo "cpu:${cpu_percent}%,memory:${memory_percent}%"
}

# Collect active agent metrics
collect_agent_metrics() {
    local active_agents=0

    # Count active agent processes
    if command -v ps &>/dev/null; then
        active_agents=$(ps aux | grep -c "[p]ython.*agent" || true)
    fi

    echo "active_agents:$active_agents"
}

# Collect Team Bus metrics
collect_bus_metrics() {
    local bus_comments=0
    local last_update=""

    if gh auth status >/dev/null 2>&1; then
        local bus_data=$(gh issue view "$BUS_ISSUE" -R "$REPO" --json comments 2>/dev/null || echo "")

        if [[ ! -z "$bus_data" ]]; then
            bus_comments=$(echo "$bus_data" | jq '.comments | length' 2>/dev/null || echo 0)
            last_update=$(echo "$bus_data" | jq -r '.comments[-1].createdAt' 2>/dev/null || echo "unknown")
        fi
    fi

    echo "comments:$bus_comments,last_update:${last_update}"
}

# Format output as JSON
format_json() {
    local timestamp="$1"
    local latency="$2"
    local errors="$3"
    local throughput="$4"
    local cpu="$5"
    local agents="$6"
    local bus="$7"

    cat <<EOF
{
  "schema": "health-metrics-v1",
  "timestamp": "$timestamp",
  "agent": "$AGENT_NAME",
  "golden_signals": {
    "latency": $latency,
    "errors": $errors,
    "throughput": $throughput,
    "cpu": $cpu,
    "agents": $agents,
    "bus": $bus
  }
}
EOF
}

# Format output as text
format_text() {
    local timestamp="$1"
    local latency="$2"
    local errors="$3"
    local throughput="$4"
    local cpu="$5"
    local agents="$6"
    local bus="$7"

    cat <<EOF
=== Golden Signals Health Check ===
Timestamp:  $timestamp
Agent:      $AGENT_NAME

Latency:    $latency
Errors:     $errors
Throughput: $throughput
CPU/Memory: $cpu
Agents:     $agents
Team Bus:   $bus

Status: OK
EOF
}

# Main health check function
health_check() {
    local timestamp=$(date -u +'%Y-%m-%dT%H:%M:%SZ')

    log "Starting health check (interval: ${METRICS_INTERVAL}s)"

    # Collect all metrics
    local latency=$(collect_latency_metrics)
    local errors=$(collect_error_metrics)
    local throughput=$(collect_throughput_metrics)
    local cpu=$(collect_cpu_metrics)
    local agents=$(collect_agent_metrics)
    local bus=$(collect_bus_metrics)

    # Format output
    if [[ "$OUTPUT_FORMAT" == "json" ]]; then
        # Convert to JSON objects
        local latency_json="{$(echo "$latency" | tr ',' '\n' | xargs -I {} echo '"{}"' | paste -sd ',' -)}"
        local errors_json="{$(echo "$errors" | tr ',' '\n' | xargs -I {} echo '"{}"' | paste -sd ',' -)}"
        local throughput_json="{$(echo "$throughput" | tr ',' '\n' | xargs -I {} echo '"{}"' | paste -sd ',' -)}"
        local cpu_json="{$(echo "$cpu" | tr ',' '\n' | xargs -I {} echo '"{}"' | paste -sd ',' -)}"
        local agents_json="{$(echo "$agents" | tr ',' '\n' | xargs -I {} echo '"{}"' | paste -sd ',' -)}"
        local bus_json="{$(echo "$bus" | tr ',' '\n' | xargs -I {} echo '"{}"' | paste -sd ',' -)}"

        format_json "$timestamp" "$latency_json" "$errors_json" "$throughput_json" "$cpu_json" "$agents_json" "$bus_json"
    else
        format_text "$timestamp" "$latency" "$errors" "$throughput" "$cpu" "$agents" "$bus"
    fi

    log "Health check complete"
}

# Post metrics to Team Bus
post_to_team_bus() {
    local metrics_json="$1"

    if ! command -v gh &>/dev/null; then
        error "GitHub CLI (gh) not found"
        return 1
    fi

    if ! gh auth status >/dev/null 2>&1; then
        error "Not authenticated with GitHub"
        return 1
    fi

    # Wrap metrics in S²3G envelope
    local timestamp=$(date -u +'%Y-%m-%dT%H:%M:%SZ')
    local envelope=$(cat <<EOF
{
  "schema": "s23g-v2",
  "envelope": {
    "correlation_id": "health-check-$(date -u +'%Y%m%dT%H%M%SZ')-$(uuidgen | tr '[:upper:]' '[:lower:]' | cut -c1-8)",
    "timestamp": "$timestamp",
    "from": "$AGENT_NAME",
    "to": ["Team Bus"],
    "priority": "P2"
  },
  "payload": {
    "type": "HEALTH_METRICS",
    "message": "Golden Signals health check",
    "metrics": $metrics_json
  }
}
EOF
    )

    # Post to Team Bus
    gh issue comment "$BUS_ISSUE" -R "$REPO" --body "$envelope"

    log "Metrics posted to Team Bus"
}

# Continuous monitoring mode
continuous_monitoring() {
    log "Starting continuous health monitoring (interval: ${METRICS_INTERVAL}s)"

    while true; do
        local health_output=$(health_check)

        if [[ "$OUTPUT_FORMAT" == "json" ]]; then
            post_to_team_bus "$(echo "$health_output" | jq -c '.golden_signals')"
        fi

        sleep "$METRICS_INTERVAL"
    done
}

# Main entry point
main() {
    log "Health check initialized"
    log "Agent: $AGENT_NAME"
    log "Bus: GitHub Issue #$BUS_ISSUE ($REPO)"

    if [[ "$DETAILED" == "true" ]]; then
        health_check
        exit 0
    fi

    # Default: run single check
    health_check
}

# Run main
main
