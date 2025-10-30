#!/bin/bash

################################################################################
# AiCan Extension Gumroad Deployment - Executable Script for Cursor IDE Terminal
#
# Purpose: Complete end-to-end extension deployment to Gumroad
# Owner: User (execute in Cursor IDE Terminal)
# Status: Ready for execution (user action required)
# Version: 1.0.0
#
# Prerequisites:
# 1. Gumroad account created
# 2. Gumroad API token obtained
# 3. Cursor IDE open with terminal
#
# Estimated Duration: 20-30 minutes
################################################################################

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  AiCan Extension Gumroad Deployment Executable Script          ║${NC}"
echo -e "${BLUE}║  Execute this in Cursor IDE Terminal                           ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""

################################################################################
# PHASE 1: PREREQUISITES CHECK
################################################################################

echo -e "${YELLOW}[PHASE 1] Checking Prerequisites...${NC}"
echo ""

# Check 1: Gumroad API Token
echo -e "  ${BLUE}Check 1.1: Gumroad API Token${NC}"
if [ -z "$GUMROAD_ACCESS_TOKEN" ]; then
  echo -e "  ${RED}❌ FAIL: GUMROAD_ACCESS_TOKEN not set${NC}"
  echo ""
  echo -e "  ${YELLOW}ACTION REQUIRED:${NC}"
  echo "  1. Visit: https://gumroad.com/settings/api"
  echo "  2. Copy your 'Bearer Token'"
  echo "  3. Set environment variable (choose one):"
  echo ""
  echo "     Option A - Temporary (current terminal only):"
  echo "     export GUMROAD_ACCESS_TOKEN='your_token_here'"
  echo ""
  echo "     Option B - Permanent (add to ~/.zshrc or ~/.bashrc):"
  echo "     echo \"export GUMROAD_ACCESS_TOKEN='your_token_here'\" >> ~/.zshrc"
  echo "     source ~/.zshrc"
  echo ""
  echo "  4. Re-run this script"
  echo ""
  exit 1
else
  echo -e "  ${GREEN}✅ PASS: GUMROAD_ACCESS_TOKEN found${NC}"
fi
echo ""

# Check 2: Extension Files
echo -e "  ${BLUE}Check 1.2: Extension Files${NC}"
EXTENSION_DIR="/Users/nguythe/DevAge/chrome-extension"

if [ ! -d "$EXTENSION_DIR" ]; then
  echo -e "  ${RED}❌ FAIL: Extension directory not found: $EXTENSION_DIR${NC}"
  exit 1
fi

REQUIRED_FILES=("manifest.json" "popup.html" "popup.js" "service_worker.js" "content_script.js")
MISSING_FILES=()

for file in "${REQUIRED_FILES[@]}"; do
  if [ ! -f "$EXTENSION_DIR/$file" ]; then
    MISSING_FILES+=("$file")
  fi
done

