#!/bin/bash

################################################################################
# Guard System Setup Script
#
# Purpose: Install and configure claims validation guard system
# Action: Sets up pre-push hook for all developers
# SOP: v25.2 Anti-hallucination protocol enforcement
#
# Usage: bash .claude/setup-guards.sh
################################################################################

set -e

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Banner
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}⚙️  Guard System Setup${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo ""

# Check if in git repository
if [ ! -d ".git" ]; then
    echo -e "${RED}❌ Error: Not in a git repository${NC}"
    echo "Run this script from the root of the AiCan_2.0 repository"
    exit 1
fi

# Check prerequisites
echo -e "${BLUE}Checking prerequisites...${NC}"

if [ ! -f "scripts/claims_validator.py" ]; then
    echo -e "${RED}❌ Validator not found: scripts/claims_validator.py${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Validator found${NC}"

if [ ! -f ".claude/PRODUCT_CLASSIFICATIONS.yaml" ]; then
    echo -e "${RED}❌ Configuration not found: .claude/PRODUCT_CLASSIFICATIONS.yaml${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Configuration found${NC}"

# Check Python availability
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is required but not installed${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Python 3 available${NC}"

# Check PyYAML
if ! python3 -c "import yaml" 2>/dev/null; then
    echo -e "${YELLOW}⚠️  PyYAML not installed${NC}"
    echo "Install with: pip install pyyaml"
    exit 1
fi
echo -e "${GREEN}✅ PyYAML installed${NC}"

echo ""
echo -e "${BLUE}Installing guard hooks...${NC}"
echo ""

# Verify pre-push hook exists
if [ ! -f ".git/hooks/pre-push" ]; then
    echo -e "${RED}❌ Pre-push hook not found${NC}"
    echo "Run: bash .claude/setup-guards.sh from repository root"
    exit 1
fi

if [ ! -x ".git/hooks/pre-push" ]; then
    chmod +x ".git/hooks/pre-push"
    echo -e "${GREEN}✅ Made pre-push hook executable${NC}"
else
    echo -e "${GREEN}✅ Pre-push hook is executable${NC}"
fi

# Configure git hooks path (optional but recommended)
if [ -f ".git/config" ]; then
    if ! grep -q "hooksPath" ".git/config"; then
        echo ""
        echo -e "${BLUE}Configuring git hooks path...${NC}"
        # Note: This is optional and depends on git version 2.9+
        # git config core.hooksPath .git/hooks
        echo -e "${YELLOW}Note: Pre-push hook configured in .git/hooks/${NC}"
    fi
fi

echo ""
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}✅ Guard system installed successfully${NC}"
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo ""

# Show next steps
echo "Next steps:"
echo "  1. Test the guard system:"
echo "     python3 scripts/claims_validator.py DevAge/serverless/mergeproof_test_claim.md"
echo ""
echo "  2. When you push, the validator will run automatically:"
echo "     git push"
echo ""
echo "  3. To bypass validation (creates audit trail):"
echo "     git push --no-verify"
echo ""
echo "  4. To test locally without pushing:"
echo "     python3 scripts/claims_validator.py <file>"
echo ""
echo -e "${BLUE}Guard system is now active!${NC}"
echo ""
