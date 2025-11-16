#!/bin/bash
#
# AiCan Orchestrator Daemon - Systemd Installation Script
#
# This script installs the AiCan Master Orchestrator Tu daemon as a systemd service
# for production-grade persistence and auto-restart capabilities.
#
# Usage:
#   sudo ./deploy/systemd/install_systemd_service.sh
#
# Requirements:
#   - systemd installed (most modern Linux distros)
#   - Root/sudo access
#   - AiCan project installed at /opt/aican
#
# Author: CC (Claude Code)
# Date: 2025-11-16
# SOP: v25.1 Compliance
# Priority: P1 (Persistence & Scalability)
#

set -euo pipefail

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
SERVICE_NAME="aican-orchestrator-daemon"
SERVICE_FILE="${SERVICE_NAME}.service"
SYSTEMD_DIR="/etc/systemd/system"
INSTALL_DIR="/opt/aican"
AICAN_USER="aican"
AICAN_GROUP="aican"

echo "================================================"
echo "AiCan Orchestrator Daemon - Systemd Installation"
echo "================================================"
echo ""

# Check for root privileges
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}❌ This script must be run as root (use sudo)${NC}"
   exit 1
fi

# Check if systemd is available
if ! command -v systemctl &> /dev/null; then
    echo -e "${RED}❌ systemd not found. This script requires systemd.${NC}"
    exit 1
fi

# Get script directory (where this script is located)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_SERVICE_FILE="${SCRIPT_DIR}/${SERVICE_FILE}"

# Validate service file exists
if [[ ! -f "$SOURCE_SERVICE_FILE" ]]; then
    echo -e "${RED}❌ Service file not found: ${SOURCE_SERVICE_FILE}${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Found service file: ${SOURCE_SERVICE_FILE}${NC}"

# Create AiCan user if it doesn't exist
if ! id -u "$AICAN_USER" &> /dev/null; then
    echo -e "${YELLOW}⚠️  User '${AICAN_USER}' not found. Creating...${NC}"
    useradd --system --home-dir "$INSTALL_DIR" --shell /bin/bash "$AICAN_USER"
    echo -e "${GREEN}✅ User '${AICAN_USER}' created${NC}"
else
    echo -e "${GREEN}✅ User '${AICAN_USER}' already exists${NC}"
fi

# Create required directories
echo "Creating required directories..."
mkdir -p "$INSTALL_DIR/logs"
mkdir -p "$INSTALL_DIR/.aican"
mkdir -p /etc/aican

# Set ownership
chown -R "${AICAN_USER}:${AICAN_GROUP}" "$INSTALL_DIR/logs"
chown -R "${AICAN_USER}:${AICAN_GROUP}" "$INSTALL_DIR/.aican"

echo -e "${GREEN}✅ Directories created and ownership set${NC}"

# Create environment file template if it doesn't exist
ENV_FILE="/etc/aican/orchestrator.env"
if [[ ! -f "$ENV_FILE" ]]; then
    echo "Creating environment file template..."
    cat > "$ENV_FILE" << 'EOF'
# AiCan Orchestrator Daemon Environment Configuration
# Edit this file to customize environment variables

PYTHONUNBUFFERED=1
ENVIRONMENT=production
LOG_LEVEL=info

# Optional: Add API keys (use Secret Manager in production!)
# ANTHROPIC_API_KEY=your_key_here
# OPENAI_API_KEY=your_key_here
EOF
    chmod 600 "$ENV_FILE"
    echo -e "${GREEN}✅ Environment file created: ${ENV_FILE}${NC}"
    echo -e "${YELLOW}⚠️  Please edit ${ENV_FILE} to add your API keys${NC}"
else
    echo -e "${GREEN}✅ Environment file already exists: ${ENV_FILE}${NC}"
fi

# Stop service if it's already running
if systemctl is-active --quiet "$SERVICE_NAME"; then
    echo "Stopping existing service..."
    systemctl stop "$SERVICE_NAME"
    echo -e "${GREEN}✅ Service stopped${NC}"
fi

# Copy service file to systemd directory
echo "Installing service file..."
cp "$SOURCE_SERVICE_FILE" "${SYSTEMD_DIR}/${SERVICE_FILE}"
chmod 644 "${SYSTEMD_DIR}/${SERVICE_FILE}"
echo -e "${GREEN}✅ Service file installed: ${SYSTEMD_DIR}/${SERVICE_FILE}${NC}"

# Reload systemd daemon
echo "Reloading systemd daemon..."
systemctl daemon-reload
echo -e "${GREEN}✅ Systemd daemon reloaded${NC}"

# Enable service to start on boot
echo "Enabling service to start on boot..."
systemctl enable "$SERVICE_NAME"
echo -e "${GREEN}✅ Service enabled for auto-start on boot${NC}"

# Validate service file syntax
echo "Validating service file syntax..."
if systemd-analyze verify "${SYSTEMD_DIR}/${SERVICE_FILE}" 2>&1 | grep -i "error"; then
    echo -e "${RED}❌ Service file validation failed${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Service file validation passed${NC}"

echo ""
echo "================================================"
echo -e "${GREEN}✅ Installation Complete!${NC}"
echo "================================================"
echo ""
echo "Next steps:"
echo ""
echo "1. Start the service:"
echo -e "   ${YELLOW}sudo systemctl start ${SERVICE_NAME}${NC}"
echo ""
echo "2. Check service status:"
echo -e "   ${YELLOW}sudo systemctl status ${SERVICE_NAME}${NC}"
echo ""
echo "3. View logs:"
echo -e "   ${YELLOW}sudo journalctl -u ${SERVICE_NAME} -f${NC}"
echo ""
echo "4. Stop the service:"
echo -e "   ${YELLOW}sudo systemctl stop ${SERVICE_NAME}${NC}"
echo ""
echo "5. Restart the service:"
echo -e "   ${YELLOW}sudo systemctl restart ${SERVICE_NAME}${NC}"
echo ""
echo "6. Disable auto-start on boot:"
echo -e "   ${YELLOW}sudo systemctl disable ${SERVICE_NAME}${NC}"
echo ""

# Offer to start the service now
read -p "Would you like to start the service now? (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Starting service..."
    systemctl start "$SERVICE_NAME"
    sleep 2

    if systemctl is-active --quiet "$SERVICE_NAME"; then
        echo -e "${GREEN}✅ Service started successfully${NC}"
        systemctl status "$SERVICE_NAME" --no-pager
    else
        echo -e "${RED}❌ Service failed to start. Check logs:${NC}"
        echo -e "   ${YELLOW}sudo journalctl -u ${SERVICE_NAME} -n 50${NC}"
    fi
fi

echo ""
echo -e "${GREEN}Installation script completed!${NC}"
