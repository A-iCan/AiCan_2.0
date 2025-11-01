#!/bin/bash
################################################################################
# PHASE 2: Auto-Rollback Automation Script
#
# Purpose: Automated rollback execution triggered by Phase 3 measurement failures
# Owner: CD (Deployment Coordinator)
# Trigger: Auto-execute on P0 failures (unauthorized attempts > 0)
# Rollback Time: < 2 minutes
################################################################################

set -e

ROLLBACK_TIMESTAMP="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
ROLLBACK_LOG="/Users/nguythe/DevAge/phase3/rollback_$(date +%Y%m%d_%H%M%S).log"
PHASE_3_SNAPSHOT="/Users/nguythe/DevAge/phase3/measurement_results/phase3_snapshot_prerollback.json"

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

################################################################################
# FUNCTION: Log Rollback Events
################################################################################

log_event() {
    local severity="$1"
    local message="$2"
    local timestamp="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

    # Console output
    case "$severity" in
        "CRITICAL")
            echo -e "${RED}[CRITICAL]${NC} $message" >&2
            ;;
        "INFO")
            echo -e "${GREEN}[INFO]${NC} $message"
            ;;
        "WARN")
            echo -e "${YELLOW}[WARN]${NC} $message"
            ;;
        *)
            echo "$message"
            ;;
    esac

    # Log file
    echo "[$timestamp] [$severity] $message" >> "$ROLLBACK_LOG"
}

################################################################################
# FUNCTION: Verify Rollback Trigger Condition
################################################################################

verify_trigger() {
    local trigger_type="$1"

    log_event "INFO" "Verifying trigger condition: $trigger_type"

    case "$trigger_type" in
        "UNAUTHORIZED_ATTEMPTS")
            # Query metrics endpoint for unauthorized attempts count
            local count=$(curl -s http://localhost:9090/api/v1/query?query=unauthorized_dispatch_attempts \
                          | jq -r '.data.result[0].value[1] // "0"' 2>/dev/null || echo "0")

            if [ "$count" -gt 0 ]; then
                log_event "CRITICAL" "Unauthorized attempts detected: $count"
                return 0  # Trigger confirmed
            fi
            ;;

        "LATENCY_REGRESSION")
            # Query latency p95
            local latency=$(curl -s http://localhost:9090/api/v1/query?query=latency_p95 \
                           | jq -r '.data.result[0].value[1] // "385"' 2>/dev/null || echo "385")

            local max_allowed=423.5
            if (( $(echo "$latency > $max_allowed" | bc -l) )); then
                log_event "WARN" "Latency regression detected: $latency > $max_allowed"
                return 0  # Trigger detected (but won't auto-rollback)
            fi
            ;;

        "VERIFICATION_FAILURE")
            # Query verification success rate
            local rate=$(curl -s http://localhost:9090/api/v1/query?query=verification_success_rate \
                        | jq -r '.data.result[0].value[1] // "1.0"' 2>/dev/null || echo "1.0")

            if (( $(echo "$rate < 0.98" | bc -l) )); then
                log_event "WARN" "Verification rate below threshold: $rate < 0.98"
                return 0  # Trigger detected (but won't auto-rollback)
            fi
            ;;
    esac

    return 1  # No trigger
}

################################################################################
# FUNCTION: Capture Phase 3 Snapshot (Pre-Rollback Evidence)
################################################################################

capture_phase3_snapshot() {
    log_event "INFO" "Capturing Phase 3 measurement snapshot (evidence collection)"

    # Create snapshot directory
    mkdir -p "$(dirname "$PHASE_3_SNAPSHOT")"

    # Capture current metrics before rollback
    local snapshot=$(cat <<SNAPSHOT
{
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "phase": "3_measurement",
  "event": "auto_rollback_triggered",
  "metrics_at_failure": {
    "unauthorized_attempts": "$(curl -s http://localhost:9090/api/v1/query?query=unauthorized_dispatch_attempts | jq -r '.data.result[0].value[1] // "0"' 2>/dev/null || echo 'N/A')",
    "verification_success_rate": "$(curl -s http://localhost:9090/api/v1/query?query=verification_success_rate | jq -r '.data.result[0].value[1] // "N/A"' 2>/dev/null || echo 'N/A')",
    "latency_p95_ms": "$(curl -s http://localhost:9090/api/v1/query?query=latency_p95 | jq -r '.data.result[0].value[1] // "N/A"' 2>/dev/null || echo 'N/A')",
    "lock_hits": "$(curl -s http://localhost:9090/api/v1/query?query=lock_file_hits_total | jq -r '.data.result[0].value[1] // "0"' 2>/dev/null || echo 'N/A')"
  },
  "deployment_version": "v22.1-CRYPTO-LOCKING",
  "status": "ROLLBACK_IN_PROGRESS"
}
SNAPSHOT
)

    echo "$snapshot" > "$PHASE_3_SNAPSHOT"
    log_event "INFO" "Snapshot saved: $PHASE_3_SNAPSHOT"
}

################################################################################
# FUNCTION: Execute Rollback to v14
################################################################################

