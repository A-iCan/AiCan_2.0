#!/usr/bin/env bash
# 🐧 PM2 Linux/systemd Startup Configuration for AiCan Dev Platform
# Optimized for Ubuntu, Debian, CentOS, RHEL, and other systemd-based distributions

set -euo pipefail

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
RED='\033[0;31m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

PLATFORM_ROOT="/Users/nguythe/AiCan_2.0/aican-dev"  # Adjust for Linux deployment
STARTUP_LOG="$PLATFORM_ROOT/logs/pm2-startup-linux.log"

# Detect Linux distribution
detect_distro() {
    if [[ -f /etc/os-release ]]; then
        . /etc/os-release
        echo "$ID"
    else
        echo "unknown"
    fi
}

DISTRO=$(detect_distro)

echo -e "${BLUE}🐧 AiCan Dev Platform - PM2 Linux/systemd Startup Configuration${NC}"
echo "=================================================================="
echo -e "${YELLOW}Detected Distribution: $DISTRO${NC}"

# Create logs directory if it doesn't exist
mkdir -p "$PLATFORM_ROOT/logs"

# Function to log actions
log_action() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$STARTUP_LOG"
}

# Check if systemd is available
if ! command -v systemctl >/dev/null 2>&1; then
    echo -e "${RED}❌ systemd not available. This script requires systemd.${NC}"
    echo -e "${YELLOW}💡 For non-systemd systems, use traditional init scripts.${NC}"
    exit 1
fi

# Check if PM2 is installed
if ! command -v pm2 >/dev/null 2>&1; then
    echo -e "${YELLOW}📦 Installing PM2...${NC}"
    case "$DISTRO" in
        ubuntu|debian)
            curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash -
            sudo apt-get install -y nodejs
            ;;
        centos|rhel|fedora)
            curl -fsSL https://rpm.nodesource.com/setup_lts.x | sudo bash -
            sudo dnf install -y nodejs || sudo yum install -y nodejs
            ;;
        *)
            echo -e "${YELLOW}⚠️  Please install Node.js manually for your distribution${NC}"
            ;;
    esac

    sudo npm install -g pm2
    log_action "PM2 installed for $DISTRO"
fi

echo -e "${YELLOW}📋 Current PM2 status:${NC}"
pm2 list || echo "No processes currently managed by PM2"

echo
echo -e "${YELLOW}🔧 Step 1: Configuring PM2 systemd startup...${NC}"
log_action "Configuring PM2 systemd startup for $DISTRO"

# Generate systemd startup configuration
STARTUP_OUTPUT=$(pm2 startup systemd 2>&1)
echo "$STARTUP_OUTPUT"

# Extract the systemd command
STARTUP_CMD=$(echo "$STARTUP_OUTPUT" | grep -E "sudo.*pm2.*startup" | head -1)

if [[ -z "$STARTUP_CMD" ]]; then
    echo -e "${RED}❌ Could not extract startup command. Trying manual configuration...${NC}"

    # Manual systemd service creation
    SERVICE_FILE="/etc/systemd/system/pm2-$USER.service"

    cat << EOF | sudo tee "$SERVICE_FILE"
[Unit]
Description=PM2 process manager for AiCan Dev Platform
Documentation=https://pm2.keymetrics.io/
After=network.target

[Service]
Type=forking
User=$USER
LimitNOFILE=infinity
LimitNPROC=infinity
LimitCORE=infinity
Environment=PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/games:/usr/local/games:/snap/bin
Environment=PM2_HOME=$HOME/.pm2
PIDFile=$HOME/.pm2/pm2.pid
Restart=on-failure

ExecStart=/usr/local/bin/pm2 resurrect
ExecReload=/usr/local/bin/pm2 reload all
ExecStop=/usr/local/bin/pm2 kill

[Install]
WantedBy=multi-user.target
EOF

    sudo systemctl daemon-reload
    sudo systemctl enable pm2-$USER.service

    echo -e "${GREEN}✅ Manual systemd service created${NC}"
    log_action "Manual systemd service created for PM2"
else
    echo
    echo -e "${PURPLE}🔐 Executing startup command:${NC}"
    echo -e "${BLUE}$STARTUP_CMD${NC}"
    log_action "Executing startup command: $STARTUP_CMD"

    if eval "$STARTUP_CMD"; then
        echo -e "${GREEN}✅ PM2 systemd service configured${NC}"
        log_action "PM2 systemd service configured successfully"
    else
        echo -e "${RED}❌ Failed to configure PM2 systemd service${NC}"
        log_action "ERROR: Failed to configure PM2 systemd service"
        exit 1
    fi
fi

echo
echo -e "${YELLOW}💾 Step 2: Saving current process list...${NC}"
log_action "Saving current PM2 process list"

if pm2 save; then
    echo -e "${GREEN}✅ Process list saved${NC}"
    log_action "PM2 process list saved successfully"
else
    echo -e "${YELLOW}⚠️  No processes to save${NC}"
    log_action "WARNING: No processes to save"
fi

echo
echo -e "${YELLOW}⚙️  Step 3: Optimizing systemd service...${NC}"
log_action "Applying Linux/systemd optimizations"

# Create systemd override directory
SERVICE_OVERRIDE_DIR="/etc/systemd/system/pm2-$USER.service.d"
sudo mkdir -p "$SERVICE_OVERRIDE_DIR"

# Create optimization override file
cat << EOF | sudo tee "$SERVICE_OVERRIDE_DIR/optimization.conf"
[Service]
# Resource limits for enterprise workloads
LimitNOFILE=1048576
LimitNPROC=1048576
LimitCORE=infinity

