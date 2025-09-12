#!/usr/bin/env bash
# Homebrew Integration Module - SOLID compliant
# Single Responsibility: Homebrew package management for macOS automation
# Follows Apple development guidelines and Homebrew best practices

set -euo pipefail

# Module Dependencies (Dependency Inversion Principle)
if [[ -z "${CORE_DIR:-}" ]]; then
    CORE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../core" && pwd)"
fi

source "${CORE_DIR}/logging.sh" 2>/dev/null || {
    echo "[ERROR] Failed to load logging dependency" >&2
    return 1
}

source "${CORE_DIR}/validation.sh" 2>/dev/null || {
    echo "[ERROR] Failed to load validation dependency" >&2
    return 1
}

# Homebrew Configuration
declare -r HOMEBREW_PREFIX="${HOMEBREW_PREFIX:-/opt/homebrew}"
declare -r HOMEBREW_REPOSITORY="${HOMEBREW_REPOSITORY:-/opt/homebrew}"
declare -r HOMEBREW_CELLAR="${HOMEBREW_CELLAR:-/opt/homebrew/Cellar}"

# Module state
declare -A HOMEBREW_CACHE=()
declare -g HOMEBREW_INITIALIZED=false
declare -g HOMEBREW_PARALLEL_JOBS=4

# Homebrew Interface (Interface Segregation Principle)
init_homebrew() {
    log_info "Initializing Homebrew integration module"
    
    # Load configuration
    HOMEBREW_PARALLEL_JOBS=$(get_config "homebrew.parallel_jobs" "4")
    local auto_install
    auto_install=$(get_config "homebrew.auto_install" "true")
    local update_on_run
    update_on_run=$(get_config "homebrew.update_on_run" "false")
    
    # Check if Homebrew is installed
    if ! command -v brew &> /dev/null; then
        if [[ "$auto_install" == "true" ]]; then
            log_info "Homebrew not found - installing automatically"
            install_homebrew || {
                log_error "Homebrew installation failed"
                return 1
            }
        else
            log_error "Homebrew not found and auto-install is disabled"
            return 1
        fi
    fi
    
    # Validate Homebrew installation
    validate_homebrew_installation || {
        log_error "Homebrew validation failed"
        return 1
    }
    
    # Optional update
    if [[ "$update_on_run" == "true" ]]; then
        log_info "Updating Homebrew as configured"
        update_homebrew || log_warning "Homebrew update failed - continuing anyway"
    fi
    
    # Initialize package cache
    refresh_package_cache || log_warning "Failed to refresh package cache"
    
    HOMEBREW_INITIALIZED=true
    log_info "Homebrew integration initialized successfully"
    
    return 0
}

# Homebrew Installation (Single Responsibility)
install_homebrew() {
    log_info "Installing Homebrew..."
    
    # Security check for installation script
    local install_url="https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh"
    
    validate_url "$install_url" "https" "raw.githubusercontent.com" || {
        log_security "Homebrew install URL validation failed" "high" "URL: $install_url"
        return 1
    }
    
    # Download and verify installation script
    local install_script
    install_script=$(mktemp) || {
        log_error "Failed to create temporary file for install script"
        return 1
    }
    
    trap "rm -f '$install_script'" EXIT
    
    if curl -fsSL "$install_url" -o "$install_script"; then
        log_debug "Homebrew install script downloaded"
    else
        log_error "Failed to download Homebrew install script"
        return 1
    fi
    
    # Basic security scan of install script
    if grep -q "sudo\|rm -rf\|curl.*|.*sh" "$install_script"; then
        log_warning "Install script contains potentially dangerous commands - manual review recommended"
    fi
    
    # Execute installation
    log_info "Running Homebrew installation script..."
    if /bin/bash "$install_script"; then
        log_info "Homebrew installation completed"
        
        # Add to PATH for current session
        if [[ -f "/opt/homebrew/bin/brew" ]]; then
            export PATH="/opt/homebrew/bin:$PATH"
        elif [[ -f "/usr/local/bin/brew" ]]; then
            export PATH="/usr/local/bin:$PATH"
        fi
        
        return 0
    else
        log_error "Homebrew installation failed"
        return 1
    fi
}