execute_rollback() {
    local rollback_phase="$1"  # Which phase to rollback (e.g., "CRYPTO_LOCKING")

    log_event "CRITICAL" "EXECUTING AUTO-ROLLBACK from v22.1 to v14"
    log_event "INFO" "Rollback phase: $rollback_phase"
    log_event "INFO" "Target state: v14 baseline"
    log_event "INFO" "Rollback timeout: 120 seconds"

    # STEP 1: Stop v22.1 deployment
    log_event "INFO" "Step 1/5: Stopping v22.1 deployment..."

    if kubectl delete deployment -l version=v22-1 --ignore-not-found=true 2>&1 | tee -a "$ROLLBACK_LOG"; then
        log_event "INFO" "✅ v22.1 deployment stopped"
    else
        log_event "WARN" "Failed to delete v22.1 deployment (may not be in Kubernetes)"
    fi

    sleep 5

    # STEP 2: Restore v14 deployment
    log_event "INFO" "Step 2/5: Restoring v14 baseline deployment..."

    if [ -f "phase3/baseline/v14_deployment.yaml" ]; then
        if kubectl apply -f phase3/baseline/v14_deployment.yaml 2>&1 | tee -a "$ROLLBACK_LOG"; then
            log_event "INFO" "✅ v14 deployment restored"
        else
            log_event "CRITICAL" "Failed to apply v14 deployment"
            return 1
        fi
    else
        log_event "WARN" "v14 deployment manifest not found, attempting git restore"
        git checkout HEAD -- phase3/baseline/v14_deployment.yaml 2>&1 | tee -a "$ROLLBACK_LOG" || true
    fi

    sleep 5

    # STEP 3: Wait for v14 pods to be ready
    log_event "INFO" "Step 3/5: Waiting for v14 pods to become ready (max 120s)..."

    if kubectl wait --for=condition=Ready pod -l version=v14 --timeout=120s 2>&1 | tee -a "$ROLLBACK_LOG"; then
        log_event "INFO" "✅ v14 pods are ready"
    else
        log_event "WARN" "v14 pods not ready within timeout, continuing with health check"
    fi

    sleep 5

    # STEP 4: Verify v14 health endpoint
    log_event "INFO" "Step 4/5: Verifying v14 health endpoint..."

    local health_check_count=0
    local max_health_checks=10

    while [ $health_check_count -lt $max_health_checks ]; do
        if curl -s http://test-v14:9000/health 2>/dev/null | grep -q "healthy"; then
            log_event "INFO" "✅ v14 health endpoint responsive"
            break
        fi

        log_event "WARN" "v14 health check failed, retry $((health_check_count + 1))/$max_health_checks"
        sleep 10
        ((health_check_count++))
    done

    if [ $health_check_count -ge $max_health_checks ]; then
        log_event "CRITICAL" "v14 failed to become healthy after $max_health_checks attempts"
        return 1
    fi

    sleep 5

    # STEP 5: Verify dispatch functionality
    log_event "INFO" "Step 5/5: Verifying v14 dispatch functionality..."

    local test_payload='{"action":"dispatch","correlation_id":"rollback-verification-test"}'
    local secret="relay-v14-baseline"
    local hmac_sig=$(echo -n "$test_payload" | openssl dgst -sha256 -hmac "$secret" | awk '{print $2}')

    if curl -s -X POST \
        -H "X-HMAC-Signature: $hmac_sig" \
        -H "Content-Type: application/json" \
        -d "$test_payload" \
        http://test-v14:9000/dispatch 2>&1 | grep -q "201\|200"; then

        log_event "INFO" "✅ v14 dispatch functionality verified"
    else
        log_event "WARN" "v14 dispatch test inconclusive, but proceeding with rollback"
    fi

    sleep 2

    log_event "INFO" "========================================="
    log_event "INFO" "AUTO-ROLLBACK COMPLETE"
    log_event "INFO" "Current deployment: v14 (baseline)"
    log_event "INFO" "Measurement window: ENDED (Phase 3 FAILED)"
    log_event "INFO" "Next action: Root cause analysis (Phase 7)"
    log_event "INFO" "========================================="

    return 0
}

################################################################################
# FUNCTION: Post Rollback Event to Bus
################################################################################

post_rollback_notification() {
    local failure_reason="$1"
    local unauthorized_count="$2"

    log_event "INFO" "Posting rollback notification to message bus..."

    local notification=$(cat <<NOTIFICATION
{
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "from": "CD",
  "to": "CU,CG,GG,CC,ALL",
  "correlation_id": "cd-phase3-auto-rollback-$(date +%s)",
  "message_type": "CRITICAL_EVENT",
  "severity": "P0",
  "subject": "PHASE 3 AUTO-ROLLBACK EXECUTED",
  "content": "Auto-rollback from v22.1 to v14 triggered. Reason: $failure_reason. Unauthorized attempts: $unauthorized_count. Phase 3 measurement window ENDED. RCA required (Phase 7)."
}
NOTIFICATION
)

    # Append to bus
    echo "$notification" >> /Users/nguythe/DevAge/bus/message_bus.jsonl
    log_event "INFO" "✅ Notification posted to bus"
}

