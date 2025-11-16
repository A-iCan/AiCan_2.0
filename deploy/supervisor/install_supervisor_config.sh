#!/bin/bash
#
# AiCan Orchestrator Daemon - Supervisor Installation Script
#
# This script installs the AiCan Master Orchestrator Tu daemon as a supervisor program
# for production-grade persistence and auto-restart capabilities.
#
# Usage:
#   sudo ./deploy/supervisor/install_supervisor_config.sh
#
# Requirements:
#   - Supervisor installed (apt install supervisor / yum install supervisor)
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
PROGRAM_NAME="aican-orchestrator-daemon"
CONFIG_FILE="${PROGRAM_NAME}.conf"
SUPERVISOR_CONF_DIR="/etc/supervisor/conf.d"
INSTALL_DIR="/opt/aican"
AICAN_USER="aican"
AICAN_GROUP="aican"
LOG_DIR="/var/log/aican"

echo "================================================"
echo "AiCan Orchestrator Daemon - Supervisor Installation"
echo "================================================"
echo ""

# Check for root privileges
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}❌ This script must be run as root (use sudo)${NC}"
   exit 1
fi

# Check if supervisor is installed
if ! command -v supervisorctl &> /dev/null; then
    echo -e "${RED}❌ Supervisor not found. Please install it first:${NC}"
    echo -e "   Ubuntu/Debian: ${YELLOW}sudo apt install supervisor${NC}"
    echo -e "   RHEL/CentOS:   ${YELLOW}sudo yum install supervisor${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Supervisor found: $(supervisorctl version)${NC}"

# Get script directory (where this script is located)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_CONFIG_FILE="${SCRIPT_DIR}/${CONFIG_FILE}"

# Validate config file exists
if [[ ! -f "$SOURCE_CONFIG_FILE" ]]; then
    echo -e "${RED}❌ Config file not found: ${SOURCE_CONFIG_FILE}${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Found config file: ${SOURCE_CONFIG_FILE}${NC}"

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
mkdir -p "$LOG_DIR"

# Set ownership
chown -R "${AICAN_USER}:${AICAN_GROUP}" "$INSTALL_DIR/logs"
chown -R "${AICAN_USER}:${AICAN_GROUP}" "$INSTALL_DIR/.aican"
chown -R "${AICAN_USER}:${AICAN_GROUP}" "$LOG_DIR"

echo -e "${GREEN}✅ Directories created and ownership set${NC}"

# Stop program if it's already running
if supervisorctl status "$PROGRAM_NAME" &> /dev/null; then
    echo "Stopping existing program..."
    supervisorctl stop "$PROGRAM_NAME" || true
    echo -e "${GREEN}✅ Program stopped${NC}"
fi

# Copy config file to supervisor conf.d directory
echo "Installing supervisor config..."
cp "$SOURCE_CONFIG_FILE" "${SUPERVISOR_CONF_DIR}/${CONFIG_FILE}"
chmod 644 "${SUPERVISOR_CONF_DIR}/${CONFIG_FILE}"
echo -e "${GREEN}✅ Config file installed: ${SUPERVISOR_CONF_DIR}/${CONFIG_FILE}${NC}"

# Reload supervisor configuration
echo "Reloading supervisor configuration..."
supervisorctl reread
supervisorctl update
echo -e "${GREEN}✅ Supervisor configuration reloaded${NC}"

echo ""
echo "================================================"
echo -e "${GREEN}✅ Installation Complete!${NC}"
echo "================================================"
echo ""
echo "Next steps:"
echo ""
echo "1. Start the program:"
echo -e "   ${YELLOW}sudo supervisorctl start ${PROGRAM_NAME}${NC}"
echo ""
echo "2. Check program status:"
echo -e "   ${YELLOW}sudo supervisorctl status ${PROGRAM_NAME}${NC}"
echo ""
echo "3. View logs:"
echo -e "   ${YELLOW}sudo tail -f ${LOG_DIR}/orchestrator-daemon.log${NC}"
echo ""
echo "4. Stop the program:"
echo -e "   ${YELLOW}sudo supervisorctl stop ${PROGRAM_NAME}${NC}"
echo ""
echo "5. Restart the program:"
echo -e "   ${YELLOW}sudo supervisorctl restart ${PROGRAM_NAME}${NC}"
echo ""
echo "6. View all supervisor programs:"
echo -e "   ${YELLOW}sudo supervisorctl status${NC}"
echo ""

# Offer to start the program now
read -p "Would you like to start the program now? (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Starting program..."
    supervisorctl start "$PROGRAM_NAME"
    sleep 2

    # Check status
    if supervisorctl status "$PROGRAM_NAME" | grep -q "RUNNING"; then
        echo -e "${GREEN}✅ Program started successfully${NC}"
        supervisorctl status "$PROGRAM_NAME"
    else
        echo -e "${RED}❌ Program failed to start. Check logs:${NC}"
        echo -e "   ${YELLOW}sudo tail -n 50 ${LOG_DIR}/orchestrator-daemon-error.log${NC}"
    fi
fi

echo ""
echo -e "${GREEN}Installation script completed!${NC}"