# Memory and CPU optimization
MemoryAccounting=true
CPUAccounting=true

# Restart policies for high availability
Restart=always
RestartSec=10s
StartLimitInterval=0

# Environment optimization
Environment=NODE_ENV=production
Environment=PM2_HOME=$HOME/.pm2

# Security hardening
PrivateTmp=true
ProtectSystem=strict
ProtectHome=read-only
ReadWritePaths=$HOME/.pm2 $PLATFORM_ROOT

# Performance optimization
Nice=-10
IOSchedulingClass=1
IOSchedulingPriority=4
EOF

echo -e "${GREEN}✅ Systemd optimizations applied${NC}"
log_action "Systemd optimizations applied"

# Reload systemd configuration
sudo systemctl daemon-reload

echo
echo -e "${YELLOW}🔍 Step 4: Verification and testing...${NC}"
log_action "Performing systemd service verification"

# Check service status
echo -e "${BLUE}Systemd service status:${NC}"
sudo systemctl status pm2-$USER.service --no-pager || true

# Test service start/stop
echo -e "${YELLOW}Testing service operations...${NC}"
sudo systemctl stop pm2-$USER.service 2>/dev/null || true
sleep 2
sudo systemctl start pm2-$USER.service

if sudo systemctl is-active pm2-$USER.service >/dev/null; then
    echo -e "${GREEN}✅ Systemd service is active${NC}"
    log_action "Systemd service verified active"
else
    echo -e "${YELLOW}⚠️  Service may not be fully active yet${NC}"
    log_action "WARNING: Service activation pending"
fi

# Create Linux-specific verification script
cat > "$PLATFORM_ROOT/platform/scripts/verify-startup-linux.sh" << 'VERIFY_EOF'
#!/usr/bin/env bash
# Linux systemd verification script

echo "🐧 PM2 Linux Startup Verification"
echo "================================="
echo "Timestamp: $(date)"
echo "Distribution: $(lsb_release -d 2>/dev/null | cut -f2 || echo 'Unknown')"
echo

echo "Systemd Service Status:"
sudo systemctl status pm2-$USER.service --no-pager

echo
echo "PM2 Process Status:"
pm2 list

echo
echo "System Resources:"
free -h
echo "Load Average: $(uptime | awk '{print $NF}')"

echo
echo "Agent Health Check:"
for port in 8101 8102 8104 8105 8106; do
    echo -n "Port $port: "
    timeout 5 bash -c "curl -s http://localhost:$port/health" >/dev/null 2>&1 && echo "✅ OK" || echo "❌ DOWN"
done

echo
echo "Service Logs (last 10 lines):"
sudo journalctl -u pm2-$USER.service -n 10 --no-pager
VERIFY_EOF

chmod +x "$PLATFORM_ROOT/platform/scripts/verify-startup-linux.sh"

# Create monitoring script for systemd
cat > "$PLATFORM_ROOT/platform/scripts/monitor-systemd.sh" << 'MONITOR_EOF'
#!/usr/bin/env bash
# Continuous monitoring for PM2 systemd service

watch -n 5 "
echo '🔍 AiCan Dev Platform - systemd Monitoring'
echo '======================================='
echo
echo 'Service Status:'
systemctl is-active pm2-$USER.service
echo
echo 'PM2 Processes:'
pm2 list | head -10
echo
echo 'System Load:'
uptime
echo
echo 'Memory Usage:'
free -h | head -2
echo
echo 'Last Service Events:'
journalctl -u pm2-$USER.service -n 3 --no-pager -o short
"
MONITOR_EOF

chmod +x "$PLATFORM_ROOT/platform/scripts/monitor-systemd.sh"

echo
echo -e "${GREEN}🎉 PM2 Linux/systemd Startup Configuration Complete!${NC}"
echo "========================================================="
echo
echo -e "${PURPLE}📋 Summary:${NC}"
echo -e "  ✅ PM2 systemd service configured and enabled"
echo -e "  ✅ Process list saved for automatic resurrection"
echo -e "  ✅ Resource limits and optimizations applied"
echo -e "  ✅ Security hardening implemented"
echo -e "  ✅ Verification and monitoring scripts created"
echo
echo -e "${BLUE}🧪 Testing Commands:${NC}"
echo -e "  • ${YELLOW}Restart test:${NC} sudo systemctl restart pm2-$USER.service"
echo -e "  • ${YELLOW}Status check:${NC} sudo systemctl status pm2-$USER.service"
echo -e "  • ${YELLOW}Full verification:${NC} ./platform/scripts/verify-startup-linux.sh"
echo -e "  • ${YELLOW}Live monitoring:${NC} ./platform/scripts/monitor-systemd.sh"
echo
echo -e "${BLUE}📊 Service Management:${NC}"
echo -e "  • ${YELLOW}Enable:${NC} sudo systemctl enable pm2-$USER.service"
echo -e "  • ${YELLOW}Disable:${NC} sudo systemctl disable pm2-$USER.service"
echo -e "  • ${YELLOW}Logs:${NC} sudo journalctl -u pm2-$USER.service -f"
echo -e "  • ${YELLOW}Reload:${NC} sudo systemctl daemon-reload"
echo
echo -e "${GREEN}🚀 Enterprise-grade PM2 startup configured for Linux!${NC}"
echo -e "${BLUE}Target availability: 99.9% uptime${NC}"

log_action "PM2 Linux/systemd startup configuration completed successfully"
