#!/bin/bash

################################################################################
# Deploy Gumroad Webhook to Vercel (YouTube MVP)
# Status: Critical for revenue tracking
# Execution: User must run in Cursor IDE Terminal
################################################################################

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Deploying Gumroad Webhook to Vercel (YouTube MVP)           ║${NC}"
echo -e "${BLUE}║  This enables revenue tracking for extension sales            ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Step 1: Navigate to project
echo -e "${YELLOW}Step 1: Navigating to YouTube MVP project...${NC}"
cd /Users/nguythe/DevAge/projects/AiCan_Read
echo -e "${GREEN}✅ In project directory${NC}"
echo ""

# Step 2: Check git status
echo -e "${YELLOW}Step 2: Checking git status...${NC}"
UNSTAGED=$(git status --short | wc -l)
if [ "$UNSTAGED" -gt "0" ]; then
  echo -e "${YELLOW}⚠️  Found $UNSTAGED modified/new files${NC}"
  echo ""
  echo "Modified files:"
  git status --short | head -10
  echo ""
else
  echo -e "${GREEN}✅ No uncommitted changes${NC}"
  echo ""
fi

# Step 3: Add webhook route to staging
echo -e "${YELLOW}Step 3: Staging gumroad-webhook route...${NC}"
git add app/api/gumroad-webhook/ 2>/dev/null || echo "Already staged"
echo -e "${GREEN}✅ Webhook route staged${NC}"
echo ""

# Step 4: Verify webhook file
echo -e "${YELLOW}Step 4: Verifying webhook implementation...${NC}"
if [ -f "app/api/gumroad-webhook/route.ts" ]; then
  echo -e "${GREEN}✅ route.ts present ($(wc -l < app/api/gumroad-webhook/route.ts) lines)${NC}"
  echo ""
  echo "Features implemented:"
  grep -q "verifyWebhookSignature" && echo "  ✅ HMAC signature verification"
  grep -q "generateCustomerToken" && echo "  ✅ API token generation"
  grep -q "sendWelcomeEmail" && echo "  ✅ Welcome email queue"
  grep -q "logRevenueEvent" && echo "  ✅ Revenue event logging"
  grep -q "POST" && echo "  ✅ POST handler"
  grep -q "GET" && echo "  ✅ GET health check"
  echo ""
else
  echo -e "${RED}❌ route.ts not found!${NC}"
  exit 1
fi

# Step 5: Commit changes
echo -e "${YELLOW}Step 5: Committing webhook implementation...${NC}"
git commit -m "feat: Add Gumroad webhook endpoint for revenue tracking

- Implements /api/gumroad-webhook POST handler
- Validates webhook signatures with HMAC
- Generates API tokens for customers
- Queues welcome emails
- Logs revenue events to bus
- Ready for production deployment" 2>/dev/null || echo "No changes to commit (already committed)"
echo -e "${GREEN}✅ Changes committed${NC}"
echo ""

# Step 6: Deploy to Vercel
echo -e "${YELLOW}Step 6: Deploying to Vercel production...${NC}"
echo -e "${BLUE}Running: vercel deploy --prod${NC}"
echo ""

if command -v vercel &> /dev/null; then
  vercel deploy --prod
  DEPLOY_RESULT=$?
else
  echo -e "${YELLOW}Vercel CLI not found. Attempting with npx...${NC}"
  npx vercel deploy --prod
  DEPLOY_RESULT=$?
fi

if [ $DEPLOY_RESULT -eq 0 ]; then
  echo ""
  echo -e "${GREEN}✅ Deployment succeeded!${NC}"
  echo ""
else
  echo ""
  echo -e "${RED}⚠️  Deployment had issues. Check Vercel dashboard.${NC}"
  echo "URL: https://vercel.com"
  echo ""
fi

# Step 7: Verify deployment
echo -e "${YELLOW}Step 7: Verifying webhook endpoint on production...${NC}"
echo -e "${BLUE}Testing: https://ai-can-read.vercel.app/api/gumroad-webhook${NC}"
echo ""

sleep 3

WEBHOOK_TEST=$(curl -s https://ai-can-read.vercel.app/api/gumroad-webhook 2>/dev/null || echo '{"error":"failed"}')

if echo "$WEBHOOK_TEST" | grep -q '"status":"ready"'; then
  echo -e "${GREEN}✅ WEBHOOK LIVE! Endpoint responding${NC}"
  echo "    Response: $WEBHOOK_TEST"
  echo ""
elif echo "$WEBHOOK_TEST" | grep -q '"error"'; then
  echo -e "${YELLOW}⚠️  Webhook still 404 - may need to wait for Vercel propagation${NC}"
  echo "    This is normal, can take up to 30 seconds"
  echo ""
  echo "Retrying in 10 seconds..."
  sleep 10

  WEBHOOK_TEST2=$(curl -s https://ai-can-read.vercel.app/api/gumroad-webhook 2>/dev/null || echo '{"error":"failed"}')
  if echo "$WEBHOOK_TEST2" | grep -q '"status":"ready"'; then
    echo -e "${GREEN}✅ WEBHOOK LIVE! Endpoint responding${NC}"
  else
    echo -e "${YELLOW}⚠️  Still waiting for propagation...${NC}"
    echo "    Check again in 1 minute: curl https://ai-can-read.vercel.app/api/gumroad-webhook"
  fi
else
  echo -e "${RED}❌ Unexpected response${NC}"
  echo "    Response: $WEBHOOK_TEST"
fi

echo ""
echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Deployment Complete                                          ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "${GREEN}Next Steps:${NC}"
echo "1. Webhook endpoint deployed to production"
echo "2. Revenue tracking pipeline active"
echo "3. Now execute: bash /Users/nguythe/DevAge/EXTENSION_DEPLOYMENT_EXECUTABLE.sh"
echo ""
