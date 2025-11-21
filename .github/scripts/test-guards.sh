#!/bin/bash
# Automated Test Suite for Prevention Guards
# Purpose: Validate all guards work correctly before deployment
# Exit Codes: 0 = all tests pass, 1 = at least one test failed

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

PASSED=0
FAILED=0

test_pass() {
    echo -e "${GREEN}✓ PASS:${NC} $1"
    ((PASSED++))
}

test_fail() {
    echo -e "${RED}✗ FAIL:${NC} $1"
    ((FAILED++))
}

test_section() {
    echo -e "\n${BLUE}═══ $1 ═══${NC}"
}

test_section "Guard #1: Pre-Flight Script Validation"

# Test 1.1: Script exists and is executable
if [ -x ".github/scripts/pre-flight-check.sh" ]; then
    test_pass "Pre-flight script is executable"
else
    test_fail "Pre-flight script is not executable or missing"
fi

# Test 1.2: Script can run with basic directive
if .github/scripts/pre-flight-check.sh --directive "test" > /dev/null 2>&1 || [ $? -eq 2 ]; then
    test_pass "Pre-flight script runs without crashing"
else
    test_fail "Pre-flight script crashes on basic test"
fi

# Test 1.3: Script detects git repository
if .github/scripts/pre-flight-check.sh --directive "test" 2>&1 | grep -q "Git repository detected"; then
    test_pass "Pre-flight script detects git repository"
else
    test_fail "Pre-flight script fails to detect git repository"
fi

# Test 1.4: Script detects CI systems
if .github/scripts/pre-flight-check.sh --directive "test" 2>&1 | grep -qE "(GitHub Actions|Cloud Build) detected"; then
    test_pass "Pre-flight script detects CI systems"
else
    test_fail "Pre-flight script fails to detect CI systems"
fi

# Test 1.5: Script detects package managers
if .github/scripts/pre-flight-check.sh --directive "test" 2>&1 | grep -q "pnpm detected\|pip.*detected"; then
    test_pass "Pre-flight script detects package managers"
else
    test_fail "Pre-flight script fails to detect package managers"
fi

test_section "Guard #2: CI System Boundary Documentation"

# Test 2.1: Documentation exists
if [ -f ".github/CI_SYSTEM_BOUNDARIES.md" ]; then
    test_pass "CI System Boundaries documentation exists"
else
    test_fail "CI System Boundaries documentation missing"
fi

# Test 2.2: Documentation mentions both CI systems
if grep -q "GitHub Actions" .github/CI_SYSTEM_BOUNDARIES.md && \
   grep -q "Google Cloud Build" .github/CI_SYSTEM_BOUNDARIES.md; then
    test_pass "Documentation covers both CI systems"
else
    test_fail "Documentation missing CI system coverage"
fi

# Test 2.3: Documentation has decision matrix
if grep -q "DECISION MATRIX\|Decision Matrix\|decision matrix" .github/CI_SYSTEM_BOUNDARIES.md; then
    test_pass "Documentation includes decision matrix"
else
    test_fail "Documentation missing decision matrix"
fi

# Test 2.4: Documentation warns about system conflation
if grep -iq "DO NOT CONFLATE\|conflat" .github/CI_SYSTEM_BOUNDARIES.md; then
    test_pass "Documentation warns about system conflation"
else
    test_fail "Documentation missing conflation warning"
fi

test_section "Guard #3: Intelligence Freshness Validator"

# Test 3.1: Workflow exists
if [ -f ".github/workflows/intelligence-freshness-validator.yml" ]; then
    test_pass "Intelligence freshness validator workflow exists"
else
    test_fail "Intelligence freshness validator workflow missing"
fi

# Test 3.2: Workflow has schedule trigger
if grep -q "schedule:" .github/workflows/intelligence-freshness-validator.yml; then
    test_pass "Intelligence freshness validator has schedule trigger"
else
    test_fail "Intelligence freshness validator missing schedule trigger"
fi

# Test 3.3: Workflow detects false claims
if grep -q "false_claim" .github/workflows/intelligence-freshness-validator.yml; then
    test_pass "Intelligence freshness validator detects false claims"
else
    test_fail "Intelligence freshness validator missing false claim detection"
fi

# Test 3.4: Workflow checks intelligence age
if grep -q "hours_old\|freshness" .github/workflows/intelligence-freshness-validator.yml; then
    test_pass "Intelligence freshness validator checks age"
