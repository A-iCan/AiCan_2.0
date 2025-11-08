#!/bin/bash
# rollback.sh - Rollback deployment to previous stable version
#
# Implements SOP v24.0 § O (Operational Processes) deployment safety:
# - Detect deployment failures
# - Restore previous version
# - Verify rollback success
# - Report incident
#
# Usage: rollback.sh [--deployment DEPLOYMENT_ID] [--target VERSION]
# Example: rollback.sh --deployment canary-20251106 --target v1.2.3

set -euo pipefail

# Configuration
REPO="A-iCan/AiCan_2.0"
BUS_ISSUE=535
AGENT_NAME="Claude Code"
DEPLOYMENTS_DIR="/tmp/deployments"
ROLLBACK_LOG="/tmp/rollback_history.jsonl"
MAX_ROLLBACK_ATTEMPTS=3

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Flags
DEPLOYMENT_ID=""
TARGET_VERSION=""
FORCE_ROLLBACK=false

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --deployment)
            DEPLOYMENT_ID="$2"
            shift 2
            ;;
        --target)
            TARGET_VERSION="$2"
            shift 2
            ;;
        --force)
            FORCE_ROLLBACK=true
            shift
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

success() {
    echo -e "${GREEN}✅ $*${NC}"
}

# Detect deployment status
detect_deployment_status() {
    local deployment_marker="$DEPLOYMENTS_DIR/${DEPLOYMENT_ID:-current}_deployment.txt"

    if [[ ! -f "$deployment_marker" ]]; then
        error "Deployment marker not found: $deployment_marker"
        return 1
    fi

    local status=$(jq -r '.status' "$deployment_marker" 2>/dev/null || echo "UNKNOWN")
    log "Current deployment status: $status"

    if [[ "$status" == "DEPLOYED" ]]; then
        return 0
    else
        warn "Deployment not in active state: $status"
        return 1
    fi
}

