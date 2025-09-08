#!/usr/bin/env bash
# modules/bootstrap/config.sh - Bootstrap Module Configuration

# Module configuration
export BOOTSTRAP_BREW_INSTALL_URL="https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh"
export BOOTSTRAP_REQUIRED_TOOLS=("brew" "curl" "jq" "git" "node" "python3" "shellcheck")
export BOOTSTRAP_CORE_PACKAGES=("curl" "jq" "git" "node" "python3" "shellcheck")

# Logging configuration
export BOOTSTRAP_LOG_LEVEL="${TU_LOG_LEVEL:-INFO}"
export BOOTSTRAP_DRY_RUN="${TU_DRY_RUN:-false}"
