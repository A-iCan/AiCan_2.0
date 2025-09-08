#!/usr/bin/env bash
# =============================================================================
# AiCan Dev Platform - Utility Functions
# =============================================================================
# Purpose: Shared modular utilities following enterprise best practices
# Provides: logging, retries, error handling, environment validation
# =============================================================================

set -euo pipefail
IFS=$'\n\t'

# Color codes for enhanced logging
readonly RED='\033[0;31m'
readonly GREEN='\033[0;32m'
readonly YELLOW='\033[1;33m'
readonly BLUE='\033[0;34m'
readonly PURPLE='\033[0;35m'
readonly CYAN='\033[0;36m'
readonly NC='\033[0m' # No Color

# Logging configuration
readonly LOG_DIR="${LOG_DIR:-${HOME}/aican_logs/utils}"
readonly LOG_FILE="${LOG_DIR}/utils_$(date +%Y%m%d).log"

# Ensure log directory exists
mkdir -p "$LOG_DIR"

# =============================================================================
# Logging Functions (Enterprise-grade with structured output)
# =============================================================================

log_info() {
    local message="$*"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo -e "${GREEN}[INFO]${NC} ${message}" >&2
    echo "[$timestamp] [INFO] $message" >> "$LOG_FILE"
}

log_warn() {
    local message="$*"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo -e "${YELLOW}[WARN]${NC} ${message}" >&2
    echo "[$timestamp] [WARN] $message" >> "$LOG_FILE"
}

log_error() {
    local message="$*"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo -e "${RED}[ERROR]${NC} ${message}" >&2
    echo "[$timestamp] [ERROR] $message" >> "$LOG_FILE"
}

log_debug() {
    if [[ "${DEBUG:-}" == "true" ]]; then
        local message="$*"
        local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
        echo -e "${BLUE}[DEBUG]${NC} ${message}" >&2
        echo "[$timestamp] [DEBUG] $message" >> "$LOG_FILE"
    fi
}

log_success() {
    local message="$*"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo -e "${GREEN}[SUCCESS]${NC} ✅ ${message}" >&2
    echo "[$timestamp] [SUCCESS] $message" >> "$LOG_FILE"
}

# =============================================================================
# Retry Mechanism (Idempotent command execution)
# =============================================================================

retry_cmd() {
    local max_attempts=${1:-3}
    local delay=${2:-2}
    local cmd="${*:3}"
    local attempt=1

    log_debug "Executing with retry: $cmd (max_attempts: $max_attempts)"

    while (( attempt <= max_attempts )); do
        log_debug "Attempt $attempt/$max_attempts: $cmd"

        if eval "$cmd"; then
            log_success "Command succeeded on attempt $attempt: $cmd"
            return 0
        else
            local exit_code=$?
            log_warn "Command failed on attempt $attempt (exit code: $exit_code): $cmd"

            if (( attempt == max_attempts )); then
                log_error "Command failed after $max_attempts attempts: $cmd"
                return $exit_code
            fi

            log_info "Retrying in ${delay}s..."
            sleep "$delay"
            ((attempt++))
            delay=$((delay * 2))  # Exponential backoff
        fi
    done
}

# =============================================================================
# Environment Validation Functions
# =============================================================================

check_homebrew() {
    if command -v brew &> /dev/null; then
        log_success "Homebrew is installed: $(brew --version | head -1)"
        return 0
    else
        log_error "Homebrew not found"
        return 1
    fi
}

check_git() {
    if command -v git &> /dev/null; then
        log_success "Git is installed: $(git --version)"
        return 0
    else
        log_error "Git not found"
        return 1
    fi
}

check_node() {
    if command -v node &> /dev/null; then
        log_success "Node.js is installed: $(node --version)"
        return 0
    else
        log_error "Node.js not found"
        return 1
    fi
}

check_python() {
    if command -v python3 &> /dev/null; then
        log_success "Python3 is installed: $(python3 --version)"
        return 0
    else
        log_error "Python3 not found"
        return 1
    fi
}

