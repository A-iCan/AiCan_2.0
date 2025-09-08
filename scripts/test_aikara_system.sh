#!/bin/bash

echo "🧪 Testing AiKara Complete System"
echo "================================"

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

# Test Vietnamese lyrics correction
echo -e "\n${BLUE}Testing Vietnamese Lyrics Correction API...${NC}"
RESPONSE=$(curl -s -X POST http://localhost:3002/correct-lyrics \
  -H "Content-Type: application/json" \
  -H "X-CSRF-Token: test123456789abcdef" \
  -H "X-Requested-With: XMLHttpRequest" \
  -d '{"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "timestamp": 1234567890}')

if echo "$RESPONSE" | grep -q "success"; then
    echo -e "${GREEN}✅ API Test Passed${NC}"
    echo "Response: $RESPONSE"
else
    echo -e "${RED}❌ API Test Failed${NC}"
    echo "Response: $RESPONSE"
fi

# Display system URLs
echo -e "\n${GREEN}System URLs:${NC}"
echo "- Web App: https://aikara-web-e161istpl-theanhbach-6594s-projects.vercel.app"
echo "- API Health: http://localhost:3002/health"
echo "- API Status: http://localhost:3002/status"

echo -e "\n${GREEN}✅ System Test Complete!${NC}"
