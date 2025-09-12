#!/usr/bin/env bash
# Framework Core Orchestrator - SOLID compliant
# Single Responsibility: Central framework coordination and lifecycle management
# Follows Google SRE patterns and Meta's infrastructure orchestration principles

set -euo pipefail

# Load core dependencies (Dependency Inversion Principle)
CORE_DIR="$(dirname "${BASH_SOURCE[0]}")"
source "${CORE_DIR}/config.sh" 2>/dev/null || {
    echo "[ERROR] Failed to load config.sh dependency" >&2
    exit 1
}

source "${CORE_DIR}/logging.sh" 2>/dev/null || {
    echo "[ERROR] Failed to load logging.sh dependency" >&2
    exit 1
}

source "${CORE_DIR}/validation.sh" 2>/dev/null || {
    echo "[ERROR] Failed to load validation.sh dependency" >&2
    exit 1
}

# Framework Constants
readonly FRAMEWORK_ROOT="$(dirname "$CORE_DIR")"
readonly MODULES_DIR="${FRAMEWORK_ROOT}/modules"
readonly PLUGINS_DIR="${FRAMEWORK_ROOT}/plugins"
readonly BIN_DIR="${FRAMEWORK_ROOT}/bin"
readonly CACHE_DIR="${FRAMEWORK_ROOT}/.cache"

# Framework State Management
declare -A LOADED_MODULES=()
declare -A LOADED_PLUGINS=()
declare -A FRAMEWORK_STATE=(
    ["initialized"]="false"
    ["modules_loaded"]="false"
    ["plugins_loaded"]="false"
    ["ready"]="false"
)

# Framework Interface (Interface Segregation Principle)
init_framework() {
    local config_path="${1:-}"
    local environment="${2:-development}"
    
    log_info "Initializing AiCan Terminal Automation Framework v$(get_config 'framework.version' '1.0.0')"
    
    # Initialize core components in sequence
    init_config "$config_path" || {
        log_critical "Configuration initialization failed"
        return 1
    }
    
    init_logging || {
        log_critical "Logging initialization failed"  
        return 1
    }
    
    init_validation || {
        log_critical "Validation initialization failed"
        return 1
    }
    
    # Load environment-specific configuration
    load_environment_config "$environment"
    
    # Create framework directories
    setup_framework_directories || {
        log_critical "Framework directory setup failed"
        return 1
    }
    
    # Initialize performance monitoring
    init_performance_monitoring || {
        log_warning "Performance monitoring initialization failed - continuing without metrics"
    }
    
    FRAMEWORK_STATE["initialized"]="true"
    log_info "Framework core initialized successfully"
    
    # Auto-load modules and plugins if enabled
    local auto_load_modules
    auto_load_modules=$(get_config "modules.auto_load" "true")
    
    if [[ "$auto_load_modules" == "true" ]]; then
        load_all_modules || {
            log_error "Module loading failed - framework may not function correctly"
            return 1
        }
    fi
    
    local auto_load_plugins
    auto_load_plugins=$(get_config "plugins.auto_discover" "true")
    
    if [[ "$auto_load_plugins" == "true" ]]; then
        discover_and_load_plugins || {
            log_warning "Plugin loading failed - some features may be unavailable"
        }
    fi
    
    FRAMEWORK_STATE["ready"]="true"
    log_info "Framework ready for operations"
    
    return 0
}

# Framework directory setup (Single Responsibility)
setup_framework_directories() {
    local required_dirs=(
        "$MODULES_DIR"
        "$PLUGINS_DIR" 
        "$BIN_DIR"
        "$CACHE_DIR"
        "${CACHE_DIR}/modules"
        "${CACHE_DIR}/plugins"
        "${CACHE_DIR}/downloads"
    )
    
    for dir in "${required_dirs[@]}"; do
        if [[ ! -d "$dir" ]]; then
            mkdir -p "$dir" || {
                log_error "Failed to create directory: $dir"
                return 1
            }
            log_debug "Created directory: $dir"
        fi
    done
    
    # Set appropriate permissions
    chmod 755 "$BIN_DIR" 2>/dev/null || true
    chmod 700 "$CACHE_DIR" 2>/dev/null || true
    
    return 0
}

