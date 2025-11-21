#!/bin/bash
# AiDSM Guard Validation Script
# Purpose: Test Precondition Guards locally before workflow execution
# Authority: docs/PRECONDITION_GUARDS.md
# Usage: ./scripts/validate_aidsm_guards.sh

set -euo pipefail

# Color codes for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "============================================"
echo "AiDSM Guard Validation (Local)"
echo "Testing Precondition Guards before workflow"
echo "============================================"
echo ""

failures=0
warnings=0

# ------------------------------------------------------------------
# Guard 1: Repository Identity (MANDATORY)
# ------------------------------------------------------------------
echo "Testing Guard 1: Repository Identity..."

ORIGIN=$(git config --get remote.origin.url || echo "")
EXPECTED_REPO="A-iCan/AiCan_2.0"

if [[ "$ORIGIN" == *"$EXPECTED_REPO"* ]]; then
    echo -e "${GREEN}✅ Guard 1 PASSED:${NC} Repository is $EXPECTED_REPO"
else
    echo -e "${RED}❌ Guard 1 FAILED:${NC} Wrong repository"
    echo "   Expected: $EXPECTED_REPO"
    echo "   Got: $ORIGIN"
    failures=$((failures + 1))
fi

echo ""

# ------------------------------------------------------------------
# Guard 2: Working Directory (MANDATORY)
# ------------------------------------------------------------------
echo "Testing Guard 2: Working Directory..."

if [[ -f "package.json" ]] && [[ -f ".github/workflows/aidsm_enforcement.yml" ]]; then
    echo -e "${GREEN}✅ Guard 2 PASSED:${NC} Working directory is AiCan_2.0 root"
else
    echo -e "${RED}❌ Guard 2 FAILED:${NC} Not in AiCan_2.0 root directory"
    echo "   Current: $(pwd)"
    echo "   Missing: package.json or .github/workflows/aidsm_enforcement.yml"
    failures=$((failures + 1))
fi

echo ""

# ------------------------------------------------------------------
# Guard 3: Branch Existence (MANDATORY before git ops)
# ------------------------------------------------------------------
echo "Testing Guard 3: Branch Existence..."

CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD)

if git rev-parse --verify "$CURRENT_BRANCH" >/dev/null 2>&1; then
    echo -e "${GREEN}✅ Guard 3 PASSED:${NC} Branch exists: $CURRENT_BRANCH"
else
    echo -e "${RED}❌ Guard 3 FAILED:${NC} Branch does not exist"
    echo "   Branch: $CURRENT_BRANCH"
    failures=$((failures + 1))
fi

echo ""

# ------------------------------------------------------------------
# Platform Invariants (SOFT CHECK in audit mode)
# ------------------------------------------------------------------
echo "Testing Platform Invariants..."

REQUIRED_FILES=(
    "docs/PLATFORM_MODEL.md"
    "docs/PRECONDITION_GUARDS.md"
    "package.json"
    ".github/workflows/aidsm_enforcement.yml"
)

missing=0
for path in "${REQUIRED_FILES[@]}"; do
    if [[ -e "$path" ]]; then
        echo "  ✓ $path"
    else
        echo -e "  ${YELLOW}⚠️  $path (missing)${NC}"
        missing=$((missing + 1))
    fi
done

if [[ $missing -eq 0 ]]; then
    echo -e "${GREEN}✅ Platform Invariants PASSED:${NC} All required files present"
else
    echo -e "${YELLOW}⚠️  Platform Invariants WARNING:${NC} $missing file(s) missing (audit mode allows this)"
    warnings=$((warnings + 1))
fi

echo ""

# ------------------------------------------------------------------
# Metadata Detection (SOFT CHECK)
# ------------------------------------------------------------------
echo "Testing Metadata Detection..."

# Get current branch for PR title simulation
BRANCH_NAME="$CURRENT_BRANCH"

# Check if branch name or last commit has hypothesis tag
LAST_COMMIT_MSG=$(git log -1 --pretty=%s || echo "")

hypothesis_found=0
if echo "$BRANCH_NAME" | grep -Eq 'H[0-9]{2,3}'; then
    HYPOTHESIS=$(echo "$BRANCH_NAME" | grep -oE 'H[0-9]{2,3}' | head -1)
    echo -e "${GREEN}✓ Hypothesis tag in branch:${NC} $HYPOTHESIS"
    hypothesis_found=1
elif echo "$LAST_COMMIT_MSG" | grep -Eq 'H[0-9]{2,3}'; then
    HYPOTHESIS=$(echo "$LAST_COMMIT_MSG" | grep -oE 'H[0-9]{2,3}' | head -1)
    echo -e "${GREEN}✓ Hypothesis tag in commit:${NC} $HYPOTHESIS"
    hypothesis_found=1
else
    echo -e "${YELLOW}⚠️  No hypothesis tag detected${NC} (recommended for feat/exp branches)"
    warnings=$((warnings + 1))
fi

echo ""

# ------------------------------------------------------------------
# Change Classification (SOFT CHECK)
# ------------------------------------------------------------------
echo "Testing Change Classification..."

# Get changed files vs main
git fetch origin main --depth=1 >/dev/null 2>&1 || true
CHANGED_FILES=$(git diff --name-only origin/main...HEAD 2>/dev/null || echo "")

if [[ -z "$CHANGED_FILES" ]]; then
    echo -e "${YELLOW}⚠️  No changes detected vs origin/main${NC}"
    warnings=$((warnings + 1))
else
    devapp_changes=0
    devage_changes=0
    infra_changes=0

    while IFS= read -r file; do
        case "$file" in
            DevApp/*) devapp_changes=$((devapp_changes + 1)) ;;
            DevAge/*) devage_changes=$((devage_changes + 1)) ;;
            src/coordination/*|.github/workflows/*|docs/PLATFORM_MODEL.md|docs/PRECONDITION_GUARDS.md)
                infra_changes=$((infra_changes + 1)) ;;
        esac
    done <<< "$CHANGED_FILES"

    total_changes=$(echo "$CHANGED_FILES" | wc -l)

    echo "  Total files changed: $total_changes"
    echo "  DevApp (applications): $devapp_changes"
    echo "  DevAge (agents/experiments): $devage_changes"
    echo "  Infra (bus/guards/workflows): $infra_changes"

    if [[ $infra_changes -gt 0 ]]; then
        echo -e "${YELLOW}ℹ️  Infrastructure changes detected - ensure SOP v25.2 compliance${NC}"
    fi
fi

echo ""

# ------------------------------------------------------------------
# Summary
# ------------------------------------------------------------------
echo "============================================"
echo "Validation Summary"
echo "============================================"

if [[ $failures -eq 0 ]]; then
    echo -e "${GREEN}✅ All mandatory guards PASSED${NC}"
    echo "   Workflow will proceed normally"
else
    echo -e "${RED}❌ $failures mandatory guard(s) FAILED${NC}"
    echo "   Workflow will FAIL in CI - fix issues before pushing"
fi

if [[ $warnings -gt 0 ]]; then
    echo -e "${YELLOW}⚠️  $warnings warning(s) detected${NC}"
    echo "   These are advisory only (audit mode) but recommended to address"
fi

echo ""
echo "Mode: audit (warnings only, no CI failures)"
echo "Next phase: After n≥30 PRs, evaluate for Phase 2 (hybrid mode)"
echo ""

# Exit with failure if mandatory guards failed
if [[ $failures -gt 0 ]]; then
    exit 1
fi

exit 0
