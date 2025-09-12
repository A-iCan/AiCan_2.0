#!/usr/bin/env bash
# Structured Logging Module - SOLID compliant
# Single Responsibility: Centralized logging with structured output
# Follows Google SRE logging practices and Meta's observability patterns

set -euo pipefail

# Logging Interface (Dependency Inversion Principle)
source "$(dirname "${BASH_SOURCE[0]}")/config.sh" 2>/dev/null || {
    echo "[ERROR] Failed to load config.sh dependency" >&2
    exit 1
}

# Log Level Constants (Interface Segregation Principle)
declare -r LOG_LEVEL_DEBUG=0
declare -r LOG_LEVEL_INFO=1
declare -r LOG_LEVEL_WARNING=2
declare -r LOG_LEVEL_ERROR=3
declare -r LOG_LEVEL_CRITICAL=4

declare -A LOG_LEVEL_NAMES=(
    [$LOG_LEVEL_DEBUG]="DEBUG"
    [$LOG_LEVEL_INFO]="INFO"
    [$LOG_LEVEL_WARNING]="WARNING"
    [$LOG_LEVEL_ERROR]="ERROR"
    [$LOG_LEVEL_CRITICAL]="CRITICAL"
)

declare -A LOG_LEVEL_COLORS=(
    [$LOG_LEVEL_DEBUG]='\033[0;36m'      # Cyan
    [$LOG_LEVEL_INFO]='\033[0;32m'       # Green
    [$LOG_LEVEL_WARNING]='\033[0;33m'    # Yellow
    [$LOG_LEVEL_ERROR]='\033[0;31m'      # Red
    [$LOG_LEVEL_CRITICAL]='\033[1;31m'   # Bold Red
)

declare -r COLOR_RESET='\033[0m'

# Global logging state
declare -g CURRENT_LOG_LEVEL=$LOG_LEVEL_INFO
declare -g LOG_FILE=""
declare -g LOG_FORMAT="structured"
declare -g ENABLE_COLOR_OUTPUT=true
declare -g ENABLE_STRUCTURED_LOGGING=true

# Logging initialization (Open/Closed Principle)
init_logging() {
    # Load logging configuration
    CURRENT_LOG_LEVEL=$(get_log_level_from_config)
    LOG_FILE=$(get_config "logging.file" "")
    LOG_FORMAT=$(get_config "logging.format" "structured")
    ENABLE_COLOR_OUTPUT=$(get_config "developer_experience.color_output" "true")
    
    # Ensure log directory exists if file logging is enabled
    if [[ -n "$LOG_FILE" ]]; then
        local log_dir
        log_dir=$(dirname "$LOG_FILE")
        mkdir -p "$log_dir"
        
        # Initialize log file with session header
        write_session_header
    fi
    
    # Setup log rotation if enabled
    setup_log_rotation
    
    log_debug "Logging system initialized - Level: ${LOG_LEVEL_NAMES[$CURRENT_LOG_LEVEL]}, Format: $LOG_FORMAT"
}

# Convert config log level to numeric value
get_log_level_from_config() {
    local config_level
    config_level=$(get_config "logging.level" "INFO")
    
    case "${config_level^^}" in
        "DEBUG") echo $LOG_LEVEL_DEBUG ;;
        "INFO") echo $LOG_LEVEL_INFO ;;
        "WARNING"|"WARN") echo $LOG_LEVEL_WARNING ;;
        "ERROR") echo $LOG_LEVEL_ERROR ;;
        "CRITICAL"|"CRIT") echo $LOG_LEVEL_CRITICAL ;;
        *) 
            echo "[WARNING] Invalid log level in config: $config_level, defaulting to INFO" >&2
            echo $LOG_LEVEL_INFO 
            ;;
    esac
}

