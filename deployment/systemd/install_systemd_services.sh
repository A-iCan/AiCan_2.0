#!/bin/bash
# AiCan Systemd Service Installation Script
# Purpose: Install and configure systemd services for AiCan Master Agents
# Usage: sudo ./deployment/systemd/install_systemd_services.sh [install|uninstall|status]
#
# Best Practices:
# - AWS/Google SRE patterns: Automated service installation
# - Idempotent: Can be run multiple times safely
# - Rollback support: --uninstall flag
# - Verification: Health checks after installation

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
SYSTEMD_SERVICE_DIR="/etc/systemd/system"
INSTALL_DIR="/opt/aican"
AICAN_USER="aican"
AICAN_GROUP="aican"

# Service files
SERVICES=(
    "aican-master-taa-agent.service"
    "aican-master-tu-orchestrator.service"
)
TARGET="aican-agents.target"

# Logging function
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1" >&2
}

warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

# Check if running as root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        error "This script must be run as root (use sudo)"
        exit 1
    fi
}

# Create aican user if not exists
create_user() {
    if ! id -u "${AICAN_USER}" >/dev/null 2>&1; then
        log "Creating user ${AICAN_USER}..."
        useradd -r -s /bin/bash -d "${INSTALL_DIR}" -m "${AICAN_USER}"
    else
        log "User ${AICAN_USER} already exists"
    fi
}

# Create required directories
create_directories() {
    log "Creating required directories..."
    mkdir -p "${INSTALL_DIR}/logs"
    mkdir -p "${INSTALL_DIR}/.aican"
    chown -R "${AICAN_USER}:${AICAN_GROUP}" "${INSTALL_DIR}"
    chmod 755 "${INSTALL_DIR}"
    chmod 750 "${INSTALL_DIR}/logs"
    chmod 750 "${INSTALL_DIR}/.aican"
}

# Install project files
install_project() {
    log "Installing AiCan project to ${INSTALL_DIR}..."

    # Create backup if exists
    if [[ -d "${INSTALL_DIR}" ]]; then
        warn "Existing installation found, creating backup..."
        cp -a "${INSTALL_DIR}" "${INSTALL_DIR}.backup.$(date +%Y%m%d_%H%M%S)"
    fi

    # Copy project files
    rsync -a --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' \
        "${PROJECT_ROOT}/" "${INSTALL_DIR}/"

    # Set ownership
    chown -R "${AICAN_USER}:${AICAN_GROUP}" "${INSTALL_DIR}"
}

# Install systemd service files
install_services() {
    log "Installing systemd service files..."

    for service in "${SERVICES[@]}"; do
        log "  - Installing ${service}"
        cp "${SCRIPT_DIR}/${service}" "${SYSTEMD_SERVICE_DIR}/"
        chmod 644 "${SYSTEMD_SERVICE_DIR}/${service}"
    done

    log "  - Installing ${TARGET}"
    cp "${SCRIPT_DIR}/${TARGET}" "${SYSTEMD_SERVICE_DIR}/"
    chmod 644 "${SYSTEMD_SERVICE_DIR}/${TARGET}"

    # Reload systemd
    log "Reloading systemd daemon..."
    systemctl daemon-reload
}

# Enable and start services
enable_services() {
    log "Enabling systemd services..."

    for service in "${SERVICES[@]}"; do
        log "  - Enabling ${service}"
        systemctl enable "${service}"
    done

    log "  - Enabling ${TARGET}"
    systemctl enable "${TARGET}"
}

# Start services
start_services() {
    log "Starting AiCan agent services..."

    # Start individual services
    for service in "${SERVICES[@]}"; do
        log "  - Starting ${service}"
        systemctl start "${service}"
    done

    # Give services time to initialize
    sleep 5
}

# Verify installation
verify_installation() {
    log "Verifying installation..."

    local all_good=true

    for service in "${SERVICES[@]}"; do
        if systemctl is-active --quiet "${service}"; then
            log "  ✓ ${service} is running"
        else
            error "  ✗ ${service} is NOT running"
            all_good=false
        fi
    done

    if ${all_good}; then
        log "✓ All services are running successfully!"
        log ""
        log "Service management commands:"
        log "  - Status: sudo systemctl status aican-agents.target"
        log "  - Logs: sudo journalctl -u aican-master-taa-agent.service -f"
        log "  - Stop all: sudo systemctl stop aican-agents.target"
        log "  - Restart: sudo systemctl restart aican-agents.target"
        log ""
        log "Security analysis:"
        log "  sudo systemd-analyze security aican-master-taa-agent.service"
        log "  sudo systemd-analyze security aican-master-tu-orchestrator.service"
    else
        error "Some services failed to start. Check logs with:"
        error "  sudo journalctl -xe"
        exit 1
    fi
}

# Show status
show_status() {
    log "AiCan Agent System Status:"
    echo ""

    for service in "${SERVICES[@]}"; do
        systemctl status "${service}" --no-pager || true
        echo ""
    done

    log "Resource usage:"
    systemctl show "${SERVICES[@]}" --property=MemoryCurrent,CPUUsageNSec || true
}

# Uninstall services
uninstall_services() {
    log "Uninstalling AiCan systemd services..."

    # Stop services
    for service in "${SERVICES[@]}"; do
        log "  - Stopping ${service}"
        systemctl stop "${service}" 2>/dev/null || true
    done

    # Disable services
    for service in "${SERVICES[@]}"; do
        log "  - Disabling ${service}"
        systemctl disable "${service}" 2>/dev/null || true
    done

    systemctl disable "${TARGET}" 2>/dev/null || true

    # Remove service files
    for service in "${SERVICES[@]}"; do
        log "  - Removing ${service}"
        rm -f "${SYSTEMD_SERVICE_DIR}/${service}"
    done

    rm -f "${SYSTEMD_SERVICE_DIR}/${TARGET}"

    # Reload systemd
    systemctl daemon-reload

    log "Uninstallation complete"
}

# Main installation flow
install() {
    check_root
    log "Starting AiCan systemd service installation..."

    create_user
    create_directories
    install_project
    install_services
    enable_services
    start_services
    verify_installation

    log "Installation complete!"
}

# Main script
case "${1:-install}" in
    install)
        install
        ;;
    uninstall)
        check_root
        uninstall_services
        ;;
    status)
        show_status
        ;;
    *)
        echo "Usage: $0 [install|uninstall|status]"
        exit 1
        ;;
esac
