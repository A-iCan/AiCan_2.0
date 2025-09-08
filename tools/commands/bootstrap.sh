#!/usr/bin/env bash
# Description: Sets up the macOS environment (Homebrew, Mise, Runtimes, Bats).

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/../lib/_init.sh"

main() {
  log::info "Starting environment bootstrap..."

  if ! command_exists brew; then
    die "Homebrew not found. Please install it from https://brew.sh/"
  fi

  log::info "Installing system dependencies and testing tools (Brewfile)..."
  brew bundle --file="${NEXUS_ROOT}/Brewfile" || die "Brew bundle install failed."

  log::info "Installing language runtimes (Mise)..."
  # Installs tools defined in .mise.toml
  mise install || die "Mise install failed."

  # New: Install Python dependencies
  log::info "Installing Python dependencies (requirements.txt)..."
  if [ -f "${NEXUS_ROOT}/tools/requirements.txt" ]; then
    # _init.sh ensures Mise is activated, so the correct python version is used
    if command_exists python3; then
        # Use the python3 managed by Mise
        python3 -m pip install -r "${NEXUS_ROOT}/tools/requirements.txt" || die "Python dependency install failed."
    else
        log::warn "Python 3 not found after Mise install, skipping dependency installation."
    fi
  fi

  log::success "Bootstrap complete. Environment is ready."
}

main "$@"
