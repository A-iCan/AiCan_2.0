#!/bin/bash

# AiCan 2.0 Autonomous Agent Launcher
# Quick launcher for the complete autonomous system

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔════════════════════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║                    🤖 AiCan 2.0 Autonomous Agent Launcher                     ║${NC}"
echo -e "${BLUE}║                          Deploy ALL Agents Autonomously                       ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is required but not installed${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Python 3 found${NC}"

# Create logs directory
mkdir -p logs

echo -e "${YELLOW}🚀 Starting AiCan 2.0 Complete Autonomous System...${NC}"
echo -e "${YELLOW}📊 This will deploy ALL available agents to work autonomously${NC}"
echo ""

# Install basic dependencies if needed
echo -e "${BLUE}📦 Checking dependencies...${NC}"
python3 -c "import asyncio, psutil" 2>/dev/null || {
    echo -e "${YELLOW}⚠️  Installing required dependencies...${NC}"
    pip install psutil asyncio-throttle || echo -e "${YELLOW}Some dependencies may be missing but continuing...${NC}"
}

echo -e "${GREEN}✓ Dependencies ready${NC}"
echo ""

# Start the autonomous system
echo -e "${PURPLE}🎯 Launching Complete Autonomous Agent System...${NC}"
echo -e "${BLUE}📝 Logs will be saved to: logs/autonomous_deployment.log${NC}"
echo -e "${BLUE}🛑 Press Ctrl+C to stop all agents${NC}"
echo ""

# Run the deployment
python3 deploy_all_agents_autonomous.py

echo -e "\n${GREEN}✅ AiCan 2.0 Autonomous System launcher complete${NC}"