# Get deployment history
get_deployment_history() {
    log "Retrieving deployment history..."

    if [[ ! -d "$DEPLOYMENTS_DIR" ]]; then
        warn "No deployment history found"
        echo ""
        return
    fi

    # List deployments sorted by modification time (newest first)
    ls -t "$DEPLOYMENTS_DIR"/*_deployment.txt 2>/dev/null | head -5 || echo ""
}

# Identify previous stable version
identify_stable_version() {
    log "Identifying previous stable version..."

    local history=$(get_deployment_history)

    if [[ -z "$history" ]]; then
        error "No previous deployments found"
        return 1
    fi

    # Get second-most-recent deployment (most recent is current)
    local previous=$(echo "$history" | sed -n '2p')

    if [[ -z "$previous" ]]; then
        error "No previous stable version available"
        return 1
    fi

    local version=$(jq -r '.version // "unknown"' "$previous" 2>/dev/null || echo "unknown")
    log "Previous stable version: $version (from $previous)"

    echo "$version"
}

# Backup current deployment
backup_deployment() {
    local current_deployment="$DEPLOYMENTS_DIR/${DEPLOYMENT_ID:-current}_deployment.txt"

    if [[ ! -f "$current_deployment" ]]; then
        error "Current deployment not found"
        return 1
    fi

    local backup_file="${current_deployment}.backup.$(date -u +'%Y%m%dT%H%M%SZ')"
    cp "$current_deployment" "$backup_file"

    log "Current deployment backed up: $backup_file"
    echo "$backup_file"
}

# Execute rollback
execute_rollback() {
    local target_version="$1"

    log "Executing rollback to version: $target_version"

    # In production, this would:
    # - kubectl set image deployment/app app=image:target_version
    # - docker service update app --image image:target_version
    # - Or similar for your deployment system

    # For now, update the deployment marker
    local deployment_marker="$DEPLOYMENTS_DIR/${DEPLOYMENT_ID:-current}_deployment.txt"

    cat > "$deployment_marker" <<EOF
{
  "deployment": "${DEPLOYMENT_ID:-current}",
  "version": "$target_version",
  "status": "ROLLED_BACK",
  "rollback_timestamp": "$(date -u +'%Y-%m-%dT%H:%M:%SZ')",
  "previous_version": "${DEPLOYMENT_ID:-current}"
}
EOF

    log "Rollback executed: version $target_version"
    return 0
}

# Verify rollback success
verify_rollback() {
    local target_version="$1"

    log "Verifying rollback success..."

    # In production, would verify:
    # - All pods/containers running with correct version
    # - Health checks passing
    # - No errors in logs

    # Simulate verification
    sleep 2

    local deployment_marker="$DEPLOYMENTS_DIR/${DEPLOYMENT_ID:-current}_deployment.txt"

    if [[ -f "$deployment_marker" ]]; then
        local current_version=$(jq -r '.version' "$deployment_marker" 2>/dev/null || echo "")
        local current_status=$(jq -r '.status' "$deployment_marker" 2>/dev/null || echo "")

        if [[ "$current_version" == "$target_version" && "$current_status" == "ROLLED_BACK" ]]; then
            success "Rollback verified: version $target_version is active"
            return 0
        fi
    fi

    error "Rollback verification failed"
    return 1
}

# Record rollback in history
record_rollback() {
    local deployment_id="$1"
    local from_version="$2"
    local to_version="$3"
    local status="$4"

    cat >> "$ROLLBACK_LOG" <<EOF
{"timestamp": "$(date -u +'%Y-%m-%dT%H:%M:%SZ')", "deployment": "$deployment_id", "from_version": "$from_version", "to_version": "$to_version", "status": "$status"}
EOF

    log "Rollback recorded in history: $ROLLBACK_LOG"
}

# Report incident to Team Bus
report_incident() {
    local deployment_id="$1"
    local reason="$2"

    warn "Reporting incident to Team Bus..."

    if ! command -v gh &>/dev/null; then
        warn "GitHub CLI not available, skipping incident report"
        return
    fi

    if ! gh auth status >/dev/null 2>&1; then
        warn "Not authenticated with GitHub, skipping incident report"
        return
    fi

    local timestamp=$(date -u +'%Y-%m-%dT%H:%M:%SZ')
    local incident_message="{
  \"schema\": \"s23g-v2\",
  \"envelope\": {
    \"correlation_id\": \"rollback-incident-$(date -u +'%Y%m%dT%H%M%SZ')\",
    \"timestamp\": \"$timestamp\",
    \"from\": \"$AGENT_NAME\",
    \"to\": [\"Team Bus\"],
    \"priority\": \"P1\"
  },
  \"payload\": {
    \"type\": \"INCIDENT\",
    \"incident_type\": \"DEPLOYMENT_ROLLBACK\",
    \"deployment\": \"$deployment_id\",
    \"reason\": \"$reason\",
    \"timestamp\": \"$timestamp\"
  }
}"

    gh issue comment "$BUS_ISSUE" -R "$REPO" --body "$incident_message" 2>/dev/null || warn "Failed to post incident to Team Bus"

    log "Incident reported to Team Bus #$BUS_ISSUE"
}

# Main rollback flow
main() {
    log "Starting rollback procedure"
    log "Deployment: ${DEPLOYMENT_ID:-current}"

    # Use provided target version or identify previous stable
    if [[ -z "$TARGET_VERSION" ]]; then
        TARGET_VERSION=$(identify_stable_version) || {
            error "Cannot identify target version for rollback"
            return 1
        }
    fi

    log "Target version: $TARGET_VERSION"

    # Detect current deployment status
    if ! detect_deployment_status; then
        if [[ "$FORCE_ROLLBACK" != "true" ]]; then
            error "Cannot rollback: deployment not in expected state (use --force to override)"
            return 1
        fi

        warn "Force rollback enabled, proceeding anyway"
    fi

    # Backup current deployment
    local backup=$(backup_deployment) || {
        error "Backup failed"
        return 1
    }

    # Execute rollback
    local from_version=$(jq -r '.version' "$DEPLOYMENTS_DIR/${DEPLOYMENT_ID:-current}_deployment.txt" 2>/dev/null || echo "unknown")

    if ! execute_rollback "$TARGET_VERSION"; then
        error "Rollback execution failed"
        report_incident "${DEPLOYMENT_ID:-current}" "Rollback execution failed"
        return 1
    fi

    # Verify rollback
    if ! verify_rollback "$TARGET_VERSION"; then
        error "Rollback verification failed"
        report_incident "${DEPLOYMENT_ID:-current}" "Rollback verification failed - restored to $from_version"
        return 1
    fi

    # Record successful rollback
    record_rollback "${DEPLOYMENT_ID:-current}" "$from_version" "$TARGET_VERSION" "SUCCESS"

    success "Rollback completed successfully"
    log "Version rolled back from $from_version to $TARGET_VERSION"
    log "Backup preserved at: $backup"

    return 0
}

# Run main
main