# Core logging function (Single Responsibility)
write_log() {
    local level="$1"
    local message="$2"
    local context="${3:-}"
    local timestamp
    local level_name
    local formatted_message
    
    # Skip if below current log level
    if [[ $level -lt $CURRENT_LOG_LEVEL ]]; then
        return 0
    fi
    
    timestamp=$(date -u +"%Y-%m-%dT%H:%M:%S.%3NZ")
    level_name="${LOG_LEVEL_NAMES[$level]}"
    
    # Format message based on configured format
    case "$LOG_FORMAT" in
        "structured")
            formatted_message=$(format_structured_log "$timestamp" "$level_name" "$message" "$context")
            ;;
        "simple")
            formatted_message=$(format_simple_log "$timestamp" "$level_name" "$message")
            ;;
        "json")
            formatted_message=$(format_json_log "$timestamp" "$level_name" "$message" "$context")
            ;;
        *)
            formatted_message=$(format_simple_log "$timestamp" "$level_name" "$message")
            ;;
    esac
    
    # Output to console with color if enabled
    if [[ "$ENABLE_COLOR_OUTPUT" == "true" ]] && [[ -t 2 ]]; then
        echo -e "${LOG_LEVEL_COLORS[$level]}${formatted_message}${COLOR_RESET}" >&2
    else
        echo "$formatted_message" >&2
    fi
    
    # Write to log file if configured
    if [[ -n "$LOG_FILE" ]]; then
        echo "$formatted_message" >> "$LOG_FILE"
    fi
}

# Structured log formatting (Single Responsibility)
format_structured_log() {
    local timestamp="$1"
    local level="$2"
    local message="$3"
    local context="$4"
    
    printf "[%s] [%s] [PID:%d] %s" \
        "$timestamp" \
        "$level" \
        "$$" \
        "$message"
    
    if [[ -n "$context" ]]; then
        printf " | Context: %s" "$context"
    fi
    
    printf " | Framework: %s v%s" \
        "$(get_config 'framework.name' 'AiCan Framework')" \
        "$(get_config 'framework.version' '1.0.0')"
}

# Simple log formatting
format_simple_log() {
    local timestamp="$1"
    local level="$2"
    local message="$3"
    
    printf "[%s] [%s] %s" "$timestamp" "$level" "$message"
}

# JSON log formatting for external log aggregators
format_json_log() {
    local timestamp="$1"
    local level="$2"
    local message="$3"
    local context="$4"
    local hostname
    hostname=$(hostname)
    
    # Escape JSON strings
    message=$(echo "$message" | sed 's/"/\\"/g')
    context=$(echo "$context" | sed 's/"/\\"/g')
    
    printf '{"timestamp":"%s","level":"%s","message":"%s","context":"%s","hostname":"%s","pid":%d,"framework":{"name":"%s","version":"%s"}}' \
        "$timestamp" \
        "$level" \
        "$message" \
        "$context" \
        "$hostname" \
        "$$" \
        "$(get_config 'framework.name' 'AiCan Framework')" \
        "$(get_config 'framework.version' '1.0.0')"
}

# Public logging interfaces (Interface Segregation Principle)
log_debug() {
    local message="$1"
    local context="${2:-}"
    write_log $LOG_LEVEL_DEBUG "$message" "$context"
}

log_info() {
    local message="$1"
    local context="${2:-}"
    write_log $LOG_LEVEL_INFO "$message" "$context"
}

log_warning() {
    local message="$1"
    local context="${2:-}"
    write_log $LOG_LEVEL_WARNING "$message" "$context"
}

log_error() {
    local message="$1"
    local context="${2:-}"
    write_log $LOG_LEVEL_ERROR "$message" "$context"
}

log_critical() {
    local message="$1"
    local context="${2:-}"
    write_log $LOG_LEVEL_CRITICAL "$message" "$context"
    
    # Critical errors should be immediately visible
    echo "CRITICAL ERROR: $message" >&2
    
    # Optional: Send to external monitoring (extensibility)
    if command -v curl &> /dev/null; then
        send_critical_alert "$message" "$context" || true
    fi
}

# Performance logging for CI/CD optimization
log_performance() {
    local operation="$1"
    local duration="$2"
    local details="${3:-}"
    
    local message="Performance: $operation completed in ${duration}ms"
    if [[ -n "$details" ]]; then
        message="$message | $details"
    fi
    
    log_info "$message" "performance"
}

# Security event logging
log_security() {
    local event="$1"
    local severity="${2:-medium}"
    local details="${3:-}"
    
    local message="Security Event: $event | Severity: $severity"
    if [[ -n "$details" ]]; then
        message="$message | Details: $details"
    fi
    
    case "$severity" in
        "low") log_info "$message" "security" ;;
        "medium") log_warning "$message" "security" ;;
        "high"|"critical") log_error "$message" "security" ;;
        *) log_warning "$message" "security" ;;
    esac
}

