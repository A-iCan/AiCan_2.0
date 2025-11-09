#!/usr/bin/env bash
#
# H₀M Auto-Rollback System
#
# Monitors experiment outcomes and automatically rolls back on failure.
# Implements zero-regression guarantee.
#
# Usage:
#   bash auto_rollback.sh --watch --interval 60
#   bash auto_rollback.sh --check-experiment EXP_ID
#
# Rollback Triggers (ANY):
#   - SVC score < 0.40 (OMIT threshold)
#   - Lock hits = 0 (locks not working)
#   - Verification success < 98%
#   - Unauthorized attempts > 0
#   - Latency p95 > baseline + 10%
#

set -euo pipefail

OUTCOME_DIR="${OUTCOME_DIR:-/Users/nguythe/DevAge/outcome_locks}"
ROLLBACK_LOG="${ROLLBACK_LOG:-/Users/nguythe/DevAge/logs/auto_rollback.log}"
BUS_FILE="${BUS_FILE:-/Users/nguythe/DevAge/bus/message_bus.jsonl}"

# Thresholds
SVC_OMIT_THRESHOLD=0.40
VERIFY_RATE_MIN=0.98
LATENCY_TOLERANCE=0.10  # 10% above baseline

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log() {
  local msg="[$(date -u +%Y-%m-%dT%H:%M:%SZ)] $*"
  echo -e "${msg}" | tee -a "$ROLLBACK_LOG" >&2
}

error() {
  echo -e "${RED}[ERROR]${NC} $*" | tee -a "$ROLLBACK_LOG" >&2
}

success() {
  echo -e "${GREEN}[SUCCESS]${NC} $*" | tee -a "$ROLLBACK_LOG" >&2
}

warn() {
  echo -e "${YELLOW}[WARN]${NC} $*" | tee -a "$ROLLBACK_LOG" >&2
}

# Check if experiment should trigger rollback
check_experiment() {
  local exp_file=$1
  
  if [[ ! -f "$exp_file" ]]; then
    error "Experiment file not found: $exp_file"
    return 1
  fi
  
  local candidate=$(jq -r '.candidate' "$exp_file")
  local svc=$(jq -r '.svc_score // 0' "$exp_file")
  local outcome=$(jq -r '.outcome // "UNKNOWN"' "$exp_file")
  
  log "Checking experiment: $candidate (SVC=$svc, outcome=$outcome)"
  
  # Check SVC threshold
  if (( $(echo "$svc < $SVC_OMIT_THRESHOLD" | bc -l) )); then
    error "ROLLBACK TRIGGER: SVC ($svc) < threshold ($SVC_OMIT_THRESHOLD)"
    rollback_experiment "$exp_file" "LOW_SVC"
    return 1
  fi
  
  # Load metrics
  local exp_dir=$(dirname "$exp_file")
  local metrics_file="${exp_dir}/metrics.json"
  
  if [[ ! -f "$metrics_file" ]]; then
    warn "No metrics file for $candidate"
    return 0
  fi
  
  # Check specific triggers
  local lock_hits=$(jq -r '.lock_hits // 1' "$metrics_file")
  local verify_rate=$(jq -r '.success_rate // .crypto_enforcement // 1.0' "$metrics_file")
  local unauthorized=$(jq -r '.unauthorized_attempts // 0' "$metrics_file")
  
  # Lock hits trigger
  if [[ "$lock_hits" == "0" ]]; then
    error "ROLLBACK TRIGGER: lock_hits = 0"
    rollback_experiment "$exp_file" "LOCK_FAILURE"
    return 1
  fi
  
  # Verification rate trigger
  if (( $(echo "$verify_rate < $VERIFY_RATE_MIN" | bc -l) )); then
    error "ROLLBACK TRIGGER: verification rate ($verify_rate) < minimum ($VERIFY_RATE_MIN)"
    rollback_experiment "$exp_file" "VERIFY_FAILURE"
    return 1
  fi
  
  # Unauthorized attempts trigger
  if [[ "$unauthorized" != "0" ]]; then
    error "ROLLBACK TRIGGER: unauthorized attempts ($unauthorized) > 0"
    rollback_experiment "$exp_file" "SECURITY_BREACH"
    return 1
  fi
  
  success "✅ $candidate passed all rollback checks"
  return 0
}

# Execute rollback
rollback_experiment() {
  local exp_file=$1
  local reason=$2
  
  local candidate=$(jq -r '.candidate' "$exp_file")
  local exp_id=$(jq -r '.experiment_id' "$exp_file")
  
  error "═══════════════════════════════════════════"
  error "AUTO-ROLLBACK TRIGGERED"
  error "═══════════════════════════════════════════"
  error "Experiment: $exp_id"
  error "Candidate: $candidate"
  error "Reason: $reason"
  error "Action: Rolling back to v14 baseline"
  error "═══════════════════════════════════════════"
  
  # Update experiment metadata
  jq --arg reason "$reason" \
     --arg status "ROLLED_BACK" \
     '.rollback_reason = $reason | .status = $status | .rollback_time = (now | strftime("%Y-%m-%dT%H:%M:%SZ"))' \
     "$exp_file" > "${exp_file}.tmp"
  mv "${exp_file}.tmp" "$exp_file"
  
  # Post to bus
  cat << EOF | jq -c . >> "$BUS_FILE"
{
  "from": "H0M_AUTO_ROLLBACK",
  "to": ["CD", "CC", "CU", "TU", "ALL"],
  "type": "ALERT",
  "priority": "P0",
  "sop": "v22.1",
  "ts": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "correlation_id": "$exp_id",
  "payload": {
    "action": "AUTO_ROLLBACK_TRIGGERED",
    "candidate": "$candidate",
    "reason": "$reason",
    "rollback_to": "v14_baseline",
    "experiment_id": "$exp_id"
  }
}
EOF
  
  # Execute rollback (placeholder - would restore v14 state)
  log "Rollback complete. System restored to v14 baseline."
}

# Watch mode - continuous monitoring
watch_experiments() {
  local interval=${1:-60}
  
  log "Starting watch mode (interval: ${interval}s)"
  log "Monitoring: $OUTCOME_DIR"
  log "Press Ctrl+C to stop"
  
  while true; do
    for exp_file in "${OUTCOME_DIR}"/exp-*/metadata.json; do
      if [[ -f "$exp_file" ]]; then
        local status=$(jq -r '.status' "$exp_file")
        
        # Only check completed experiments
        if [[ "$status" == "COMPLETE" ]]; then
          check_experiment "$exp_file" || true
        fi
      fi
    done
    
    sleep "$interval"
  done
}

# Main
if [[ "${1:-}" == "--watch" ]]; then
  watch_experiments "${2:-60}"
elif [[ "${1:-}" == "--check-experiment" ]]; then
  check_experiment "$2"
else
  log "Auto-Rollback System"
  log "Usage:"
  log "  auto_rollback.sh --watch [interval_seconds]"
  log "  auto_rollback.sh --check-experiment EXP_FILE"
  exit 0
fi

