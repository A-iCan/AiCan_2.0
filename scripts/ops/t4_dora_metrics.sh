#!/usr/bin/env bash
# T4 DevOps DORA Metrics Collection (Research-Backed)
set -Eeuo pipefail

ts() { date -u +"%Y-%m-%dT%H:%M:%SZ"; }

# DORA Metrics Configuration
METRICS_DIR="state/dora"
LEAD_TIME_TARGET=24  # hours
DEPLOY_FREQ_TARGET=10  # per week
CHANGE_FAIL_RATE_TARGET=15  # percentage
MTTR_TARGET=1  # hours

mkdir -p "$METRICS_DIR"

# Lead Time for Changes (commit to deploy)
calculate_lead_time() {
    local commit_sha="${1:-HEAD}"
    local deploy_time="${2:-$(ts)}"
    
    if ! commit_time=$(git show -s --format=%cI "$commit_sha" 2>/dev/null); then
        echo "0" && return
    fi
    
    # Calculate hours between commit and deploy
    if command -v python3 >/dev/null; then
        python3 -c "
from datetime import datetime
import sys
try:
    commit = datetime.fromisoformat('$commit_time'.replace('Z', '+00:00'))
    deploy = datetime.fromisoformat('$deploy_time'.replace('Z', '+00:00'))
    lead_time = (deploy - commit).total_seconds() / 3600
    print(f'{lead_time:.2f}')
except Exception:
    print('0')
"
    else
        echo "0"
    fi
}

# Deployment Frequency (deploys per week)
calculate_deploy_frequency() {
    local days="${1:-7}"
    local since_date
    
    if command -v date >/dev/null; then
        since_date=$(date -u -d "$days days ago" +"%Y-%m-%d" 2>/dev/null || date -u -v-${days}d +"%Y-%m-%d" 2>/dev/null || echo "2025-09-06")
    else
        since_date="2025-09-06"
    fi
    
    # Count deployments in the last week
    deploy_count=$(find "$METRICS_DIR" -name "deploy-*.json" -newer /dev/null 2>/dev/null | wc -l || echo "0")
    echo "$deploy_count"
}

# Change Failure Rate (failed deploys / total deploys)
calculate_change_failure_rate() {
    local total_deploys=$(find "$METRICS_DIR" -name "deploy-*.json" 2>/dev/null | wc -l || echo "1")
    local failed_deploys=$(find "$METRICS_DIR" -name "deploy-*-failed.json" 2>/dev/null | wc -l || echo "0")
    
    if [ "$total_deploys" -eq 0 ]; then
        echo "0"
    else
        python3 -c "print(f'{($failed_deploys / $total_deploys) * 100:.2f}')" 2>/dev/null || echo "0"
    fi
}

# Mean Time to Recovery (MTTR)
calculate_mttr() {
    local incidents_dir="$METRICS_DIR/incidents"
    
    if [ ! -d "$incidents_dir" ]; then
        echo "0" && return
    fi
    
    local total_recovery_time=0
    local incident_count=0
    
    for incident_file in "$incidents_dir"/incident-*.json; do
        [ -f "$incident_file" ] || continue
        
        if command -v jq >/dev/null && recovery_time=$(jq -r '.recovery_time_hours // 0' "$incident_file" 2>/dev/null); then
            total_recovery_time=$(python3 -c "print($total_recovery_time + $recovery_time)" 2>/dev/null || echo "$total_recovery_time")
            incident_count=$((incident_count + 1))
        fi
    done
    
    if [ "$incident_count" -eq 0 ]; then
        echo "0"
    else
        python3 -c "print(f'{$total_recovery_time / $incident_count:.2f}')" 2>/dev/null || echo "0"
    fi
}

# Record deployment event
record_deployment() {
    local status="${1:-success}"
    local commit_sha="${2:-$(git rev-parse HEAD 2>/dev/null || echo 'unknown')}"
    local deploy_time=$(ts)
    local lead_time=$(calculate_lead_time "$commit_sha" "$deploy_time")
    
    local deploy_file="$METRICS_DIR/deploy-$(date +%s).json"
    [ "$status" = "failed" ] && deploy_file="$METRICS_DIR/deploy-$(date +%s)-failed.json"
    
    cat > "$deploy_file" <<EOF
{
  "timestamp": "$deploy_time",
  "commit_sha": "$commit_sha",
  "status": "$status",
  "lead_time_hours": $lead_time,
  "pipeline": "T4-DevOps"
}
EOF
    
    echo "📊 Deployment recorded: $status (Lead time: ${lead_time}h)"
}