check_pm2() {
    if command -v pm2 &> /dev/null; then
        log_success "PM2 is installed: $(pm2 --version)"
        return 0
    else
        log_error "PM2 not found"
        return 1
    fi
}

# =============================================================================
# System Health Functions
# =============================================================================

check_system_health() {
    log_info "Checking system health..."

    local health_score=0
    local total_checks=5

    # Check available tools
    check_homebrew && ((health_score++))
    check_git && ((health_score++))
    check_node && ((health_score++))
    check_python && ((health_score++))
    check_pm2 && ((health_score++))

    # System resources
    local memory_usage=$(python3 -c "import psutil; print(psutil.virtual_memory().percent)" 2>/dev/null || echo "unknown")
    local disk_usage=$(df -h / | awk 'NR==2{print $5}' | sed 's/%//')

    log_info "System Resources:"
    log_info "  Memory Usage: ${memory_usage}%"
    log_info "  Disk Usage: ${disk_usage}%"

    # Calculate health percentage
    local health_percentage=$(( (health_score * 100) / total_checks ))

    if (( health_percentage >= 80 )); then
        log_success "System health: ${health_percentage}% (${health_score}/${total_checks} checks passed)"
        return 0
    elif (( health_percentage >= 60 )); then
        log_warn "System health: ${health_percentage}% (${health_score}/${total_checks} checks passed)"
        return 1
    else
        log_error "System health: ${health_percentage}% (${health_score}/${total_checks} checks passed)"
        return 2
    fi
}

# =============================================================================
# File System Operations
# =============================================================================

ensure_directory() {
    local dir="$1"

    if [[ ! -d "$dir" ]]; then
        log_info "Creating directory: $dir"
        mkdir -p "$dir"
        log_success "Directory created: $dir"
    else
        log_debug "Directory already exists: $dir"
    fi
}

backup_file() {
    local file="$1"
    local backup_suffix="${2:-.backup.$(date +%Y%m%d_%H%M%S)}"

    if [[ -f "$file" ]]; then
        local backup_file="${file}${backup_suffix}"
        log_info "Backing up file: $file -> $backup_file"
        cp "$file" "$backup_file"
        log_success "File backed up: $backup_file"
        echo "$backup_file"
    else
        log_warn "File not found for backup: $file"
        return 1
    fi
}

# =============================================================================
# Process Management Functions
# =============================================================================

check_process() {
    local process_name="$1"

    if pgrep -f "$process_name" > /dev/null; then
        local pid=$(pgrep -f "$process_name" | head -1)
        log_success "Process '$process_name' is running (PID: $pid)"
        return 0
    else
        log_warn "Process '$process_name' is not running"
        return 1
    fi
}

wait_for_process() {
    local process_name="$1"
    local max_wait_seconds="${2:-30}"
    local wait_interval="${3:-2}"

    log_info "Waiting for process '$process_name' (max ${max_wait_seconds}s)..."

    local elapsed=0
    while (( elapsed < max_wait_seconds )); do
        if check_process "$process_name"; then
            log_success "Process '$process_name' is now running"
            return 0
        fi

        sleep "$wait_interval"
        elapsed=$((elapsed + wait_interval))
        log_debug "Waiting for process... (${elapsed}/${max_wait_seconds}s)"
    done

    log_error "Process '$process_name' did not start within ${max_wait_seconds}s"
    return 1
}

# =============================================================================
# Network Utility Functions
# =============================================================================

check_port() {
    local port="$1"
    local host="${2:-localhost}"

    if nc -z "$host" "$port" 2>/dev/null; then
        log_success "Port $port is open on $host"
        return 0
    else
        log_warn "Port $port is not accessible on $host"
        return 1
    fi
}

wait_for_port() {
    local port="$1"
    local host="${2:-localhost}"
    local max_wait_seconds="${3:-30}"

    log_info "Waiting for port $port on $host (max ${max_wait_seconds}s)..."

    local elapsed=0
    while (( elapsed < max_wait_seconds )); do
        if check_port "$port" "$host"; then
            log_success "Port $port is now available on $host"
            return 0
        fi

        sleep 2
        elapsed=$((elapsed + 2))
    done

    log_error "Port $port on $host did not become available within ${max_wait_seconds}s"
    return 1
}

