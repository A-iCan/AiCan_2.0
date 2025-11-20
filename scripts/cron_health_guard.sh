#!/bin/bash
# Cron Health Guard - Prevents cascade failures and monitors cron execution
# Authority: SOP v25.2 § Infrastructure Resilience
# Created: 2025-11-19T13:18:00Z
# Purpose: Validate crontab entries, detect execution gaps, alert on failures

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
LOG_FILE="$PROJECT_ROOT/logs/cron-health-guard.log"
ORCHESTRATOR_LOG="$PROJECT_ROOT/logs/orchestrator-cron.log"
ALERT_THRESHOLD_MINUTES=15  # Alert if no execution in 15 minutes
CRONTAB_BACKUP="$PROJECT_ROOT/logs/crontab_backup_$(date +%Y%m%d_%H%M%S).txt"

# Logging function
log() {
    echo "$(date -u '+%Y-%m-%d %H:%M:%S') - $1" | tee -a "$LOG_FILE"
}

# Validate crontab entries for broken paths
validate_crontab_entries() {
    log "=== CRONTAB VALIDATION ==="

    local has_errors=0
    local temp_crontab="/tmp/crontab_validation_$$.txt"

    crontab -l > "$temp_crontab" 2>/dev/null || {
        log "ERROR: Failed to read crontab"
        return 1
    }

    # Check each script path exists
    while IFS= read -r line; do
        # Skip comments and empty lines
        [[ "$line" =~ ^#.*$ ]] || [[ -z "$line" ]] && continue

        # Extract script paths (handles both /path/to/script and /usr/bin/python /path/to/script.py)
        local scripts=$(echo "$line" | grep -oE '/[^ ]+\.(sh|py)' || true)

        for script in $scripts; do
            if [[ ! -f "$script" ]]; then
                log "ERROR: Crontab references missing file: $script"
                log "  Full entry: $line"
                has_errors=1
            fi
        done

        # Extract executables (python3, bash, etc.)
        local executables=$(echo "$line" | grep -oE '(^|[^/])/usr/[^/]+/[^ ]+' || true)
        for exe in $executables; do
            exe=$(echo "$exe" | sed 's/^[^/]*//')  # Remove leading non-slash chars
            if [[ ! -x "$exe" ]]; then
                log "WARNING: Executable not found or not executable: $exe"
            fi
        done
    done < "$temp_crontab"

    rm -f "$temp_crontab"

    if [[ $has_errors -eq 0 ]]; then
        log "✅ All crontab entries validated successfully"
        return 0
    else
        log "❌ Crontab validation FAILED - broken entries detected"
        return 1
    fi
}

# Check for execution gaps
check_execution_gap() {
    log "=== EXECUTION GAP CHECK ==="

    if [[ ! -f "$ORCHESTRATOR_LOG" ]]; then
        log "ERROR: Orchestrator log not found: $ORCHESTRATOR_LOG"
        return 1
    fi

    # Get last execution timestamp
    local last_execution=$(grep "AGENT HEALTH CHECK" "$ORCHESTRATOR_LOG" | tail -1 | grep -oE '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}' || echo "")

    if [[ -z "$last_execution" ]]; then
        log "ERROR: No execution timestamps found in log"
        return 1
    fi

    # Convert to epoch seconds (macOS compatible)
    local last_epoch=$(date -j -f "%Y-%m-%d %H:%M:%S" "$last_execution" "+%s" 2>/dev/null || echo "0")
    local now_epoch=$(date "+%s")
    local gap_seconds=$((now_epoch - last_epoch))
    local gap_minutes=$((gap_seconds / 60))

    log "Last execution: $last_execution (${gap_minutes}m ago)"

    if [[ $gap_minutes -gt $ALERT_THRESHOLD_MINUTES ]]; then
        log "⚠️  ALERT: Execution gap detected: ${gap_minutes} minutes (threshold: ${ALERT_THRESHOLD_MINUTES}m)"
        return 1
    else
        log "✅ Execution gap within normal range: ${gap_minutes}m"
        return 0
    fi
}

# Backup crontab before modifications
backup_crontab() {
    log "=== CRONTAB BACKUP ==="
    crontab -l > "$CRONTAB_BACKUP" 2>/dev/null || {
        log "ERROR: Failed to backup crontab"
        return 1
    }
    log "✅ Crontab backed up to: $CRONTAB_BACKUP"
}

# Auto-repair broken crontab entries
auto_repair_crontab() {
    log "=== AUTO-REPAIR MODE ==="

    local temp_crontab="/tmp/crontab_repair_$$.txt"
    local temp_fixed="/tmp/crontab_fixed_$$.txt"

    crontab -l > "$temp_crontab" 2>/dev/null || {
        log "ERROR: Failed to read crontab for repair"
        return 1
    }

    local removed_count=0

    while IFS= read -r line; do
        # Keep comments and empty lines
        if [[ "$line" =~ ^#.*$ ]] || [[ -z "$line" ]]; then
            echo "$line" >> "$temp_fixed"
            continue
        fi

        # Check if entry references missing files
        local scripts=$(echo "$line" | grep -oE '/[^ ]+\.(sh|py)' || true)
        local is_valid=1

        for script in $scripts; do
            if [[ ! -f "$script" ]]; then
                log "REMOVING broken entry: $line"
                log "  Reason: Missing file $script"
                is_valid=0
                ((removed_count++))
                break
            fi
        done

        if [[ $is_valid -eq 1 ]]; then
            echo "$line" >> "$temp_fixed"
        fi
    done < "$temp_crontab"

    if [[ $removed_count -gt 0 ]]; then
        backup_crontab
        crontab "$temp_fixed"
        log "✅ Auto-repair complete: Removed $removed_count broken entries"
        log "Backup saved to: $CRONTAB_BACKUP"
    else
        log "✅ No broken entries found - crontab clean"
    fi

    rm -f "$temp_crontab" "$temp_fixed"
    return 0
}

# Main execution
main() {
    log "======================================================================="
    log "CRON HEALTH GUARD - COMPREHENSIVE VALIDATION"
    log "======================================================================="

    local exit_code=0

    # Step 1: Validate crontab entries
    if ! validate_crontab_entries; then
        log "VALIDATION FAILED - attempting auto-repair"
        auto_repair_crontab || exit_code=1
    fi

    # Step 2: Check for execution gaps
    if ! check_execution_gap; then
        log "EXECUTION GAP DETECTED - potential cron failure"
        exit_code=1
    fi

    # Step 3: Verify cron daemon is running
    if pgrep -x "cron" > /dev/null 2>&1; then
        log "✅ Cron daemon is running"
    else
        log "❌ ERROR: Cron daemon is NOT running"
        exit_code=1
    fi

    log "======================================================================="
    log "HEALTH GUARD COMPLETE (exit code: $exit_code)"
    log "======================================================================="

    return $exit_code
}

# Handle command-line arguments
case "${1:-check}" in
    check)
        main
        ;;
    validate)
        validate_crontab_entries
        ;;
    repair)
        auto_repair_crontab
        ;;
    backup)
        backup_crontab
        ;;
    *)
        echo "Usage: $0 {check|validate|repair|backup}"
        exit 1
        ;;
esac