# CI/CD pipeline logging
log_pipeline() {
    local stage="$1"
    local status="$2"
    local details="${3:-}"
    
    local message="Pipeline: $stage | Status: $status"
    if [[ -n "$details" ]]; then
        message="$message | $details"
    fi
    
    case "$status" in
        "started"|"running") log_info "$message" "pipeline" ;;
        "completed"|"success") log_info "$message" "pipeline" ;;
        "failed"|"error") log_error "$message" "pipeline" ;;
        "warning"|"unstable") log_warning "$message" "pipeline" ;;
        *) log_info "$message" "pipeline" ;;
    esac
}

# Session header for debugging
write_session_header() {
    if [[ -n "$LOG_FILE" ]]; then
        {
            echo ""
            echo "=========================================="
            echo "New Automation Session: $(date)"
            echo "Framework: $(get_config 'framework.name' 'AiCan Framework') v$(get_config 'framework.version' '1.0.0')"
            echo "Host: $(hostname)"
            echo "User: $(whoami)"
            echo "Working Directory: $(pwd)"
            echo "Shell: $SHELL"
            echo "PID: $$"
            echo "=========================================="
            echo ""
        } >> "$LOG_FILE"
    fi
}

# Log rotation management (Open/Closed Principle for extensibility)
setup_log_rotation() {
    local rotation_type
    local max_size
    
    rotation_type=$(get_config "logging.rotation" "daily")
    max_size=$(get_config "logging.max_size" "100MB")
    
    # Simple size-based rotation
    if [[ -n "$LOG_FILE" ]] && [[ -f "$LOG_FILE" ]]; then
        local file_size
        file_size=$(stat -f%z "$LOG_FILE" 2>/dev/null || echo 0)
        local max_bytes
        
        # Convert size to bytes
        case "$max_size" in
            *MB) max_bytes=$((${max_size%MB} * 1024 * 1024)) ;;
            *KB) max_bytes=$((${max_size%KB} * 1024)) ;;
            *GB) max_bytes=$((${max_size%GB} * 1024 * 1024 * 1024)) ;;
            *) max_bytes=$((max_size)) ;;
        esac
        
        if [[ $file_size -gt $max_bytes ]]; then
            rotate_log_file
        fi
    fi
}

# Rotate log file when size limit is reached
rotate_log_file() {
    if [[ -n "$LOG_FILE" ]] && [[ -f "$LOG_FILE" ]]; then
        local rotated_file="${LOG_FILE}.$(date +%Y%m%d_%H%M%S)"
        mv "$LOG_FILE" "$rotated_file"
        
        # Compress old log file
        if command -v gzip &> /dev/null; then
            gzip "$rotated_file" &
        fi
        
        log_info "Log file rotated: $rotated_file"
    fi
}

# Send critical alerts to external monitoring systems
send_critical_alert() {
    local message="$1"
    local context="$2"
    local webhook_url
    
    webhook_url=$(get_config "logging.webhook_url" "")
    
    if [[ -n "$webhook_url" ]]; then
        local payload
        payload=$(format_json_log "$(date -u +"%Y-%m-%dT%H:%M:%S.%3NZ")" "CRITICAL" "$message" "$context")
        
        curl -s -X POST \
            -H "Content-Type: application/json" \
            -d "$payload" \
            "$webhook_url" >/dev/null 2>&1 || true
    fi
}

# Cleanup function for graceful shutdown
cleanup_logging() {
    if [[ -n "$LOG_FILE" ]]; then
        log_info "Shutting down logging system"
        {
            echo ""
            echo "Session ended: $(date)"
            echo "=========================================="
            echo ""
        } >> "$LOG_FILE"
    fi
}

# Set up cleanup trap
trap cleanup_logging EXIT

# Initialize logging if running directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    init_logging
    
    # Demo logging output
    log_debug "Debug message example"
    log_info "Info message example"
    log_warning "Warning message example"
    log_error "Error message example"
    log_performance "test_operation" 1500 "Completed successfully"
    log_security "authentication_attempt" "medium" "User login from new location"
    log_pipeline "build" "completed" "All tests passed"
fi