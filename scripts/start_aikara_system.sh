#!/bin/bash

echo "🎵 Starting Complete AiKara System"
echo "================================="

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Function to check if port is in use
check_port() {
    lsof -i :$1 > /dev/null 2>&1
    return $?
}

# Kill existing processes on ports
echo -e "${YELLOW}Checking for existing processes...${NC}"
if check_port 3002; then
    echo "Killing process on port 3002..."
    lsof -ti :3002 | xargs kill -9 2>/dev/null
    sleep 2  # Give time for the port to be released
fi

# Start AiKara Integration Server
echo -e "\n${BLUE}1. Starting AiKara Integration Server (Port 3002)...${NC}"
CURRENT_DIR=$(pwd)
cd "$CURRENT_DIR"

# Try the full integration server first, fallback to simple server
if python3 -c "import aiohttp, aiohttp_cors" 2>/dev/null; then
    echo "   Using full integration server..."
    nohup python3 aikara_karaoke_integration.py > aikara_server.log 2>&1 &
else
    echo "   Using simplified server (limited dependencies)..."
    nohup python3 aikara_simple_server.py > aikara_server.log 2>&1 &
fi

AIKARA_PID=$!
echo "   Server PID: $AIKARA_PID"

# Wait for server to start
sleep 5

# Check if server is running
if check_port 3002; then
    echo -e "   ${GREEN}✅ AiKara Integration Server started successfully${NC}"
else
    echo -e "   ❌ Failed to start AiKara Integration Server"
    echo "   Check logs: tail -f $CURRENT_DIR/aikara_server.log"
fi

# Display system status
echo -e "\n${GREEN}System Status:${NC}"
echo "=================="
echo -e "${BLUE}Web App:${NC} https://aikara-web-e161istpl-theanhbach-6594s-projects.vercel.app"
echo -e "${BLUE}Integration API:${NC} http://localhost:3002"
echo -e "${BLUE}Health Check:${NC} http://localhost:3002/health"
echo -e "${BLUE}Status:${NC} http://localhost:3002/status"

# Display logs location
echo -e "\n${YELLOW}Logs:${NC}"
echo "- AiKara Server: $CURRENT_DIR/aikara_server.log"
echo "- Monitor with: tail -f $CURRENT_DIR/aikara_server.log"

# Create stop script
cat > "$CURRENT_DIR/stop_aikara_system.sh" << 'EOF'
#!/bin/bash
echo "Stopping AiKara System..."
pkill -f aikara_karaoke_integration.py
pkill -f aikara_simple_server.py
echo "✅ AiKara System stopped"
EOF
chmod +x "$CURRENT_DIR/stop_aikara_system.sh"

echo -e "\n${GREEN}✅ AiKara System Started Successfully!${NC}"
echo "To stop: ./stop_aikara_system.sh"
