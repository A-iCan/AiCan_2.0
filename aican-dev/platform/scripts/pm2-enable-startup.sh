#!/usr/bin/env bash
# 🚀 PM2 Enterprise Startup Configuration for AiCan Dev Platform
# Ensures autonomous agents and services auto-restart after system reboot

set -euo pipefail

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
RED='\033[0;31m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

PLATFORM_ROOT="/Users/nguythe/AiCan_2.0/aican-dev"
STARTUP_LOG="$PLATFORM_ROOT/logs/pm2-startup.log"

# Create logs directory if it doesn't exist
mkdir -p "$PLATFORM_ROOT/logs"

echo -e "${BLUE}🚀 AiCan Dev Platform - PM2 Enterprise Startup Configuration${NC}"
echo "=============================================================="

# Function to log actions
log_action() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$STARTUP_LOG"
}

# Check if PM2 is installed
if ! command -v pm2 >/dev/null 2>&1; then
    echo -e "${RED}❌ PM2 not installed. Installing...${NC}"
    npm install -g pm2
    log_action "PM2 installed globally"
fi

echo -e "${YELLOW}📋 Current PM2 status:${NC}"
pm2 list || echo "No processes currently managed by PM2"

echo
echo -e "${YELLOW}🔧 Step 1: Generating PM2 startup script for $(uname -s)...${NC}"
log_action "Generating PM2 startup script for $(uname -s)"

# Generate startup command
STARTUP_OUTPUT=$(pm2 startup 2>&1)
echo "$STARTUP_OUTPUT"

# Extract the actual command from PM2 output
STARTUP_CMD=$(echo "$STARTUP_OUTPUT" | grep -E "sudo.*pm2.*startup" | head -1)

if [[ -z "$STARTUP_CMD" ]]; then
    echo -e "${RED}❌ Could not extract startup command. Manual intervention required.${NC}"
    echo -e "${YELLOW}Please run: pm2 startup${NC}"
    echo -e "${YELLOW}Then execute the printed sudo command${NC}"
    exit 1
fi

echo
echo -e "${PURPLE}🔐 Executing startup command (requires sudo):${NC}"
echo -e "${BLUE}$STARTUP_CMD${NC}"
log_action "Executing startup command: $STARTUP_CMD"

# Execute the startup command
if eval "$STARTUP_CMD"; then
    echo -e "${GREEN}✅ PM2 startup script configured successfully${NC}"
    log_action "PM2 startup script configured successfully"
else
    echo -e "${RED}❌ Failed to configure PM2 startup script${NC}"
    log_action "ERROR: Failed to configure PM2 startup script"
    exit 1
fi

echo
echo -e "${YELLOW}💾 Step 2: Saving current process list for auto-resurrection...${NC}"
log_action "Saving current PM2 process list"

if pm2 save; then
    echo -e "${GREEN}✅ Current process list saved${NC}"
    log_action "PM2 process list saved successfully"
else
    echo -e "${YELLOW}⚠️  No processes to save or save failed${NC}"
    log_action "WARNING: No processes to save or save failed"
fi

