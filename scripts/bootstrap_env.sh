#!/bin/bash
# Bootstrap script for environment setup
# Ensures all agents have prompt-free access to credentials
#
# SOP v25.1 compliant
# Framework: NNP, F2S2, H0M

set -e

echo "================================================================================
🔧 ENVIRONMENT BOOTSTRAP - CU2
================================================================================"

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

CHECKLIST=()

# Step 1: Verify gh CLI is installed
echo ""
echo "Step 1: Verifying gh CLI installation..."
if command -v gh > /dev/null 2>&1; then
    echo -e "${GREEN}✅ gh CLI installed${NC}"
    CHECKLIST+=("gh CLI installed")
else
    echo -e "${RED}❌ gh CLI not found. Install with: brew install gh${NC}"
    exit 1
fi

# Step 2: Verify GitHub authentication
echo ""
echo "Step 2: Verifying GitHub authentication..."
if gh auth status > /dev/null 2>&1; then
    echo -e "${GREEN}✅ GitHub authenticated${NC}"
    TOKEN=$(gh auth token 2>/dev/null || echo "")
    if [ -n "$TOKEN" ]; then
        echo -e "${GREEN}✅ Token available${NC}"
        CHECKLIST+=("GitHub authenticated")
    else
        echo -e "${YELLOW}⚠️  Token not available. Run: gh auth login${NC}"
    fi
else
    echo -e "${YELLOW}⚠️  Not authenticated. Run: gh auth login${NC}"
    echo "Running gh auth login..."
    gh auth login
    CHECKLIST+=("GitHub authentication configured")
fi

# Step 3: Update .zshrc.c3
echo ""
echo "Step 3: Updating .zshrc.c3..."
ZSH_C3="$HOME/.zshrc.c3"
if [ ! -f "$ZSH_C3" ]; then
    touch "$ZSH_C3"
fi

# Add token exports if not present
if ! grep -q "export GH_TOKEN=\$(gh auth token" "$ZSH_C3" 2>/dev/null; then
    cat >> "$ZSH_C3" <<'ZSH_EOF'

# GitHub token from gh auth (prevents prompts)
export GH_TOKEN=$(gh auth token 2>/dev/null || echo "")
export GITHUB_TOKEN=$GH_TOKEN

# Repo defaults (prevents org/repo prompts)
export BUS_REPO=A-iCan/AiCan_2.0
export BUS_ISSUE=525
export OWNER=A-iCan
export REPO=AiCan_2.0
ZSH_EOF
    echo -e "${GREEN}✅ Added token exports to .zshrc.c3${NC}"
    CHECKLIST+=(".zshrc.c3 updated")
else
    echo -e "${GREEN}✅ .zshrc.c3 already configured${NC}"
    CHECKLIST+=(".zshrc.c3 configured")
fi

# Step 4: Ensure .zshrc sources .zshrc.c3
echo ""
echo "Step 4: Ensuring .zshrc sources .zshrc.c3..."
ZSH_RC="$HOME/.zshrc"
if [ ! -f "$ZSH_RC" ]; then
    touch "$ZSH_RC"
fi

if ! grep -q "source ~/.zshrc.c3" "$ZSH_RC" 2>/dev/null; then
    echo 'source ~/.zshrc.c3' >> "$ZSH_RC"
    echo -e "${GREEN}✅ Added source line to .zshrc${NC}"
    CHECKLIST+=(".zshrc sources .zshrc.c3")
else
    echo -e "${GREEN}✅ .zshrc already sources .zshrc.c3${NC}"
    CHECKLIST+=(".zshrc configured")
fi

# Step 5: Check/install direnv
echo ""
echo "Step 5: Checking direnv installation..."
if command -v direnv > /dev/null 2>&1; then
    echo -e "${GREEN}✅ direnv installed${NC}"
    CHECKLIST+=("direnv installed")
    
    # Update .envrc in repo
    if [ -f ".envrc" ]; then
        cat > .envrc <<'ENVRC_EOF'
# GitHub token from gh auth (prevents prompts)
export GH_TOKEN=$(gh auth token 2>/dev/null || echo "")
export GITHUB_TOKEN=$GH_TOKEN

# Repo defaults (prevents org/repo prompts)
export BUS_REPO=A-iCan/AiCan_2.0
export BUS_ISSUE=525
export OWNER=A-iCan
export REPO=AiCan_2.0
ENVRC_EOF
        echo -e "${GREEN}✅ Updated .envrc${NC}"
        
        # Allow direnv
        direnv allow > /dev/null 2>&1 || true
        echo -e "${GREEN}✅ direnv allowed${NC}"
        CHECKLIST+=(".envrc configured and allowed")
    fi
else
    echo -e "${YELLOW}⚠️  direnv not installed. Install with: brew install direnv${NC}"
    echo -e "${YELLOW}   Then run: direnv allow${NC}"
fi

# Step 6: Verify environment variables
echo ""
echo "Step 6: Verifying environment variables..."
source "$ZSH_C3" 2>/dev/null || true
if [ -f ".envrc" ] && command -v direnv > /dev/null 2>&1; then
    eval "$(direnv export bash)" 2>/dev/null || true
fi

ENV_VARS=("GH_TOKEN" "GITHUB_TOKEN" "BUS_REPO" "BUS_ISSUE" "OWNER" "REPO")
ALL_SET=true

for var in "${ENV_VARS[@]}"; do
    if [ -n "${!var}" ]; then
        echo -e "${GREEN}✅ $var=${!var:0:20}...${NC}"
    else
        echo -e "${YELLOW}⚠️  $var not set${NC}"
        ALL_SET=false
    fi
done

if [ "$ALL_SET" = true ]; then
    CHECKLIST+=("Environment variables verified")
else
    echo -e "${YELLOW}⚠️  Some variables not set. Reload shell: exec \$SHELL -l${NC}"
fi

# Step 7: Self-test
echo ""
echo "Step 7: Running self-tests..."

# Test gh auth status
if gh auth status > /dev/null 2>&1; then
    echo -e "${GREEN}✅ gh auth status: OK${NC}"
    CHECKLIST+=("gh auth status verified")
else
    echo -e "${RED}❌ gh auth status: FAILED${NC}"
fi

# Test token availability
TOKEN=$(gh auth token 2>/dev/null || echo "")
if [ -n "$TOKEN" ]; then
    echo -e "${GREEN}✅ Token available: OK${NC}"
    CHECKLIST+=("Token availability verified")
else
    echo -e "${RED}❌ Token not available${NC}"
fi

# Test Python script (if exists)
if [ -f "tools/post_bus_auto_pure.py" ]; then
    echo "Testing Python script (dry-run)..."
    if python3 tools/post_bus_auto_pure.py 'test from bootstrap' > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Python script: OK${NC}"
        CHECKLIST+=("Python script test passed")
    else
        echo -e "${YELLOW}⚠️  Python script test: Check manually${NC}"
    fi
fi

# Summary
echo ""
echo "================================================================================
✅ BOOTSTRAP COMPLETE
================================================================================"

echo ""
echo "Checklist:"
for item in "${CHECKLIST[@]}"; do
    echo "  ✅ $item"
done

echo ""
echo "Next steps:"
echo "  1. Reload shell: exec \$SHELL -l"
echo "  2. Verify: env | grep GH_TOKEN"
echo "  3. Test: python3 tools/post_bus_auto_pure.py 'test'"
echo ""
echo "If agents still prompt for tokens:"
echo "  - Check: gh auth status"
echo "  - Reload: exec \$SHELL -l"
echo "  - Verify: echo \$GH_TOKEN"
echo ""
echo "================================================================================"

