#!/usr/bin/env bash
# Configuration Management Module - SOLID compliant
# Single Responsibility: Configuration loading and validation
# Follows Google Shell Style Guide and Meta's infrastructure patterns

set -euo pipefail

# Framework Configuration Constants
readonly FRAMEWORK_NAME="AiCan Terminal Automation Framework"
readonly FRAMEWORK_VERSION="1.0.0"
readonly CONFIG_DIR="${HOME}/.aican-automation"
readonly CONFIG_FILE="${CONFIG_DIR}/config.yaml"
readonly CACHE_DIR="${CONFIG_DIR}/cache"
readonly LOGS_DIR="${CONFIG_DIR}/logs"

# Default Configuration Schema (Interface Segregation Principle)
declare -A DEFAULT_CONFIG=(
    ["framework.name"]="${FRAMEWORK_NAME}"
    ["framework.version"]="${FRAMEWORK_VERSION}"
    ["framework.debug"]="false"
    ["framework.verbose"]="false"
    
    ["homebrew.auto_install"]="true"
    ["homebrew.update_on_run"]="false"
    ["homebrew.parallel_jobs"]="4"
    
    ["github.actions.enabled"]="true"
    ["github.actions.cache_key"]="aican-automation-v1"
    ["github.actions.timeout"]="30m"
    
    ["performance.cache_enabled"]="true"
    ["performance.max_parallel"]="8"
    ["performance.timeout"]="300"
    
    ["security.scan_enabled"]="true"
    ["security.fail_on_high"]="true"
    ["security.whitelist_path"]="${CONFIG_DIR}/security-whitelist.txt"
    
    ["logging.level"]="INFO"
    ["logging.format"]="structured"
    ["logging.file"]="${LOGS_DIR}/automation.log"
)

# Configuration Interface (Dependency Inversion Principle)
init_config() {
    local config_path="${1:-$CONFIG_FILE}"
    
    # Ensure configuration directory exists
    mkdir -p "${CONFIG_DIR}" "${CACHE_DIR}" "${LOGS_DIR}"
    
    # Create default config if not exists
    if [[ ! -f "$config_path" ]]; then
        log_info "Creating default configuration at $config_path"
        create_default_config "$config_path"
    fi
    
    # Validate configuration schema
    validate_config_schema "$config_path" || {
        log_error "Configuration validation failed"
        return 1
    }
    
    log_debug "Configuration initialized successfully"
}

# Single Responsibility: Create default configuration
create_default_config() {
    local config_path="$1"
    
    cat > "$config_path" << 'EOF'
# AiCan Terminal Automation Framework Configuration
# Following industry best practices from Google, Meta, and Microsoft

framework:
  name: "AiCan Terminal Automation Framework"
  version: "1.0.0"
  debug: false
  verbose: false

homebrew:
  auto_install: true
  update_on_run: false
  parallel_jobs: 4
  tap_allowlist:
    - "homebrew/core"
    - "homebrew/cask"

github:
  actions:
    enabled: true
    cache_key: "aican-automation-v1"
    timeout: "30m"
    matrix:
      os: ["macos-12", "macos-13", "macos-14"]
      xcode: ["14.2", "15.0"]

performance:
  cache_enabled: true
  max_parallel: 8
  timeout: 300
  memory_limit: "2GB"

security:
  scan_enabled: true
  fail_on_high: true
  whitelist_path: "~/.aican-automation/security-whitelist.txt"
  allowed_domains:
    - "github.com"
    - "raw.githubusercontent.com"
    - "brew.sh"

logging:
  level: "INFO"
  format: "structured"
  file: "~/.aican-automation/logs/automation.log"
  rotation: "daily"
  max_size: "100MB"

plugins:
  auto_discover: true
  search_paths:
    - "./plugins"
    - "~/.aican-automation/plugins"
  
developer_experience:
  auto_completion: true
  help_system: true
  progress_bars: true
  color_output: true
EOF

    chmod 600 "$config_path"
    log_info "Default configuration created at $config_path"
}

