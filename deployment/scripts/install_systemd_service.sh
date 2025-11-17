#!/bin/bash
# AiCan Master TAA Agent - systemd Service Installation Script
# Usage: sudo ./deployment/scripts/install_systemd_service.sh
# Uninstall: sudo ./deployment/scripts/install_systemd_service.sh --uninstall

set -euo pipefail

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
SERVICE_NAME="aican-master-taa-agent"
SERVICE_FILE="deployment/systemd/aican-master-taa-agent.service"
INSTALL_DIR="/opt/aican"
SERVICE_USER="aican"
SERVICE_GROUP="aican"

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}Error: This script must be run as root (use sudo)${NC}"
   exit 1
fi

# Uninstall mode
if [[ "${1:-}" == "--uninstall" ]]; then
    echo -e "${YELLOW}Uninstalling ${SERVICE_NAME} service...${NC}"

    systemctl stop ${SERVICE_NAME} 2>/dev/null || true
    systemctl disable ${SERVICE_NAME} 2>/dev/null || true
    rm -f /etc/systemd/system/${SERVICE_NAME}.service
    systemctl daemon-reload

    echo -e "${GREEN}✅ Service uninstalled successfully${NC}"
    echo ""
    echo "Note: Application files in ${INSTALL_DIR} were not removed"
    echo "To remove: sudo rm -rf ${INSTALL_DIR}"
    exit 0
fi

echo "======================================"
echo "AiCan Master TAA Agent Installation"
echo "======================================"
echo ""

# Step 1: Create service user
echo -e "${YELLOW}Step 1: Creating service user...${NC}"
if id "${SERVICE_USER}" &>/dev/null; then
    echo "User ${SERVICE_USER} already exists"
else
    useradd -r -s /bin/bash -d ${INSTALL_DIR} -m ${SERVICE_USER}
    echo -e "${GREEN}✅ Created user ${SERVICE_USER}${NC}"
fi

# Step 2: Create installation directory
echo -e "${YELLOW}Step 2: Creating installation directory...${NC}"
mkdir -p ${INSTALL_DIR}
mkdir -p ${INSTALL_DIR}/logs
mkdir -p ${INSTALL_DIR}/.aican

# Step 3: Copy application files
echo -e "${YELLOW}Step 3: Copying application files...${NC}"
if [[ ! -d "aican" ]]; then
    echo -e "${RED}Error: Must run from AiCan_2.0 repository root${NC}"
    exit 1
fi

rsync -av --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' \
    aican/ ${INSTALL_DIR}/aican/
rsync -av requirements.txt ${INSTALL_DIR}/
rsync -av .env.example ${INSTALL_DIR}/.env 2>/dev/null || true

echo -e "${GREEN}✅ Application files copied${NC}"

# Step 4: Install Python dependencies
echo -e "${YELLOW}Step 4: Installing Python dependencies...${NC}"
python3 -m pip install --upgrade pip
python3 -m pip install -r ${INSTALL_DIR}/requirements.txt
echo -e "${GREEN}✅ Dependencies installed${NC}"

# Step 5: Set permissions
echo -e "${YELLOW}Step 5: Setting file permissions...${NC}"
chown -R ${SERVICE_USER}:${SERVICE_GROUP} ${INSTALL_DIR}
chmod 755 ${INSTALL_DIR}
chmod 750 ${INSTALL_DIR}/.aican
chmod 750 ${INSTALL_DIR}/logs
echo -e "${GREEN}✅ Permissions set${NC}"

# Step 6: Install systemd service
echo -e "${YELLOW}Step 6: Installing systemd service...${NC}"
if [[ ! -f "${SERVICE_FILE}" ]]; then
    echo -e "${RED}Error: Service file not found: ${SERVICE_FILE}${NC}"
    exit 1
fi

cp ${SERVICE_FILE} /etc/systemd/system/${SERVICE_NAME}.service
systemctl daemon-reload
echo -e "${GREEN}✅ Service installed${NC}"

# Step 7: Security analysis
echo -e "${YELLOW}Step 7: Running security analysis...${NC}"
systemd-analyze security ${SERVICE_NAME}.service > /tmp/${SERVICE_NAME}-security.txt
SECURITY_SCORE=$(grep "Overall exposure level:" /tmp/${SERVICE_NAME}-security.txt | awk '{print $4}' | tr -d '()')

echo ""
echo "Security Analysis Results:"
cat /tmp/${SERVICE_NAME}-security.txt
echo ""

# Step 8: Enable and start service
echo -e "${YELLOW}Step 8: Enabling and starting service...${NC}"
systemctl enable ${SERVICE_NAME}.service
systemctl start ${SERVICE_NAME}.service

sleep 3

# Verify service status
if systemctl is-active --quiet ${SERVICE_NAME}.service; then
    echo -e "${GREEN}✅ Service is running${NC}"
else
    echo -e "${RED}❌ Service failed to start${NC}"
    echo "Check logs: journalctl -u ${SERVICE_NAME}.service -n 50"
    exit 1
fi

echo ""
echo "======================================"
echo "✅ Installation Complete"
echo "======================================"
echo ""
echo "Service Commands:"
echo "  Status:  sudo systemctl status ${SERVICE_NAME}"
echo "  Logs:    sudo journalctl -u ${SERVICE_NAME} -f"
echo "  Restart: sudo systemctl restart ${SERVICE_NAME}"
echo "  Stop:    sudo systemctl stop ${SERVICE_NAME}"
echo ""
echo "Security Score: ${SECURITY_SCORE:-N/A}"
echo "Target: < 5.0 (Lower is better)"
echo ""
echo "Next Steps:"
echo "  1. Configure environment variables in ${INSTALL_DIR}/.env"
echo "  2. Monitor logs: sudo journalctl -u ${SERVICE_NAME} -f"
echo "  3. Verify agent is processing: curl http://localhost:8080/health/ready"
echo ""