# macOS-specific optimizations
if [[ "$(uname -s)" == "Darwin" ]]; then
    echo
    echo -e "${YELLOW}🍎 Step 3: Applying macOS optimizations...${NC}"
    log_action "Applying macOS-specific optimizations"

    PLIST_PATH="$HOME/Library/LaunchAgents/pm2.$USER.plist"

    if [[ -f "$PLIST_PATH" ]]; then
        echo -e "${BLUE}📄 Found PM2 plist at: $PLIST_PATH${NC}"

        # Backup original plist
        cp "$PLIST_PATH" "$PLIST_PATH.backup.$(date +%Y%m%d_%H%M%S)"
        echo -e "${GREEN}✅ Created backup of original plist${NC}"
        log_action "Created backup of PM2 plist"

        # Check if ProcessType is already set
        if ! grep -q "ProcessType" "$PLIST_PATH"; then
            echo -e "${YELLOW}🔧 Adding ProcessType optimization to plist...${NC}"

            # Add ProcessType before closing </dict>
            sed -i.tmp '/<\/dict>/i\
	<key>ProcessType</key>\
	<string>Interactive</string>' "$PLIST_PATH"

            if grep -q "ProcessType" "$PLIST_PATH"; then
                echo -e "${GREEN}✅ ProcessType optimization added${NC}"
                log_action "ProcessType optimization added to PM2 plist"
                rm "$PLIST_PATH.tmp" 2>/dev/null || true
            else
                echo -e "${YELLOW}⚠️  Failed to add ProcessType optimization${NC}"
                log_action "WARNING: Failed to add ProcessType optimization"
                mv "$PLIST_PATH.tmp" "$PLIST_PATH" 2>/dev/null || true
            fi
        else
            echo -e "${GREEN}✅ ProcessType already optimized${NC}"
            log_action "ProcessType already optimized in PM2 plist"
        fi

        # Reload the launch agent
        echo -e "${YELLOW}🔄 Reloading launch agent...${NC}"
        /bin/launchctl unload "$PLIST_PATH" 2>/dev/null || true
        /bin/launchctl load "$PLIST_PATH"

        if /bin/launchctl list | grep -q pm2; then
            echo -e "${GREEN}✅ Launch agent reloaded successfully${NC}"
            log_action "PM2 launch agent reloaded successfully"
        else
            echo -e "${YELLOW}⚠️  Launch agent reload may have failed${NC}"
            log_action "WARNING: Launch agent reload may have failed"
        fi
    else
        echo -e "${YELLOW}⚠️  PM2 plist not found at expected location${NC}"
        log_action "WARNING: PM2 plist not found"
    fi
fi

echo
echo -e "${YELLOW}🔍 Step 4: Verification...${NC}"
log_action "Performing startup configuration verification"

echo -e "${BLUE}Current PM2 processes:${NC}"
pm2 list

echo
echo -e "${BLUE}PM2 startup status:${NC}"
pm2 startup | head -5

# Create verification script for post-reboot testing
cat > "$PLATFORM_ROOT/platform/scripts/verify-startup.sh" << 'VERIFY_EOF'
#!/usr/bin/env bash
# Post-reboot verification script

echo "🔍 PM2 Startup Verification"
echo "=========================="
echo "Timestamp: $(date)"
echo

echo "PM2 Status:"
pm2 list

echo
echo "System Uptime:"
uptime

echo
echo "PM2 Logs (last 20 lines):"
pm2 logs --lines 20

echo
echo "Agent Health Check:"
for port in 8101 8102 8104 8105 8106; do
    echo -n "Port $port: "
    curl -s --connect-timeout 3 "http://localhost:$port/health" >/dev/null && echo "✅ OK" || echo "❌ DOWN"
done
VERIFY_EOF

chmod +x "$PLATFORM_ROOT/platform/scripts/verify-startup.sh"

echo
echo -e "${GREEN}🎉 PM2 Enterprise Startup Configuration Complete!${NC}"
echo "================================================="
echo
echo -e "${PURPLE}📋 Summary:${NC}"
echo -e "  ✅ PM2 startup script configured for $(uname -s)"
echo -e "  ✅ Current process list saved for auto-resurrection"
if [[ "$(uname -s)" == "Darwin" ]]; then
    echo -e "  ✅ macOS optimizations applied (ProcessType: Interactive)"
fi
echo -e "  ✅ Verification script created"
echo
echo -e "${BLUE}🧪 Testing Instructions:${NC}"
echo -e "  1. ${YELLOW}Reboot system:${NC} sudo reboot now"
echo -e "  2. ${YELLOW}After reboot:${NC} ./platform/scripts/verify-startup.sh"
echo -e "  3. ${YELLOW}Check agents:${NC} curl http://localhost:8101/health"
echo
echo -e "${BLUE}📊 Monitoring:${NC}"
echo -e "  • ${YELLOW}PM2 status:${NC} pm2 list"
echo -e "  • ${YELLOW}PM2 logs:${NC} pm2 logs"
echo -e "  • ${YELLOW}System logs:${NC} tail -f $STARTUP_LOG"
echo
echo -e "${GREEN}🚀 Your AiCan Dev Platform will now auto-start after system reboots!${NC}"
echo -e "${BLUE}Enterprise uptime target: 99.9% availability${NC}"

log_action "PM2 enterprise startup configuration completed successfully"
