#!/bin/bash

# AiKara Local Development Server
# Run the karaoke app locally without authentication

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}🎤 AiKara Local Server${NC}"
echo -e "${BLUE}=====================${NC}"

# Check if we're in the right directory
if [ ! -d "aikara-web-app" ]; then
    echo -e "${RED}Error: aikara-web-app directory not found!${NC}"
    echo "Please run this script from the AiCan_2.0 directory"
    exit 1
fi

cd aikara-web-app

# Install dependencies if needed
if [ ! -d "node_modules" ]; then
    echo -e "${YELLOW}Installing dependencies...${NC}"
    npm install
fi

# Build the application
echo -e "${GREEN}Building application...${NC}"
npm run build

# Start the development server
echo -e "${GREEN}Starting local server...${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✅ Server starting at: ${YELLOW}http://localhost:3000${NC}"
echo -e "${GREEN}✅ No authentication required!${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Start the server
npm run dev
