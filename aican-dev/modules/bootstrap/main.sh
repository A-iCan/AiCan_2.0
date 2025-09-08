#!/usr/bin/env bash
# modules/bootstrap/main.sh - Bootstrap Module
# Installs Homebrew and core utilities for macOS/Linux

set -euo pipefail

# Module metadata
readonly MODULE_NAME="bootstrap"
readonly MODULE_VERSION="1.0"
readonly MODULE_DESCRIPTION="Install Homebrew and core system utilities"

# Function: module_execute
# Description: Standardized entry point required by Tu orchestrator
# Arguments: All arguments passed from orchestrator
module_execute() {
  log "INFO" "Starting bootstrap module execution..."

  # Check if Homebrew is already installed
  if command -v brew >/dev/null 2>&1; then
    log "SUCCESS" "Homebrew already installed: $(brew --version | head -1)"
    update_homebrew
  else
    log "INFO" "Installing Homebrew..."
    install_homebrew
  fi

  # Install core utilities
  install_core_utilities

  log "SUCCESS" "Bootstrap module completed"
}

# Function: install_homebrew
# Description: Install Homebrew package manager
install_homebrew() {
  local install_script_url="https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh"

  log "INFO" "Downloading and executing Homebrew installer..."

  # Download and run the official Homebrew installer
  if /bin/bash -c "$(curl -fsSL $install_script_url)"; then
    log "SUCCESS" "Homebrew installed successfully"

    # Add Homebrew to PATH for current session
    if [[ -f "/opt/homebrew/bin/brew" ]]; then
      # Apple Silicon Mac
      eval "$(/opt/homebrew/bin/brew shellenv)"
      log "INFO" "Added Apple Silicon Homebrew to PATH"
    elif [[ -f "/usr/local/bin/brew" ]]; then
      # Intel Mac
      eval "$(/usr/local/bin/brew shellenv)"
      log "INFO" "Added Intel Homebrew to PATH"
    fi
  else
    log "ERROR" "Failed to install Homebrew"
    return 1
  fi
}

# Function: update_homebrew
# Description: Update existing Homebrew installation
update_homebrew() {
  log "INFO" "Updating Homebrew..."

  if brew update; then
    log "SUCCESS" "Homebrew updated successfully"
  else
    log "WARN" "Homebrew update failed, continuing..."
  fi
}

# Function: install_core_utilities
# Description: Install essential utilities for the Tu framework
install_core_utilities() {
  local core_packages=(
    "curl"      # HTTP client
    "jq"        # JSON processor
    "git"       # Version control
    "node"      # Node.js runtime
    "python3"   # Python interpreter
    "shellcheck" # Shell script linter
  )

  log "INFO" "Installing core utilities: ${core_packages[*]}"

  for package in "${core_packages[@]}"; do
    if brew list "$package" >/dev/null 2>&1; then
      log "DEBUG" "Package already installed: $package"
    else
      log "INFO" "Installing package: $package"
      if brew install "$package"; then
        log "SUCCESS" "Installed: $package"
      else
        log "ERROR" "Failed to install: $package"
        return 1
      fi
    fi
  done

  log "SUCCESS" "All core utilities installed"
}

# Function: verify_installation
# Description: Verify that all required tools are available
verify_installation() {
  local required_tools=("brew" "curl" "jq" "git" "node" "python3" "shellcheck")
  local missing_tools=()

  for tool in "${required_tools[@]}"; do
    if ! command -v "$tool" >/dev/null 2>&1; then
      missing_tools+=("$tool")
    fi
  done

  if [[ ${#missing_tools[@]} -gt 0 ]]; then
    log "ERROR" "Missing required tools after installation:"
    for tool in "${missing_tools[@]}"; do
      log "ERROR" "  $tool"
    done
    return 1
  fi

  log "SUCCESS" "All required tools verified and available"
  return 0
}

# Module self-test function
module_test() {
  log "INFO" "Running bootstrap module self-test..."
  verify_installation
}

# Export functions for potential direct module testing
export -f module_execute module_test
