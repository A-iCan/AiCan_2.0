#!/bin/bash
# Validation Tests for Cloud Build Fallback Mechanism
# Tests fallback logic without requiring GCP credentials

set -euo pipefail

# Test counter
TESTS_RUN=0
TESTS_PASSED=0
TESTS_FAILED=0

# Color codes for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_test() {
    echo -e "${YELLOW}[TEST $((TESTS_RUN + 1))]${NC} $1"
    TESTS_RUN=$((TESTS_RUN + 1))
}

pass() {
    echo -e "${GREEN}✓ PASS${NC}: $1"
    TESTS_PASSED=$((TESTS_PASSED + 1))
}

fail() {
    echo -e "${RED}✗ FAIL${NC}: $1"
    TESTS_FAILED=$((TESTS_FAILED + 1))
}

# Test 1: Fallback script exists and is executable
log_test "Fallback script exists and is executable"
if [ -f "scripts/cloud-build-with-fallback.sh" ] && [ -x "scripts/cloud-build-with-fallback.sh" ]; then
    pass "Fallback script is executable"
else
    fail "Fallback script missing or not executable"
fi

# Test 2: cloudbuild.yaml is valid YAML
log_test "cloudbuild.yaml is valid YAML"
if command -v python3 &> /dev/null; then
    if python3 -c "import yaml; yaml.safe_load(open('cloudbuild.yaml'))" 2>/dev/null; then
        pass "cloudbuild.yaml is valid YAML"
    else
        fail "cloudbuild.yaml has YAML syntax errors"
    fi
else
    echo "⚠️  SKIP: Python3 not available for YAML validation"
fi

# Test 3: cloudbuild.yaml contains fallback logic
log_test "cloudbuild.yaml contains required fallback steps"
if grep -q "setup-fallback" cloudbuild.yaml && \
   grep -q "build_status.txt" cloudbuild.yaml && \
   grep -q "use_fallback" cloudbuild.yaml && \
   grep -q "latest-stable" cloudbuild.yaml; then
    pass "All fallback steps present in cloudbuild.yaml"
else
    fail "Missing fallback steps in cloudbuild.yaml"
fi

# Test 4: Error handling with set +e
log_test "Build step uses proper error handling (set +e)"
if grep -A 5 "id: 'build-image'" cloudbuild.yaml | grep -q "set +e"; then
    pass "Build step has error handling enabled"
else
    fail "Build step missing 'set +e' error handling"
fi

# Test 5: Deployment type tracking
log_test "Deployment type is tracked in environment variables"
if grep -q "DEPLOYMENT_TYPE" cloudbuild.yaml; then
    pass "Deployment type tracking present"
else
    fail "Deployment type tracking missing"
fi

# Test 6: Health endpoint validation
log_test "Health endpoint validation is configured"
if grep -q "/health" cloudbuild.yaml; then
    pass "Health endpoint check present"
else
    fail "Health endpoint validation missing"
fi

# Test 7: Fallback script has required functions
log_test "Fallback script contains required functions"
required_functions=("build_image" "push_image" "deploy_to_cloud_run" "check_image_exists")
missing_functions=()

for func in "${required_functions[@]}"; do
    if ! grep -q "^$func()" "scripts/cloud-build-with-fallback.sh" && \
       ! grep -q "^function $func" "scripts/cloud-build-with-fallback.sh"; then
        missing_functions+=("$func")
    fi
done

if [ ${#missing_functions[@]} -eq 0 ]; then
    pass "All required functions present in fallback script"
else
    fail "Missing functions: ${missing_functions[*]}"
fi

# Test 8: Logging functions exist
log_test "Logging functions are implemented"
if grep -q "log_info" "scripts/cloud-build-with-fallback.sh" && \
   grep -q "log_error" "scripts/cloud-build-with-fallback.sh"; then
    pass "Logging functions implemented"
else
    fail "Logging functions missing"
fi

# Test 9: Three-tier fallback implemented
log_test "Three-tier fallback strategy implemented"
if grep -q "latest-stable" cloudbuild.yaml && \
   grep -q "latest" cloudbuild.yaml && \
   grep -q "COMMIT_SHA" cloudbuild.yaml; then
    pass "Three-tier fallback strategy present"
else
    fail "Incomplete fallback strategy"
fi

# Test 10: Documentation exists
log_test "Documentation file exists"
if [ -f "docs/CLOUD_BUILD_FALLBACK.md" ]; then
    pass "Documentation file exists"
else
    fail "Documentation file missing"
fi

# Test 11: Documentation completeness
log_test "Documentation contains key sections"
if [ -f "docs/CLOUD_BUILD_FALLBACK.md" ]; then
    required_sections=("Overview" "Fallback Strategy" "Usage" "Troubleshooting")
    missing_sections=()

    for section in "${required_sections[@]}"; do
        if ! grep -q "$section" "docs/CLOUD_BUILD_FALLBACK.md"; then
            missing_sections+=("$section")
        fi
    done

    if [ ${#missing_sections[@]} -eq 0 ]; then
        pass "All required documentation sections present"
    else
        fail "Missing documentation sections: ${missing_sections[*]}"
    fi
else
    fail "Cannot check documentation completeness - file missing"
fi

# Test 12: No hardcoded credentials
log_test "No hardcoded credentials in scripts"
if grep -E "(password|secret|key|token).*=.*['\"][^'\"]+['\"]" "scripts/cloud-build-with-fallback.sh" | grep -v "API_KEY\|SECRET" | grep -v "^\s*#"; then
    fail "Potential hardcoded credentials found"
else
    pass "No hardcoded credentials detected"
fi

# Test 13: Proper shebang in script
log_test "Fallback script has proper shebang"
if head -n 1 "scripts/cloud-build-with-fallback.sh" | grep -q "^#!/bin/bash"; then
    pass "Proper shebang present"
else
    fail "Missing or incorrect shebang"
fi

# Test 14: Exit on undefined variables
log_test "Script uses 'set -u' or 'set -euo pipefail'"
if grep -q "set -.*u" "scripts/cloud-build-with-fallback.sh"; then
    pass "Undefined variable protection enabled"
else
    fail "Missing 'set -u' protection"
fi

# Test 15: Timeout configuration
log_test "Appropriate timeouts are configured"
if grep -q "timeout:" cloudbuild.yaml && grep -q "1200s" cloudbuild.yaml; then
    pass "Timeouts configured"
else
    fail "Missing or incorrect timeout configuration"
fi

# Summary
echo ""
echo "========================================"
echo "Test Summary"
echo "========================================"
echo "Total Tests Run: $TESTS_RUN"
echo -e "${GREEN}Passed: $TESTS_PASSED${NC}"
echo -e "${RED}Failed: $TESTS_FAILED${NC}"
echo "========================================"

if [ $TESTS_FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All tests passed!${NC}"
    exit 0
else
    echo -e "${RED}✗ Some tests failed${NC}"
    exit 1
fi