# Homebrew Validation (Single Responsibility)
validate_homebrew_installation() {
    log_debug "Validating Homebrew installation"
    
    # Check brew command exists
    if ! command -v brew &> /dev/null; then
        log_error "brew command not found in PATH"
        return 1
    fi
    
    # Check brew doctor for issues
    local doctor_output
    if doctor_output=$(brew doctor 2>&1); then
        log_debug "brew doctor check passed"
    else
        log_warning "brew doctor found issues: $doctor_output"
        # Don't fail on doctor warnings, just log them
    fi
    
    # Check basic brew functionality
    if brew --version >/dev/null 2>&1; then
        log_debug "Homebrew version check passed"
    else
        log_error "Homebrew version check failed"
        return 1
    fi
    
    # Check repository access
    if brew tap >/dev/null 2>&1; then
        log_debug "Homebrew tap access verified"
    else
        log_warning "Homebrew tap access issues detected"
    fi
    
    return 0
}

# Package Management (Single Responsibility)
install_package() {
    local package="$1"
    local options="${2:-}"
    local force_reinstall="${3:-false}"
    
    # Validation
    validate_homebrew_formula "$package" || {
        log_error "Invalid package name: $package"
        return 1
    }
    
    ensure_homebrew_ready || return 1
    
    log_info "Installing Homebrew package: $package"
    
    # Check if already installed (unless force reinstall)
    if [[ "$force_reinstall" != "true" ]] && is_package_installed "$package"; then
        log_info "Package already installed: $package"
        return 0
    fi
    
    # Construct install command
    local install_cmd="brew install"
    if [[ -n "$options" ]]; then
        install_cmd="$install_cmd $options"
    fi
    install_cmd="$install_cmd $package"
    
    # Security validation of command
    validate_command "$install_cmd" || {
        log_security "Package install command validation failed" "medium" "Command: $install_cmd"
        return 1
    }
    
    # Execute installation with timeout and logging
    local start_time
    start_time=$(date +%s%3N)
    
    log_debug "Executing: $install_cmd"
    
    if timeout 300 $install_cmd; then
        local end_time duration
        end_time=$(date +%s%3N)
        duration=$((end_time - start_time))
        
        log_performance "homebrew_install_$package" "$duration" "Options: $options"
        log_info "Successfully installed: $package"
        
        # Update cache
        HOMEBREW_CACHE["installed_$package"]="true"
        
        return 0
    else
        log_error "Failed to install package: $package"
        return 1
    fi
}