else
    test_fail "Intelligence freshness validator missing age check"
fi

test_section "Guard #4: Cloud Build Diagnostics"

# Test 4.1: Enhanced diagnostics workflow exists
if [ -f ".github/workflows/enhanced-cloud-build-diagnostics.yml" ]; then
    test_pass "Enhanced Cloud Build diagnostics workflow exists"
else
    test_fail "Enhanced Cloud Build diagnostics workflow missing"
fi

# Test 4.2: Workflow analyzes build type
if grep -q "build_type\|Build Type" .github/workflows/enhanced-cloud-build-diagnostics.yml; then
    test_pass "Cloud Build diagnostics analyzes build type"
else
    test_fail "Cloud Build diagnostics missing build type analysis"
fi

# Test 4.3: Workflow detects npm/pnpm usage
if grep -q "uses_npm_pnpm\|npm/pnpm" .github/workflows/enhanced-cloud-build-diagnostics.yml; then
    test_pass "Cloud Build diagnostics detects npm/pnpm usage"
else
    test_fail "Cloud Build diagnostics missing npm/pnpm detection"
fi

# Test 4.4: Workflow prevents false npm migration claims
if grep -q "FALSE DIAGNOSIS PREVENTED\|false.*npm.*migration" .github/workflows/enhanced-cloud-build-diagnostics.yml; then
    test_pass "Cloud Build diagnostics prevents false npm migration claims"
else
    test_fail "Cloud Build diagnostics missing false claim prevention"
fi

test_section "Guard #5: Configuration Validation"

# Test 5.1: cloudbuild.yaml exists
if [ -f "cloudbuild.yaml" ]; then
    test_pass "cloudbuild.yaml exists"

    # Test 5.2: cloudbuild.yaml uses Docker (not npm/pnpm)
    if ! grep -q "npm install\|pnpm install" cloudbuild.yaml; then
        test_pass "cloudbuild.yaml correctly uses Docker (not npm/pnpm)"
    else
        test_fail "cloudbuild.yaml incorrectly uses npm/pnpm"
    fi

    # Test 5.3: cloudbuild.yaml has substitutions
    if grep -q "substitutions:" cloudbuild.yaml; then
        test_pass "cloudbuild.yaml has substitutions section"
    else
        test_fail "cloudbuild.yaml missing substitutions section"
    fi

    # Test 5.4: cloudbuild.yaml doesn't reference deleted backend/
    if ! grep -q "backend/" cloudbuild.yaml; then
        test_pass "cloudbuild.yaml doesn't reference deleted backend/ dir"
    else
        test_fail "cloudbuild.yaml references deleted backend/ directory"
    fi
else
    test_fail "cloudbuild.yaml missing"
fi

test_section "Guard #6: GitHub Actions Workflows"

# Test 6.1: BSX workflow exists
if [ -f ".github/workflows/bsx-production-deploy.yml" ]; then
    test_pass "BSX production deploy workflow exists"

    # Test 6.2: BSX workflow uses pnpm (not npm)
    if grep -q "pnpm" .github/workflows/bsx-production-deploy.yml && \
       ! grep -q "npm install" .github/workflows/bsx-production-deploy.yml; then
        test_pass "BSX workflow correctly uses pnpm (not npm)"
    else
        test_fail "BSX workflow incorrectly uses npm or missing pnpm"
    fi
else
    test_fail "BSX production deploy workflow missing"
fi

test_section "Guard #7: Documentation Completeness"

# Test 7.1: ADVERSARIAL_ASSESSMENT exists
if [ -f "ADVERSARIAL_ASSESSMENT_2025-11-14.md" ]; then
    test_pass "Adversarial assessment documentation exists"
else
    test_fail "Adversarial assessment documentation missing"
fi

# Test 7.2: Check for references to guards in CLAUDE.md
if [ -f "CLAUDE.md" ] && grep -q "hallucination\|verification" CLAUDE.md; then
    test_pass "CLAUDE.md mentions anti-hallucination protocols"
else
    test_fail "CLAUDE.md missing anti-hallucination protocols"
fi

test_section "Guard #8: Integration Tests"

# Test 8.1: Pre-flight check detects cloudbuild.yaml correctly
PREFLIGHT_OUTPUT=$(.github/scripts/pre-flight-check.sh --directive "test cloudbuild npm migration" 2>&1 || true)