# Single Responsibility: Configuration validation
validate_config_schema() {
    local config_path="$1"
    
    # Check if yq is available for YAML parsing
    if ! command -v yq &> /dev/null; then
        log_warning "yq not found - installing via Homebrew for YAML validation"
        brew install yq || {
            log_error "Failed to install yq - cannot validate YAML config"
            return 1
        }
    fi
    
    # Validate YAML syntax
    yq eval '.' "$config_path" > /dev/null || {
        log_error "Invalid YAML syntax in configuration file"
        return 1
    }
    
    # Validate required sections exist
    local required_sections=("framework" "homebrew" "github" "performance" "security" "logging")
    for section in "${required_sections[@]}"; do
        if ! yq eval "has(\"$section\")" "$config_path" | grep -q "true"; then
            log_error "Missing required configuration section: $section"
            return 1
        fi
    done
    
    log_debug "Configuration schema validation passed"
    return 0
}

# Configuration value retrieval with type safety
get_config() {
    local key="$1"
    local default_value="${2:-}"
    local config_path="${CONFIG_FILE}"
    
    if [[ ! -f "$config_path" ]]; then
        if [[ -n "$default_value" ]]; then
            echo "$default_value"
            return 0
        else
            log_error "Configuration file not found and no default provided for key: $key"
            return 1
        fi
    fi
    
    # Use yq to extract value with type preservation
    local value
    value=$(yq eval ".${key}" "$config_path" 2>/dev/null) || {
        if [[ -n "$default_value" ]]; then
            echo "$default_value"
            return 0
        else
            log_error "Configuration key not found: $key"
            return 1
        fi
    }
    
    # Handle null values
    if [[ "$value" == "null" ]]; then
        if [[ -n "$default_value" ]]; then
            echo "$default_value"
        else
            log_error "Configuration key is null: $key"
            return 1
        fi
    else
        echo "$value"
    fi
}

# Configuration value setting with validation
set_config() {
    local key="$1"
    local value="$2"
    local config_path="${CONFIG_FILE}"
    
    # Ensure config exists
    init_config
    
    # Update configuration using yq
    yq eval ".${key} = \"${value}\"" -i "$config_path" || {
        log_error "Failed to set configuration: $key = $value"
        return 1
    }
    
    # Re-validate after changes
    validate_config_schema "$config_path" || {
        log_error "Configuration became invalid after setting $key"
        return 1
    }
    
    log_info "Configuration updated: $key = $value"
}

# Environment-specific configuration loading
load_environment_config() {
    local environment="${1:-development}"
    local env_config="${CONFIG_DIR}/config.${environment}.yaml"
    
    if [[ -f "$env_config" ]]; then
        log_info "Loading environment-specific configuration: $environment"
        # Merge environment config with default config
        yq eval-all 'select(fileIndex == 0) * select(fileIndex == 1)' \
            "$CONFIG_FILE" "$env_config" > "${CONFIG_DIR}/merged.yaml"
        mv "${CONFIG_DIR}/merged.yaml" "$CONFIG_FILE"
    fi
}

# Configuration backup and restore
backup_config() {
    local backup_path="${CONFIG_DIR}/config.backup.$(date +%Y%m%d_%H%M%S).yaml"
    cp "$CONFIG_FILE" "$backup_path"
    log_info "Configuration backed up to: $backup_path"
    echo "$backup_path"
}

restore_config() {
    local backup_path="$1"
    
    if [[ ! -f "$backup_path" ]]; then
        log_error "Backup file not found: $backup_path"
        return 1
    fi
    
    # Validate backup before restoring
    validate_config_schema "$backup_path" || {
        log_error "Backup configuration is invalid"
        return 1
    }
    
    cp "$backup_path" "$CONFIG_FILE"
    log_info "Configuration restored from: $backup_path"
}

# Export configuration for external tools
export_config() {
    local format="${1:-json}"
    local output_path="${2:-/dev/stdout}"
    
    case "$format" in
        "json")
            yq eval -o=json '.' "$CONFIG_FILE" > "$output_path"
            ;;
        "env")
            # Convert YAML to environment variables
            yq eval -o=props '.' "$CONFIG_FILE" | \
                sed 's/\./\__/g' | \
                tr '[:lower:]' '[:upper:]' > "$output_path"
            ;;
        *)
            log_error "Unsupported export format: $format"
            return 1
            ;;
    esac
    
    log_info "Configuration exported as $format to $output_path"
}

# Logging functions (to be replaced by proper logging module)
log_info() { echo "[INFO] $*" >&2; }
log_error() { echo "[ERROR] $*" >&2; }
log_warning() { echo "[WARNING] $*" >&2; }
log_debug() { [[ "$(get_config framework.debug false)" == "true" ]] && echo "[DEBUG] $*" >&2 || true; }

# Module initialization check
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    echo "Configuration module loaded - use init_config() to initialize"
fi