# Bulk package installation with parallel processing
install_packages() {
    local packages=("$@")
    local failed_packages=()
    local success_count=0
    
    if [[ ${#packages[@]} -eq 0 ]]; then
        log_warning "No packages specified for installation"
        return 0
    fi
    
    log_info "Installing ${#packages[@]} packages in parallel (jobs: $HOMEBREW_PARALLEL_JOBS)"
    
    # Create temporary file for tracking results
    local results_file
    results_file=$(mktemp) || {
        log_error "Failed to create temporary results file"
        return 1
    }
    trap "rm -f '$results_file'" EXIT
    
    # Function for parallel execution
    install_package_worker() {
        local pkg="$1"
        local results_file="$2"
        
        if install_package "$pkg"; then
            echo "success:$pkg" >> "$results_file"
        else
            echo "failure:$pkg" >> "$results_file"
        fi
    }
    
    # Export function for parallel execution
    export -f install_package_worker
    export -f install_package
    export -f validate_homebrew_formula
    export -f log_info
    export -f log_error
    
    # Execute installations in parallel
    printf '%s\n' "${packages[@]}" | \
        xargs -n 1 -P "$HOMEBREW_PARALLEL_JOBS" -I {} \
        bash -c 'install_package_worker "$@"' _ {} "$results_file"
    
    # Process results
    if [[ -f "$results_file" ]]; then
        while IFS=: read -r status package; do
            case "$status" in
                "success")
                    ((success_count++))
                    ;;
                "failure")
                    failed_packages+=("$package")
                    ;;
            esac
        done < "$results_file"
    fi
    
    # Report results
    log_info "Package installation complete: $success_count succeeded, ${#failed_packages[@]} failed"
    
    if [[ ${#failed_packages[@]} -gt 0 ]]; then
        log_error "Failed packages: ${failed_packages[*]}"
        return 1
    fi
    
    return 0
}

# Package status checking
is_package_installed() {
    local package="$1"
    
    # Check cache first
    if [[ -n "${HOMEBREW_CACHE["installed_$package"]:-}" ]]; then
        [[ "${HOMEBREW_CACHE["installed_$package"]}" == "true" ]]
        return $?
    fi
    
    # Check with brew list
    if brew list --formula -1 2>/dev/null | grep -q "^${package}$"; then
        HOMEBREW_CACHE["installed_$package"]="true"
        return 0
    elif brew list --cask -1 2>/dev/null | grep -q "^${package}$"; then
        HOMEBREW_CACHE["installed_$package"]="true"
        return 0
    else
        HOMEBREW_CACHE["installed_$package"]="false"
        return 1
    fi
}

# Package information retrieval
get_package_info() {
    local package="$1"
    local format="${2:-text}"
    
    validate_homebrew_formula "$package" || {
        log_error "Invalid package name: $package"
        return 1
    }
    
    ensure_homebrew_ready || return 1
    
    case "$format" in
        "json")
            brew info --json=v1 "$package" 2>/dev/null | jq '.[0]'
            ;;
        "yaml")
            brew info --json=v1 "$package" 2>/dev/null | jq '.[0]' | yq eval -P '.'
            ;;
        *)
            brew info "$package" 2>/dev/null
            ;;
    esac
}

# Package search
search_packages() {
    local query="$1"
    local limit="${2:-20}"
    
    validate_string "$query" 100 "" "search_query" || {
        log_error "Invalid search query: $query"
        return 1
    }
    
    ensure_homebrew_ready || return 1
    
    log_debug "Searching for packages matching: $query"
    
    # Search both formulae and casks
    {
        brew search "$query" 2>/dev/null | head -n "$limit"
        brew search --cask "$query" 2>/dev/null | head -n "$limit"
    } | sort | uniq
}

# Homebrew maintenance
update_homebrew() {
    ensure_homebrew_ready || return 1
    
    log_info "Updating Homebrew..."
    
    local start_time
    start_time=$(date +%s%3N)
    
    if timeout 300 brew update; then
        local end_time duration
        end_time=$(date +%s%3N)
        duration=$((end_time - start_time))
        
        log_performance "homebrew_update" "$duration"
        log_info "Homebrew updated successfully"
        
        # Clear cache after update
        HOMEBREW_CACHE=()
        
        return 0
    else
        log_error "Homebrew update failed"
        return 1
    fi
}

upgrade_packages() {
    ensure_homebrew_ready || return 1
    
    log_info "Upgrading all Homebrew packages..."
    
    local start_time
    start_time=$(date +%s%3N)
    
    if timeout 600 brew upgrade; then
        local end_time duration
        end_time=$(date +%s%3N)
        duration=$((end_time - start_time))
        
        log_performance "homebrew_upgrade_all" "$duration"
        log_info "All packages upgraded successfully"
        
        # Clear cache after upgrade
        HOMEBREW_CACHE=()
        
        return 0
    else
        log_error "Package upgrade failed"
        return 1
    fi
}

# Package cache management
refresh_package_cache() {
    log_debug "Refreshing Homebrew package cache"
    
    if ! command -v brew &> /dev/null; then
        log_warning "Homebrew not available - cannot refresh cache"
        return 1
    fi
    
    # Clear existing cache
    HOMEBREW_CACHE=()
    
    # Pre-populate cache with installed packages
    local installed_packages
    if installed_packages=$(brew list --formula -1 2>/dev/null); then
        while IFS= read -r package; do
            HOMEBREW_CACHE["installed_$package"]="true"
        done <<< "$installed_packages"
    fi
    
    if installed_packages=$(brew list --cask -1 2>/dev/null); then
        while IFS= read -r package; do
            HOMEBREW_CACHE["installed_$package"]="true"
        done <<< "$installed_packages"
    fi
    
    log_debug "Package cache refreshed with ${#HOMEBREW_CACHE[@]} entries"
    return 0
}

# Security and compliance
audit_packages() {
    ensure_homebrew_ready || return 1
    
    log_info "Running Homebrew security audit..."
    
    local audit_output vulnerabilities_found
    
    if audit_output=$(brew audit --strict --online 2>&1); then
        log_info "Package audit completed successfully"
        log_debug "Audit output: $audit_output"
        vulnerabilities_found=0
    else
        log_warning "Package audit found issues"
        log_security "Homebrew audit found issues" "medium" "Output: $audit_output"
        
        # Count vulnerabilities (basic heuristic)
        vulnerabilities_found=$(echo "$audit_output" | grep -c "vulnerability\|security\|CVE" || echo 0)
    fi
    
    # Generate audit report
    local audit_report
    audit_report=$(cat << EOF
{
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%S.%3NZ)",
  "vulnerabilities_found": $vulnerabilities_found,
  "audit_passed": $([ $vulnerabilities_found -eq 0 ] && echo "true" || echo "false"),
  "details": $(echo "$audit_output" | jq -Rs .)
}
EOF
    )
    
    echo "$audit_report"
    return $vulnerabilities_found
}