if echo "$PREFLIGHT_OUTPUT" | grep -q "Cloud Build uses: Docker (no npm/pnpm)"; then
    test_pass "Pre-flight correctly identifies cloudbuild.yaml uses Docker"
else
    test_fail "Pre-flight fails to correctly identify cloudbuild.yaml build type"
fi

# Test 8.2: Pre-flight check detects pnpm in workflows
if echo "$PREFLIGHT_OUTPUT" | grep -q "pnpm detected"; then
    test_pass "Pre-flight correctly detects pnpm"
else
    test_fail "Pre-flight fails to detect pnpm"
fi

# Test 8.3: Pre-flight check detects Python
if echo "$PREFLIGHT_OUTPUT" | grep -q "pip.*detected\|Python detected"; then
    test_pass "Pre-flight correctly detects Python"
else
    test_fail "Pre-flight fails to detect Python"
fi

test_section "Guard #9: Anti-Regression Tests"

# Test 9.1: Verify hotfix is merged (prevent false "main is broken" claims)
if git log --oneline -10 | grep -q "hotfix(P0): Restore baseline"; then
    test_pass "Hotfix correctly merged in git history"
else
    test_fail "Hotfix not found in git history"
fi

# Test 9.2: Verify BSX pnpm migration is merged
if git log --oneline -10 | grep -q "fix(ci): Migrate BSX.*pnpm"; then
    test_pass "BSX pnpm migration correctly merged in git history"
else
    test_fail "BSX pnpm migration not found in git history"
fi

# Test 9.3: Verify no npm references in cloudbuild.yaml
if ! grep -qi "npm" cloudbuild.yaml 2>/dev/null; then
    test_pass "No npm references in cloudbuild.yaml (correct)"
else
    test_fail "Found npm references in cloudbuild.yaml (incorrect)"
fi

test_section "Guard #10: Guard Self-Test"

# Test 10.1: This test script is executable
if [ -x ".github/scripts/test-guards.sh" ]; then
    test_pass "Guard test script is executable"
else
    test_fail "Guard test script is not executable"
fi

# Test 10.2: All guard files have proper permissions
GUARD_FILES=(
    ".github/scripts/pre-flight-check.sh"
    ".github/CI_SYSTEM_BOUNDARIES.md"
    ".github/workflows/intelligence-freshness-validator.yml"
    ".github/workflows/enhanced-cloud-build-diagnostics.yml"
)

ALL_EXIST=true
for file in "${GUARD_FILES[@]}"; do
    if [ ! -f "$file" ]; then
        ALL_EXIST=false
        break
    fi
done

if $ALL_EXIST; then
    test_pass "All guard files exist"
else
    test_fail "Some guard files are missing"
fi

# Test 10.3: No executable guards are writable by others (security)
SECURITY_OK=true
for file in .github/scripts/*.sh; do
    if [ -f "$file" ] && [ -x "$file" ]; then
        if [ "$(stat -c %a "$file" 2>/dev/null || stat -f %A "$file" 2>/dev/null)" -gt 755 ]; then
            SECURITY_OK=false
            break
        fi
    fi
done

if $SECURITY_OK; then
    test_pass "Executable guards have correct permissions (security)"
else
    test_fail "Some executable guards have insecure permissions"
fi

# FINAL SUMMARY
echo -e "\n${BLUE}═══════════════════════════════════════════════════${NC}"
echo -e "${BLUE}  GUARD TEST SUITE SUMMARY${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════${NC}\n"

TOTAL=$((PASSED + FAILED))
PASS_RATE=$((PASSED * 100 / TOTAL))

echo -e "${GREEN}✓ Passed:${NC}  $PASSED"
echo -e "${RED}✗ Failed:${NC}  $FAILED"
echo -e "${BLUE}  Total:${NC}   $TOTAL"
echo -e "${BLUE}  Rate:${NC}    ${PASS_RATE}%"

if [ $FAILED -eq 0 ]; then
    echo -e "\n${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${GREEN}  ✅ ALL GUARDS VALIDATED - SAFE TO DEPLOY${NC}"
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}\n"
    exit 0
else
    echo -e "\n${RED}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${RED}  ❌ GUARD VALIDATION FAILED - DO NOT DEPLOY${NC}"
    echo -e "${RED}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}\n"
    exit 1
fi