# =============================================================================
# Configuration Management
# =============================================================================

load_env_file() {
    local env_file="${1:-.env}"

    if [[ -f "$env_file" ]]; then
        log_info "Loading environment from: $env_file"
        set -a  # Automatically export variables
        # shellcheck source=/dev/null
        source "$env_file"
        set +a
        log_success "Environment loaded from: $env_file"
    else
        log_warn "Environment file not found: $env_file"
        return 1
    fi
}

generate_env_template() {
    local template_file="${1:-.env.template}"

    log_info "Generating environment template: $template_file"

    cat > "$template_file" << 'EOF'
# AiCan Dev Platform - Environment Configuration

# GPS Configuration
GPS_ID=AICAN_DEV
GPS_ROLE=platform
GPS_WORKSPACE=/Users/nguythe/AiCan_2.0

# AI Service API Keys
OPENAI_API_KEY=your_openai_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
NOTION_API_KEY=your_notion_api_key_here

# Database Configuration
REDIS_URL=redis://localhost:6379
POSTGRES_URL=postgresql://localhost:5432/aican

# N8N Configuration
N8N_HOST=0.0.0.0
N8N_PORT=5678
N8N_PROTOCOL=http

# Webhook URLs
WEBHOOK_SUCCESS_URL=http://localhost:5678/webhook/success
WEBHOOK_FAILURE_URL=http://localhost:5678/webhook/failure

# Debug Mode
DEBUG=false
EOF

    log_success "Environment template created: $template_file"
}

# =============================================================================
# Cleanup Functions
# =============================================================================

cleanup_temp_files() {
    local temp_dir="${1:-/tmp}"
    local pattern="${2:-aican_temp_*}"

    log_info "Cleaning up temporary files: ${temp_dir}/${pattern}"

    local files_removed=0
    # Find and remove files older than 1 hour
    while IFS= read -r -d '' file; do
        rm -f "$file"
        ((files_removed++))
    done < <(find "$temp_dir" -name "$pattern" -type f -mmin +60 -print0 2>/dev/null)

    if (( files_removed > 0 )); then
        log_success "Removed $files_removed temporary files"
    else
        log_debug "No temporary files to clean up"
    fi
}

# =============================================================================
# Error Handling
# =============================================================================

error_handler() {
    local line_number="$1"
    local error_code="$2"
    local failed_command="${BASH_COMMAND}"

    log_error "Script failed at line $line_number with exit code $error_code"
    log_error "Failed command: $failed_command"

    # Optional: Send error notification
    if [[ "${ERROR_WEBHOOK_URL:-}" ]]; then
        curl -s -X POST "$ERROR_WEBHOOK_URL" \
             -H "Content-Type: application/json" \
             -d "{\"error\": \"Script failed\", \"line\": $line_number, \"code\": $error_code, \"command\": \"$failed_command\"}" \
             || log_debug "Failed to send error webhook"
    fi
}

# Set up error handling
trap 'error_handler ${LINENO} $?' ERR

# =============================================================================
# Initialization
# =============================================================================

init_utils() {
    log_info "Initializing AiCan Dev utilities..."
    log_info "Log file: $LOG_FILE"

    # Create necessary directories
    ensure_directory "$LOG_DIR"
    ensure_directory "${HOME}/aican_logs/dev"
    ensure_directory "${HOME}/aican_logs/temp"

    # Clean up old temporary files
    cleanup_temp_files

    log_success "AiCan Dev utilities initialized"
}

# Auto-initialize when sourced (not when executed directly)
if [[ "${BASH_SOURCE[0]}" != "${0}" ]]; then
    init_utils
fi

# Export functions for use in other scripts
export -f log_info log_warn log_error log_debug log_success
export -f retry_cmd check_system_health
export -f ensure_directory backup_file
export -f check_process wait_for_process
export -f check_port wait_for_port
export -f load_env_file generate_env_template