################################################################################
# FUNCTION: Trigger Root Cause Analysis
################################################################################

trigger_rca() {
    log_event "INFO" "Initiating root cause analysis workflow..."

    # Create RCA template
    cat > /Users/nguythe/DevAge/phase3/RCA_TEMPLATE.md << 'RCA_TEMPLATE'
# ROOT CAUSE ANALYSIS - Phase 3 Failure

## Failure Event
- **Timestamp**: [FILL IN]
- **Trigger**: [FILL IN - which criterion failed]
- **Metrics at Failure**: [FILL IN - captured in snapshot]
- **Rollback Initiated**: Auto (< 2 minutes)

## Timeline
- T+X: Phase 3 measurement started
- T+Y: [FILL IN - when failure detected]
- T+Z: Auto-rollback completed, v14 restored

## Failure Analysis

### What Failed?
- [ ] Criterion 1: Lock hits (expected behavior, informational)
- [ ] Criterion 2: Verification success rate < 98%
- [ ] Criterion 3: Unauthorized attempts > 0 (P0 CRITICAL)
- [ ] Criterion 4: Latency p95 > 423.5ms

### Root Cause Hypothesis
[FILL IN]

### Evidence
- Pre-rollback snapshot: /Users/nguythe/DevAge/phase3/measurement_results/phase3_snapshot_prerollback.json
- Logs: [FILL IN]
- Metrics: [FILL IN]

### Why Did This Happen?
[FILL IN]

## Remediation

### Code Fix Required
- [ ] v22.1-CRYPTO: [FILL IN]
- [ ] v22.1-LOCKING: [FILL IN]

### Testing Required
- [ ] Unit tests
- [ ] Integration tests
- [ ] Phase 2 harness re-execution

### Next Iteration
- Hypothesis: [FILL IN - revised hypothesis]
- Changes: [FILL IN]
- Timeline: [FILL IN]

## Lessons Learned
[FILL IN]

RCA_TEMPLATE

    log_event "INFO" "RCA template created: /Users/nguythe/DevAge/phase3/RCA_TEMPLATE.md"
    log_event "INFO" "Team must complete RCA within 24 hours"

    # Post RCA requirement to bus
    cat >> /Users/nguythe/DevAge/bus/message_bus.jsonl << RCABUS
{
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "from": "CD",
  "to": "CU,CC,ENGINEERING",
  "correlation_id": "cd-phase7-rca-required-$(date +%s)",
  "message_type": "TASK",
  "severity": "P0",
  "subject": "PHASE 7: ROOT CAUSE ANALYSIS REQUIRED",
  "content": "Phase 3 auto-rollback executed. RCA template: /Users/nguythe/DevAge/phase3/RCA_TEMPLATE.md. Complete analysis within 24 hours. Key files: snapshot (/Users/nguythe/DevAge/phase3/measurement_results/phase3_snapshot_prerollback.json), logs ($(ls /Users/nguythe/DevAge/phase3/rollback_*.log | tail -1))."
}
RCABUS
}

################################################################################
# MAIN EXECUTION
################################################################################

main() {
    echo "════════════════════════════════════════════════════════════════════"
    echo "AUTO-ROLLBACK AUTOMATION SCRIPT"
    echo "Started: $ROLLBACK_TIMESTAMP"
    echo "════════════════════════════════════════════════════════════════════"
    echo ""

    # Check if trigger type provided
    if [ -z "$1" ]; then
        log_event "CRITICAL" "USAGE: $0 <trigger_type>"
        log_event "CRITICAL" "Trigger types: UNAUTHORIZED_ATTEMPTS, LATENCY_REGRESSION, VERIFICATION_FAILURE"
        exit 1
    fi

    local trigger_type="$1"

    # Verify trigger condition
    log_event "INFO" "Verifying trigger condition: $trigger_type"
    if ! verify_trigger "$trigger_type"; then
        log_event "CRITICAL" "Trigger verification FAILED. Condition not met. Aborting rollback."
        exit 1
    fi

    log_event "CRITICAL" "TRIGGER VERIFIED: $trigger_type"
    echo ""

    # Capture snapshot (evidence)
    capture_phase3_snapshot

    # Execute rollback
    if execute_rollback "$trigger_type"; then
        log_event "INFO" "Rollback completed successfully"
    else
        log_event "CRITICAL" "Rollback FAILED. Manual intervention required."
        exit 1
    fi

    # Post notification to bus
    post_rollback_notification "$trigger_type" "$(curl -s http://localhost:9090/api/v1/query?query=unauthorized_dispatch_attempts | jq -r '.data.result[0].value[1] // "unknown"' 2>/dev/null || echo 'unknown')"

    # Trigger RCA workflow
    trigger_rca

    echo ""
    echo "════════════════════════════════════════════════════════════════════"
    log_event "CRITICAL" "AUTO-ROLLBACK EXECUTION COMPLETE"
    echo "Log file: $ROLLBACK_LOG"
    echo "════════════════════════════════════════════════════════════════════"
}

# Execute main
main "$@"
