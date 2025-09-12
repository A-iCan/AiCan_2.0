#!/usr/bin/env bash
# ™ Enterprise PM2 Startup Configuration for macOS
# Optimized for AiCan Dev Platform with launchd integration

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

USER_HOME="${HOME}"
USER_NAME="${USER}"

echo -e "${BLUE}🚀 Configuring PM2 Auto-Startup for macOS${NC}"
echo "================================================="
echo -e "${YELLOW}User: ${USER_NAME}${NC}"
echo -e "${YELLOW}Home: ${USER_HOME}${NC}"
echo

# Step 1: Generate PM2 startup script with proper PATH handling
echo -e "${BLUE}1) Generating PM2 startup script with PATH optimization...${NC}"
CMD=$(sudo env PATH="$PATH:/usr/local/bin" pm2 startup launchd -u "$USER_NAME" --hp "$USER_HOME" | tail -n 1)
echo -e "${YELLOW}Generated command:${NC} $CMD"

# Execute the generated command
echo -e "${BLUE}2) Executing startup command...${NC}"
eval "$CMD"

# Step 3: Save current process list
echo -e "${BLUE}3) Saving current PM2 process list...${NC}"
pm2 save

# Step 4: Optimize macOS launchd plist for performance
PLIST_PATH="$USER_HOME/Library/LaunchAgents/pm2.$USER_NAME.plist"
if [[ -f "$PLIST_PATH" ]]; then
    echo -e "${BLUE}4) Optimizing launchd plist for macOS performance...${NC}"

    # Create backup
    cp "$PLIST_PATH" "$PLIST_PATH.backup"

    # Check if ProcessType already exists
    if ! grep -q "ProcessType" "$PLIST_PATH"; then
        echo -e "${YELLOW}Adding ProcessType: Interactive to prevent resource throttling${NC}"

        # Add ProcessType before the closing </dict> tag
        sed -i '' '/<\/dict>/i\
        <key>ProcessType</key>\
        <string>Interactive</string>
' "$PLIST_PATH"
    else
        echo -e "${GREEN}ProcessType already configured${NC}"
    fi

    # Verify the modification
    if grep -q "ProcessType" "$PLIST_PATH"; then
        echo -e "${GREEN}✅ launchd plist optimized successfully${NC}"
    else
        echo -e "${RED}❌ Failed to optimize plist, restoring backup${NC}"
        mv "$PLIST_PATH.backup" "$PLIST_PATH"
    fi
else
    echo -e "${YELLOW}⚠️  PM2 plist not found at $PLIST_PATH${NC}"
fi

# Step 5: Load the launchd service
echo -e "${BLUE}5) Loading PM2 service into launchd...${NC}"
/bin/launchctl load "$PLIST_PATH" 2>/dev/null || echo -e "${YELLOW}Service may already be loaded${NC}"

# Step 6: Verification
echo -e "${BLUE}6) Verification...${NC}"
echo -e "${YELLOW}Current PM2 processes:${NC}"
pm2 list

echo -e "${YELLOW}LaunchAgent status:${NC}"
/bin/launchctl list | grep pm2 || echo "No PM2 services found in launchctl"

echo
echo -e "${GREEN}✅ PM2 Enterprise Startup Configuration Complete!${NC}"
echo
echo -e "${PURPLE}What happens now:${NC}"
echo -e "  • PM2 will auto-start on macOS login via launchd"
echo -e "  • All saved processes will resurrect automatically"
echo -e "  • ProcessType: Interactive prevents resource throttling"
echo -e "  • PATH environment properly configured"
echo
echo -e "${BLUE}Testing commands:${NC}"
echo -e "  ${YELLOW}pm2 list${NC}                    # Check current processes"
echo -e "  ${YELLOW}sudo reboot now${NC}             # Test auto-restart (careful!)"
echo -e "  ${YELLOW}/bin/launchctl list | grep pm2${NC}   # Verify launchd registration"
echo
echo -e "${BLUE}Troubleshooting:${NC}"
echo -e "  • If processes don't start: ${YELLOW}pm2 resurrect${NC}"
echo -e "  • If PATH issues: ${YELLOW}pm2 startup launchd${NC} and re-run"
echo -e "  • Plist location: ${YELLOW}$PLIST_PATH${NC}"
echo
