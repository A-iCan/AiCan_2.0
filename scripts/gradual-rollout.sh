#!/bin/bash
# Gradual Traffic Rollout with Automated Validation
# Implements industry-standard progressive delivery
# Based on: Google Cloud Run, AWS Linear Deployment, Meta Canary

set -euo pipefail

# Configuration
SERVICE_NAME="${1:-aican-api}"
NEW_REVISION="${2:-}"
REGION="${3:-us-central1}"
PROJECT_ID="${4:-${GCP_PROJECT_ID:-}}"

# Rollout stages (industry standard: 10% → 25% → 50% → 100%)
STAGES=(10 25 50 100)
VALIDATION_WAIT=300  # 5 minutes per stage
QUICK_CHECK_WAIT=60  # 1 minute initial stabilization

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $*"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $*"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $*" >&2
}

log_stage() {
    echo -e "${BLUE}[STAGE]${NC} $*"
}

# Validate inputs
if [ -z "$NEW_REVISION" ]; then
    log_error "New revision name is required"
    log_error "Usage: $0 <service-name> <new-revision> [region] [project-id]"
    exit 1
fi

log_info "============================================="
log_info "Gradual Traffic Rollout"
log_info "============================================="
log_info "Service: $SERVICE_NAME"
log_info "New Revision: $NEW_REVISION"
log_info "Region: $REGION"
log_info "Stages: ${STAGES[*]}%"
log_info "Validation Wait: ${VALIDATION_WAIT}s per stage"
log_info "============================================="

# Function to get current stable revision
get_stable_revision() {
    if command -v gcloud &> /dev/null && [ -n "$PROJECT_ID" ]; then
        # Get revision with 100% traffic (current stable)
        local stable=$(gcloud run services describe "$SERVICE_NAME" \
            --region="$REGION" \
            --project="$PROJECT_ID" \
            --format='value(status.traffic[0].revisionName)' 2>/dev/null || echo "")

        if [ -n "$stable" ]; then
            echo "$stable"
        else
            log_warn "Could not determine stable revision, using 'LATEST'"
            echo "LATEST"
        fi
    else
        log_warn "gcloud not available, using 'LATEST' as stable revision"
        echo "LATEST"
    fi
}

# Function to split traffic
split_traffic() {
    local new_rev=$1
    local new_percentage=$2
    local stable_rev=$3
    local stable_percentage=$((100 - new_percentage))

    log_info "Splitting traffic: $new_rev=$new_percentage%, $stable_rev=$stable_percentage%"

    if command -v gcloud &> /dev/null && [ -n "$PROJECT_ID" ]; then
        if gcloud run services update-traffic "$SERVICE_NAME" \
            --to-revisions="$new_rev=$new_percentage,$stable_rev=$stable_percentage" \
            --region="$REGION" \
            --project="$PROJECT_ID" 2>&1 | tee traffic_update.log; then
            log_info "✅ Traffic split updated successfully"
            return 0
        else
            log_error "❌ Failed to update traffic split"
            cat traffic_update.log >&2
            return 1
        fi
    else
        log_warn "gcloud not available, simulating traffic split"
        log_info "Would split: $new_rev=$new_percentage%, $stable_rev=$stable_percentage%"
        return 0
    fi
}

# Function to validate stage
validate_stage() {
    local percentage=$1
    local revision=$2

    log_info "Validating $percentage% traffic to $revision..."
    log_info "Observation period: ${VALIDATION_WAIT}s"

    # Quick health check first
    log_info "Performing quick health check..."
    sleep "$QUICK_CHECK_WAIT"

    if ./scripts/validate-deployment.sh "$revision" "$SERVICE_NAME" "$REGION" "$PROJECT_ID"; then
        log_info "✅ Quick health check passed"
    else
        log_error "❌ Quick health check failed"
        return 1
    fi

    # Extended validation if not 100%
    if [ "$percentage" -lt 100 ]; then
        log_info "Extended validation for ${VALIDATION_WAIT}s..."
        local end_time=$(($(date +%s) + VALIDATION_WAIT))
        local check_count=0

        while [ $(date +%s) -lt $end_time ]; do
            check_count=$((check_count + 1))
            local remaining=$((end_time - $(date +%s)))

            log_info "Validation check $check_count (${remaining}s remaining)..."

            # Run validation
            if ! ./scripts/validate-deployment.sh "$revision" "$SERVICE_NAME" "$REGION" "$PROJECT_ID" 2>&1 | tee "validation_${percentage}_${check_count}.log"; then
                log_error "Validation failed during extended monitoring"
                return 1
            fi

            # Sleep between checks (every 60s)
            if [ $remaining -gt 60 ]; then
                sleep 60
            else
                sleep "$remaining"
                break
            fi
        done
    fi

    log_info "✅ Stage validation passed: $percentage%"
    return 0
}

# Function to rollback
rollback() {
    local stable_rev=$1
    local failed_stage=$2

    log_error "============================================="
    log_error "ROLLBACK INITIATED"
    log_error "Failed at: $failed_stage% traffic"
    log_error "Reverting to stable revision: $stable_rev"
    log_error "============================================="

    if command -v gcloud &> /dev/null && [ -n "$PROJECT_ID" ]; then
        if gcloud run services update-traffic "$SERVICE_NAME" \
            --to-revisions="$stable_rev=100" \
            --region="$REGION" \
            --project="$PROJECT_ID"; then
            log_info "✅ Rollback completed successfully"
            log_info "All traffic restored to $stable_rev"
        else
            log_error "❌ CRITICAL: Rollback failed!"
            log_error "Manual intervention required"
            exit 2
        fi
    else
        log_info "Would rollback to: $stable_rev=100%"
    fi

    exit 1
}

# Main rollout function
perform_gradual_rollout() {
    # Get stable revision
    local stable_revision=$(get_stable_revision)
    log_info "Current stable revision: $stable_revision"

    # If new revision is same as stable, skip rollout
    if [ "$NEW_REVISION" = "$stable_revision" ]; then
        log_warn "New revision is same as stable revision, skipping rollout"
        exit 0
    fi

    # Iterate through rollout stages
    for percentage in "${STAGES[@]}"; do
        log_stage "============================================="
        log_stage "STAGE: ${percentage}% Traffic Rollout"
        log_stage "============================================="

        # Split traffic
        if ! split_traffic "$NEW_REVISION" "$percentage" "$stable_revision"; then
            log_error "Failed to split traffic at $percentage%"
            rollback "$stable_revision" "$percentage"
        fi

        # Validate stage
        if ! validate_stage "$percentage" "$NEW_REVISION"; then
            log_error "Validation failed at $percentage% traffic"
            rollback "$stable_revision" "$percentage"
        fi

        # If this is 100%, we're done
        if [ "$percentage" -eq 100 ]; then
            log_info "============================================="
            log_info "✅ GRADUAL ROLLOUT COMPLETED SUCCESSFULLY"
            log_info "============================================="
            log_info "New revision: $NEW_REVISION"
            log_info "Traffic: 100%"
            log_info "All stages validated successfully"
            log_info "============================================="
            return 0
        fi

        log_stage "✅ Stage ${percentage}% completed successfully"
        log_stage "Proceeding to next stage..."
    done
}

# Execute rollout
if perform_gradual_rollout; then
    log_info "Gradual rollout successful!"
    exit 0
else
    log_error "Gradual rollout failed!"
    exit 1
fi