# Module Management (Single Responsibility)
load_module() {
    local module_name="$1"
    local module_path="${MODULES_DIR}/${module_name}.sh"
    
    # Validation
    validate_string "$module_name" 50 "^[a-zA-Z0-9_-]+$" "module_name" || {
        log_error "Invalid module name: $module_name"
        return 1
    }
    
    # Check if already loaded
    if [[ -n "${LOADED_MODULES[$module_name]:-}" ]]; then
        log_debug "Module already loaded: $module_name"
        return 0
    fi
    
    # Check if module file exists
    if [[ ! -f "$module_path" ]]; then
        log_error "Module file not found: $module_path"
        return 1
    fi
    
    # Validate module file before loading
    validate_file_path "$module_path" true "sh" || {
        log_error "Module validation failed: $module_name"
        return 1
    }
    
    # Load the module
    local start_time
    start_time=$(date +%s%3N)
    
    if source "$module_path"; then
        local end_time duration
        end_time=$(date +%s%3N)
        duration=$((end_time - start_time))
        
        LOADED_MODULES[$module_name]="$module_path"
        log_info "Module loaded successfully: $module_name"
        log_performance "module_load_$module_name" "$duration" "Path: $module_path"
        
        # Call module initialization if function exists
        if declare -f "init_${module_name}" >/dev/null; then
            "init_${module_name}" || {
                log_warning "Module initialization failed: $module_name"
            }
        fi
        
        return 0
    else
        log_error "Failed to load module: $module_name"
        return 1
    fi
}

# Load all available modules
load_all_modules() {
    if [[ ! -d "$MODULES_DIR" ]]; then
        log_warning "Modules directory not found: $MODULES_DIR"
        return 0
    fi
    
    local module_count=0
    local failed_count=0
    
    log_info "Loading framework modules from: $MODULES_DIR"
    
    # Find and load all module files
    while IFS= read -r -d '' module_file; do
        local module_name
        module_name=$(basename "$module_file" .sh)
        
        if load_module "$module_name"; then
            ((module_count++))
        else
            ((failed_count++))
        fi
    done < <(find "$MODULES_DIR" -name "*.sh" -type f -print0 2>/dev/null)
    
    FRAMEWORK_STATE["modules_loaded"]="true"
    log_info "Module loading complete: $module_count loaded, $failed_count failed"
    
    return $failed_count
}

# Plugin Management (Open/Closed Principle)
discover_plugins() {
    local search_paths plugin_paths
    
    # Get plugin search paths from config
    readarray -t search_paths < <(get_config "plugins.search_paths" "$PLUGINS_DIR" | tr ':' '\n')
    
    plugin_paths=()
    
    for search_path in "${search_paths[@]}"; do
        # Expand tilde
        search_path="${search_path/#\~/$HOME}"
        
        if [[ -d "$search_path" ]]; then
            while IFS= read -r -d '' plugin_file; do
                plugin_paths+=("$plugin_file")
            done < <(find "$search_path" -name "*.sh" -type f -print0 2>/dev/null)
        fi
    done
    
    printf '%s\n' "${plugin_paths[@]}"
}

# Load individual plugin
load_plugin() {
    local plugin_path="$1"
    local plugin_name
    plugin_name=$(basename "$plugin_path" .sh)
    
    # Validation
    validate_file_path "$plugin_path" true "sh" || {
        log_error "Plugin validation failed: $plugin_path"
        return 1
    }
    
    # Check if already loaded
    if [[ -n "${LOADED_PLUGINS[$plugin_name]:-}" ]]; then
        log_debug "Plugin already loaded: $plugin_name"
        return 0
    fi
    
    # Load plugin with error handling
    local start_time
    start_time=$(date +%s%3N)
    
    if source "$plugin_path"; then
        local end_time duration
        end_time=$(date +%s%3N)
        duration=$((end_time - start_time))
        
        LOADED_PLUGINS[$plugin_name]="$plugin_path"
        log_info "Plugin loaded successfully: $plugin_name"
        log_performance "plugin_load_$plugin_name" "$duration" "Path: $plugin_path"
        
        # Call plugin initialization if function exists
        if declare -f "init_plugin_${plugin_name}" >/dev/null; then
            "init_plugin_${plugin_name}" || {
                log_warning "Plugin initialization failed: $plugin_name"
            }
        fi
        
        return 0
    else
        log_error "Failed to load plugin: $plugin_name"
        return 1
    fi
}