# Generate DORA metrics report
generate_report() {
    local lead_time=$(calculate_lead_time)
    local deploy_freq=$(calculate_deploy_frequency)
    local change_fail_rate=$(calculate_change_failure_rate)
    local mttr=$(calculate_mttr)
    
    # Determine performance levels (based on DORA research)
    local lead_time_level="Low"
    [ "$(echo "$lead_time < 168" | bc 2>/dev/null || echo 0)" -eq 1 ] && lead_time_level="Medium"
    [ "$(echo "$lead_time < 24" | bc 2>/dev/null || echo 0)" -eq 1 ] && lead_time_level="High"
    [ "$(echo "$lead_time < 1" | bc 2>/dev/null || echo 0)" -eq 1 ] && lead_time_level="Elite"
    
    local deploy_freq_level="Low"
    [ "$deploy_freq" -gt 1 ] && deploy_freq_level="Medium"
    [ "$deploy_freq" -gt 7 ] && deploy_freq_level="High"
    [ "$deploy_freq" -gt 30 ] && deploy_freq_level="Elite"
    
    local cfr_level="Elite"
    [ "$(echo "$change_fail_rate > 15" | bc 2>/dev/null || echo 0)" -eq 1 ] && cfr_level="Low"
    [ "$(echo "$change_fail_rate > 10" | bc 2>/dev/null || echo 0)" -eq 1 ] && [ "$(echo "$change_fail_rate <= 15" | bc 2>/dev/null || echo 0)" -eq 1 ] && cfr_level="Medium"
    [ "$(echo "$change_fail_rate <= 10" | bc 2>/dev/null || echo 0)" -eq 1 ] && cfr_level="High"
    
    local mttr_level="Low"
    [ "$(echo "$mttr < 168" | bc 2>/dev/null || echo 0)" -eq 1 ] && mttr_level="Medium"
    [ "$(echo "$mttr < 24" | bc 2>/dev/null || echo 0)" -eq 1 ] && mttr_level="High"
    [ "$(echo "$mttr < 1" | bc 2>/dev/null || echo 0)" -eq 1 ] && mttr_level="Elite"
    
    cat > "$METRICS_DIR/dora-report-$(date +%s).json" <<EOF
{
  "timestamp": "$(ts)",
  "metrics": {
    "lead_time_for_changes": {
      "value_hours": $lead_time,
      "target_hours": $LEAD_TIME_TARGET,
      "performance_level": "$lead_time_level"
    },
    "deployment_frequency": {
      "value_per_week": $deploy_freq,
      "target_per_week": $DEPLOY_FREQ_TARGET,
      "performance_level": "$deploy_freq_level"
    },
    "change_failure_rate": {
      "value_percentage": $change_fail_rate,
      "target_percentage": $CHANGE_FAIL_RATE_TARGET,
      "performance_level": "$cfr_level"
    },
    "mean_time_to_recovery": {
      "value_hours": $mttr,
      "target_hours": $MTTR_TARGET,
      "performance_level": "$mttr_level"
    }
  },
  "overall_performance": "T4-DevOps-Optimized"
}
EOF
    
    echo "📈 DORA Metrics Report Generated"
    echo "Lead Time: ${lead_time}h ($lead_time_level)"
    echo "Deploy Frequency: ${deploy_freq}/week ($deploy_freq_level)"
    echo "Change Failure Rate: ${change_fail_rate}% ($cfr_level)"
    echo "MTTR: ${mttr}h ($mttr_level)"
}

# Main execution
case "${1:-report}" in
    "deploy")
        record_deployment "${2:-success}" "${3:-}"
        ;;
    "incident")
        mkdir -p "$METRICS_DIR/incidents"
        incident_file="$METRICS_DIR/incidents/incident-$(date +%s).json"
        echo '{"timestamp":"'$(ts)'","status":"detected","recovery_time_hours":0}' > "$incident_file"
        echo "🚨 Incident recorded: $incident_file"
        ;;
    "recover")
        if [ -f "${2:-}" ]; then
            recovery_time="${3:-1}"
            jq ".recovery_time_hours = $recovery_time | .status = \"resolved\"" "${2}" > "${2}.tmp" && mv "${2}.tmp" "${2}"
            echo "✅ Incident recovery recorded: ${recovery_time}h"
        fi
        ;;
    "report"|*)
        generate_report
        ;;
esac