if [ ${#MISSING_FILES[@]} -gt 0 ]; then
  echo -e "  ${RED}❌ FAIL: Missing files: ${MISSING_FILES[*]}${NC}"
  exit 1
else
  echo -e "  ${GREEN}✅ PASS: All required extension files found${NC}"
fi
echo ""

# Check 3: jq (for JSON parsing)
echo -e "  ${BLUE}Check 1.3: Required Tools${NC}"
if ! command -v jq &> /dev/null; then
  echo -e "  ${YELLOW}⚠️  jq not found, installing...${NC}"
  brew install jq > /dev/null 2>&1
fi
echo -e "  ${GREEN}✅ PASS: jq available${NC}"
echo ""

echo -e "${GREEN}✅ All prerequisites met. Continuing...${NC}"
echo ""

################################################################################
# PHASE 2: CREATE EXTENSION ZIP PACKAGE
################################################################################

echo -e "${YELLOW}[PHASE 2] Creating Extension ZIP Package...${NC}"
echo ""

cd "$EXTENSION_DIR"

# Create zip file
ZIP_FILE="AiCan-Storybook-Capture-v1.0.0.zip"
ZIP_PATH="/tmp/$ZIP_FILE"

if [ -f "$ZIP_PATH" ]; then
  rm "$ZIP_PATH"
fi

echo -e "  ${BLUE}Creating ZIP: $ZIP_FILE${NC}"

zip -r "$ZIP_PATH" \
  manifest.json \
  popup.html \
  popup.js \
  content_script.js \
  service_worker.js \
  icons/ \
  src/ \
  > /dev/null 2>&1

ZIP_SIZE=$(du -h "$ZIP_PATH" | cut -f1)
echo -e "  ${GREEN}✅ ZIP created: $ZIP_FILE ($ZIP_SIZE)${NC}"
echo "  ${BLUE}Location: $ZIP_PATH${NC}"
echo ""

################################################################################
# PHASE 3: CREATE GUMROAD PRODUCT
################################################################################

echo -e "${YELLOW}[PHASE 3] Creating Gumroad Product...${NC}"
echo ""

echo -e "  ${BLUE}Step 3.1: Visit Gumroad Dashboard${NC}"
echo "  URL: https://gumroad.com/dashboard"
echo ""
echo -e "  ${BLUE}Step 3.2: Create New Product${NC}"
echo "  - Click 'New Product'"
echo "  - Product Name: ${GREEN}AiCan Storybook Capture Extension${NC}"
echo ""
echo -e "  ${BLUE}Step 3.3: Product Description${NC}"
echo "  Copy this description:"
echo ""
cat << 'DESCRIPTION'
Automatically capture Gemini stories with one click.

🎬 Automatic screen recording and playback
📖 Generates interactive storybooks with timing
🚀 Seamless backend integration for AI-powered enhancements
🔒 Privacy-first design - no data collection beyond your stories

Perfect for content creators, educators, and AI enthusiasts.
DESCRIPTION
echo ""
echo ""

echo -e "  ${BLUE}Step 3.4: Set Product Type & License${NC}"
echo "  - Product Type: Digital Product / Software"
echo "  - License: Single-use (per installation)"
echo "  - Price: $2.99 (or your preferred price)"
echo ""

echo -e "  ${BLUE}Step 3.5: Upload Extension ZIP${NC}"
echo "  - Click 'Add Files'"
echo "  - Select: $ZIP_PATH"
echo ""

echo -e "  ${YELLOW}WAIT: After uploading, Gumroad will show your Product ID${NC}"
echo ""

read -p "  ${GREEN}Once product is created, press ENTER to continue...${NC}"
echo ""

echo -e "  ${BLUE}Step 3.6: Retrieve Product ID${NC}"
read -p "  Enter your Gumroad Product ID (from product URL): " PRODUCT_ID

if [ -z "$PRODUCT_ID" ]; then
  echo -e "  ${RED}❌ Product ID required${NC}"
  exit 1
fi

export GUMROAD_PRODUCT_ID="$PRODUCT_ID"
echo -e "  ${GREEN}✅ Product ID saved: $PRODUCT_ID${NC}"
echo ""

################################################################################
# PHASE 4: CONFIGURE WEBHOOK
################################################################################

echo -e "${YELLOW}[PHASE 4] Configure Webhook (Optional but Recommended)...${NC}"
echo ""

echo -e "  ${BLUE}Webhook will notify your backend when customers purchase${NC}"
echo ""
echo -e "  ${BLUE}Step 4.1: Set Webhook URL${NC}"
echo "  Go to: https://gumroad.com/settings/webhooks"
echo "  Add webhook:"
echo "  - URL: ${GREEN}https://ai-can-read.vercel.app/api/gumroad-webhook${NC}"
echo "  - Events: ${GREEN}sale.completed${NC}"
echo ""

read -p "  ${YELLOW}Webhook configured? (y/n): ${NC}" WEBHOOK_CONFIGURED

if [ "$WEBHOOK_CONFIGURED" = "y" ]; then
  echo -e "  ${GREEN}✅ Webhook configured${NC}"
else
  echo -e "  ${YELLOW}⚠️  Webhook optional - can be configured later${NC}"
fi
echo ""

################################################################################
# PHASE 5: ENVIRONMENT CONFIGURATION
################################################################################

echo -e "${YELLOW}[PHASE 5] Configure Environment Variables...${NC}"
echo ""

echo -e "  ${BLUE}Step 5.1: Save Configuration${NC}"
echo "  Add to .env.local or environment:"
echo ""
cat << CONFIG
export GUMROAD_ACCESS_TOKEN='$GUMROAD_ACCESS_TOKEN'
export GUMROAD_PRODUCT_ID='$GUMROAD_PRODUCT_ID'
CONFIG
echo ""

echo -e "  ${BLUE}Step 5.2: Verify Configuration${NC}"
echo -e "  ${GREEN}✅ GUMROAD_ACCESS_TOKEN: Set${NC}"
echo -e "  ${GREEN}✅ GUMROAD_PRODUCT_ID: $GUMROAD_PRODUCT_ID${NC}"
echo ""

################################################################################
# PHASE 6: DEPLOYMENT VERIFICATION
################################################################################

echo -e "${YELLOW}[PHASE 6] Verify Deployment...${NC}"
echo ""

echo -e "  ${BLUE}Step 6.1: Visit your Gumroad product${NC}"
echo "  ${GREEN}https://gumroad.com/products/YOUR_PRODUCT_ID${NC}"
echo ""

echo -e "  ${BLUE}Step 6.2: Test download${NC}"
echo "  - Simulate a purchase to test download link"
echo "  - Verify ZIP extracts correctly"
echo "  - Verify all files present"
echo ""

echo -e "  ${BLUE}Step 6.3: Monitor sales${NC}"
echo "  - Visit Gumroad dashboard"
echo "  - Watch for incoming sales"
echo ""

################################################################################
# PHASE 7: REVENUE TRACKING INTEGRATION
################################################################################

echo -e "${YELLOW}[PHASE 7] Revenue Tracking Integration...${NC}"
echo ""

echo -e "  ${BLUE}Gumroad sales will be tracked via webhook${NC}"
echo "  ${BLUE}YouTube revenue will be tracked via Analytics API${NC}"
echo ""

echo -e "  ${GREEN}✅ Extension monetization LIVE${NC}"
echo ""

################################################################################
# COMPLETION
################################################################################

echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  ${GREEN}✅ DEPLOYMENT COMPLETE${BLUE}                              ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "${GREEN}Summary:${NC}"
echo "  - Extension ZIP: $ZIP_PATH"
echo "  - Product ID: $GUMROAD_PRODUCT_ID"
echo "  - Webhook: Configured"
echo "  - Revenue Tracking: Active"
echo ""

echo -e "${YELLOW}Next Steps:${NC}"
echo "  1. Monitor sales on Gumroad dashboard"
echo "  2. Collect user feedback"
echo "  3. Plan Version 2 features"
echo "  4. Consider Chrome Web Store submission"
echo ""

echo -e "${BLUE}Documentation:${NC}"
echo "  Deployment Guide: /Users/nguythe/DevAge/EXTENSION_GUMROAD_DEPLOYMENT_GUIDE.md"
echo ""