# Discover and load all plugins
discover_and_load_plugins() {
    local plugin_paths plugin_count failed_count
    
    log_info "Discovering and loading plugins..."
    
    readarray -t plugin_paths < <(discover_plugins)
    plugin_count=0
    failed_count=0
    
    for plugin_path in "${plugin_paths[@]}"; do
        if [[ -n "$plugin_path" ]]; then
            if load_plugin "$plugin_path"; then
                ((plugin_count++))
            else
                ((failed_count++))
            fi
        fi
    done
    
    FRAMEWORK_STATE["plugins_loaded"]="true"
    log_info "Plugin discovery complete: $plugin_count loaded, $failed_count failed"
    
    return $failed_count
}

# Performance Monitoring (Single Responsibility)
init_performance_monitoring() {
    local enable_monitoring
    enable_monitoring=$(get_config "performance.monitoring_enabled" "true")
    
    if [[ "$enable_monitoring" != "true" ]]; then
        log_debug "Performance monitoring disabled"
        return 0
    fi
    
    # Create performance log file
    local perf_log
    perf_log=$(get_config "performance.log_file" "${CACHE_DIR}/performance.log")
    
    if [[ -n "$perf_log" ]]; then
        mkdir -p "$(dirname "$perf_log")"
        echo "# Framework Performance Log - $(date)" > "$perf_log"
        export FRAMEWORK_PERF_LOG="$perf_log"
    fi
    
    log_debug "Performance monitoring initialized"
    return 0
}

# Framework Status and Health Checks
get_framework_status() {
    local status_json
    
    # Build comprehensive status
    status_json=$(cat << EOF
{
  "framework": {
    "name": "$(get_config 'framework.name' 'AiCan Framework')",
    "version": "$(get_config 'framework.version' '1.0.0')",
    "initialized": "${FRAMEWORK_STATE[initialized]}",
    "ready": "${FRAMEWORK_STATE[ready]}"
  },
  "components": {
    "modules": {
      "loaded": ${#LOADED_MODULES[@]},
      "names": [$(printf '"%s",' "${!LOADED_MODULES[@]}" | sed 's/,$//')],
      "status": "${FRAMEWORK_STATE[modules_loaded]}"
    },
    "plugins": {
      "loaded": ${#LOADED_PLUGINS[@]},
      "names": [$(printf '"%s",' "${!LOADED_PLUGINS[@]}" | sed 's/,$//')],
      "status": "${FRAMEWORK_STATE[plugins_loaded]}"
    }
  },
  "directories": {
    "root": "$FRAMEWORK_ROOT",
    "modules": "$MODULES_DIR",
    "plugins": "$PLUGINS_DIR",
    "cache": "$CACHE_DIR"
  },
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%S.%3NZ)",
  "uptime": $(( $(date +%s) - ${FRAMEWORK_START_TIME:-$(date +%s)} )),
  "pid": $$
}
EOF
    )
    
    echo "$status_json"
}

# Framework health check
health_check() {
    local exit_code=0
    
    echo "Framework Health Check - $(date)"
    echo "================================"
    
    # Check framework state
    if [[ "${FRAMEWORK_STATE[initialized]}" != "true" ]]; then
        echo "❌ Framework not initialized"
        ((exit_code++))
    else
        echo "✅ Framework initialized"
    fi
    
    if [[ "${FRAMEWORK_STATE[ready]}" != "true" ]]; then
        echo "❌ Framework not ready"
        ((exit_code++))
    else
        echo "✅ Framework ready"
    fi
    
    # Check core directories
    local dirs=("$MODULES_DIR" "$PLUGINS_DIR" "$BIN_DIR" "$CACHE_DIR")
    for dir in "${dirs[@]}"; do
        if [[ -d "$dir" ]]; then
            echo "✅ Directory exists: $dir"
        else
            echo "❌ Directory missing: $dir"
            ((exit_code++))
        fi
    done
    
    # Check loaded components
    echo "📊 Modules loaded: ${#LOADED_MODULES[@]}"
    echo "🔌 Plugins loaded: ${#LOADED_PLUGINS[@]}"
    
    # Check configuration
    if get_config "framework.name" >/dev/null 2>&1; then
        echo "✅ Configuration accessible"
    else
        echo "❌ Configuration inaccessible"
        ((exit_code++))
    fi
    
    # Overall health status
    if [[ $exit_code -eq 0 ]]; then
        echo "✅ Overall Status: HEALTHY"
    else
        echo "❌ Overall Status: UNHEALTHY ($exit_code issues)"
    fi
    
    return $exit_code
}

# Framework cleanup and shutdown
cleanup_framework() {
    log_info "Shutting down framework..."
    
    # Call cleanup functions for loaded plugins
    for plugin_name in "${!LOADED_PLUGINS[@]}"; do
        if declare -f "cleanup_plugin_${plugin_name}" >/dev/null; then
            "cleanup_plugin_${plugin_name}" || true
        fi
    done
    
    # Call cleanup functions for loaded modules
    for module_name in "${!LOADED_MODULES[@]}"; do
        if declare -f "cleanup_${module_name}" >/dev/null; then
            "cleanup_${module_name}" || true
        fi
    done
    
    # Reset framework state
    FRAMEWORK_STATE["ready"]="false"
    FRAMEWORK_STATE["initialized"]="false"
    
    log_info "Framework shutdown complete"
}

# Framework command execution with validation
execute_framework_command() {
    local command="$1"
    shift
    local args=("$@")
    
    # Validate framework is ready
    if [[ "${FRAMEWORK_STATE[ready]}" != "true" ]]; then
        log_error "Framework not ready - please initialize first"
        return 1
    fi
    
    # Validate command
    validate_command "$command" || {
        log_error "Invalid command: $command"
        return 1
    }
    
    # Log command execution
    log_info "Executing framework command: $command"
    log_debug "Command arguments: ${args[*]}"
    
    # Execute command based on type
    case "$command" in
        "status")
            get_framework_status
            ;;
        "health")
            health_check
            ;;
        "reload")
            reload_framework
            ;;
        "cleanup")
            cleanup_framework
            ;;
        *)
            # Try to execute as module or plugin command
            if execute_module_command "$command" "${args[@]}"; then
                return 0
            elif execute_plugin_command "$command" "${args[@]}"; then
                return 0
            else
                log_error "Unknown framework command: $command"
                return 1
            fi
            ;;
    esac
}