# Utility functions
ensure_homebrew_ready() {
    if [[ "$HOMEBREW_INITIALIZED" != "true" ]]; then
        log_warning "Homebrew module not initialized - initializing now"
        init_homebrew || {
            log_error "Failed to initialize Homebrew module"
            return 1
        }
    fi
    
    return 0
}

get_homebrew_status() {
    local status_json
    
    # Build comprehensive status
    status_json=$(cat << EOF
{
  "module": "homebrew",
  "initialized": $HOMEBREW_INITIALIZED,
  "brew_available": $(command -v brew &> /dev/null && echo "true" || echo "false"),
  "homebrew_prefix": "$HOMEBREW_PREFIX",
  "cache_entries": ${#HOMEBREW_CACHE[@]},
  "parallel_jobs": $HOMEBREW_PARALLEL_JOBS,
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%S.%3NZ)"
}
EOF
    )
    
    echo "$status_json"
}

# Module command interface for framework integration
module_homebrew() {
    local subcommand="$1"
    shift
    
    case "$subcommand" in
        "install")
            install_packages "$@"
            ;;
        "search")
            search_packages "$@"
            ;;
        "info")
            get_package_info "$@"
            ;;
        "update")
            update_homebrew
            ;;
        "upgrade")
            upgrade_packages
            ;;
        "audit")
            audit_packages
            ;;
        "status")
            get_homebrew_status
            ;;
        *)
            log_error "Unknown homebrew subcommand: $subcommand"
            return 1
            ;;
    esac
}

# Cleanup function
cleanup_homebrew() {
    log_debug "Cleaning up Homebrew module"
    HOMEBREW_CACHE=()
    HOMEBREW_INITIALIZED=false
}

# Module self-test
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    echo "🍺 Homebrew Integration Module Test"
    echo "=================================="
    
    # Initialize logging for testing
    if [[ -f "${CORE_DIR}/logging.sh" ]]; then
        init_logging
    fi
    
    # Test module initialization
    if init_homebrew; then
        echo "✅ Module initialization successful"
    else
        echo "❌ Module initialization failed"
        exit 1
    fi
    
    # Test basic functionality
    echo ""
    echo "Module Status:"
    get_homebrew_status | jq '.'
    
    echo ""
    echo "Testing package search..."
    if search_packages "git" 5; then
        echo "✅ Package search working"
    else
        echo "❌ Package search failed"
    fi
    
    echo ""
    echo "🍺 Homebrew module test completed"
fi