# Module command execution
execute_module_command() {
    local command="$1"
    shift
    local args=("$@")
    
    # Check if command function exists in loaded modules
    if declare -f "module_${command}" >/dev/null; then
        "module_${command}" "${args[@]}"
        return $?
    fi
    
    return 1
}

# Plugin command execution  
execute_plugin_command() {
    local command="$1"
    shift
    local args=("$@")
    
    # Check if command function exists in loaded plugins
    if declare -f "plugin_${command}" >/dev/null; then
        "plugin_${command}" "${args[@]}"
        return $?
    fi
    
    return 1
}

# Framework reload
reload_framework() {
    log_info "Reloading framework..."
    
    # Clear loaded state
    LOADED_MODULES=()
    LOADED_PLUGINS=()
    FRAMEWORK_STATE["modules_loaded"]="false"
    FRAMEWORK_STATE["plugins_loaded"]="false"
    
    # Reload components
    load_all_modules || log_warning "Module reload had failures"
    discover_and_load_plugins || log_warning "Plugin reload had failures"
    
    log_info "Framework reload complete"
}

# Set startup time for uptime calculation
export FRAMEWORK_START_TIME=$(date +%s)

# Setup cleanup trap
trap cleanup_framework EXIT

# Interactive mode check
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    # Running directly - provide interactive interface
    echo "AiCan Terminal Automation Framework"
    echo "=================================="
    
    if [[ $# -eq 0 ]]; then
        # No arguments - interactive mode
        echo "Usage: $0 [command] [options]"
        echo ""
        echo "Commands:"
        echo "  init [config] [env]  - Initialize framework"
        echo "  status              - Show framework status"
        echo "  health              - Run health check"
        echo "  reload              - Reload modules and plugins"
        echo "  cleanup             - Cleanup and shutdown"
        echo ""
        exit 0
    fi
    
    # Execute command
    case "$1" in
        "init")
            init_framework "${2:-}" "${3:-development}"
            ;;
        *)
            # Try to initialize if not done
            if [[ "${FRAMEWORK_STATE[initialized]}" != "true" ]]; then
                init_framework
            fi
            
            execute_framework_command "$@"
            ;;
    esac
fi