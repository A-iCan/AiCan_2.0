#!/bin/bash
# test-extension.sh
# Automated testing script for AiCan Read extension

set -e

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🧪 AiCan Read Extension - Automated Test Suite"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Configuration
BACKEND_URL="http://localhost:4820/api/pipeline"
BACKEND_PORT=4820
TEST_OUTPUT_DIR="./test-results-$(date +%Y%m%d-%H%M%S)"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test counters
TESTS_RUN=0
TESTS_PASSED=0
TESTS_FAILED=0

# Create test output directory
mkdir -p "$TEST_OUTPUT_DIR"

echo "📁 Test output directory: $TEST_OUTPUT_DIR"
echo ""

# Function to run a test
run_test() {
  local test_name="$1"
  local test_command="$2"
  
  TESTS_RUN=$((TESTS_RUN + 1))
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo "Test $TESTS_RUN: $test_name"
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  
  if eval "$test_command"; then
    echo -e "${GREEN}✅ PASS${NC}: $test_name"
    TESTS_PASSED=$((TESTS_PASSED + 1))
    return 0
  else
    echo -e "${RED}❌ FAIL${NC}: $test_name"
    TESTS_FAILED=$((TESTS_FAILED + 1))
    return 1
  fi
}

# TEST 1: Backend Health Check
run_test "Backend Health Check" "
  ps aux | grep -q extraction-server && \
  lsof -i :$BACKEND_PORT | grep -q LISTEN
"

# TEST 2: Backend Endpoint Test
run_test "Backend Endpoint Response" "
  curl -s -X POST $BACKEND_URL \
    -H 'Content-Type: application/json' \
    -d '{\"manifest\":{\"title\":\"Test\",\"createdAt\":\"2025-10-29T00:00:00Z\",\"slides\":[{\"id\":\"1\",\"title\":\"Test\",\"caption\":\"Test\",\"image\":null,\"audio\":null}]}}' \
    -o '$TEST_OUTPUT_DIR/backend-response.json' && \
  test -f '$TEST_OUTPUT_DIR/backend-response.json'
"

# TEST 3: Extension Files Exist
run_test "Extension Files Present" "
  test -f manifest.json && \
  test -f sw.js && \
  test -f content.js && \
  test -f README.md
"

# TEST 4: Manifest.json Valid
run_test "Manifest JSON Valid" "
  cat manifest.json | jq . > /dev/null 2>&1
"

# TEST 5: Check manifest version
run_test "Manifest Version Correct" "
  VERSION=\$(cat manifest.json | jq -r '.version')
  test \"\$VERSION\" = \"0.3.0\"
"

# TEST 6: Check required permissions
run_test "Required Permissions Present" "
  cat manifest.json | jq -e '.permissions | contains([\"activeTab\",\"scripting\",\"storage\",\"debugger\"])' > /dev/null
"

# TEST 7: Service worker file exists
run_test "Service Worker Exists" "
  SW=\$(cat manifest.json | jq -r '.background.service_worker')
  test -f \"\$SW\"
"

# TEST 8: Content script registered
run_test "Content Script Registered" "
  cat manifest.json | jq -e '.content_scripts[0].matches[] | select(. == \"https://gemini.google.com/*\")' > /dev/null
"

# Summary
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 TEST RESULTS SUMMARY"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Tests Run:    $TESTS_RUN"
echo -e "Tests Passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests Failed: ${RED}$TESTS_FAILED${NC}"
echo ""

if [ $TESTS_FAILED -eq 0 ]; then
  echo -e "${GREEN}✅ ALL TESTS PASSED${NC}"
  echo ""
  echo "🎉 Extension is ready for manual testing!"
  echo ""
  echo "Next steps:"
  echo "1. Load extension in Chrome (chrome://extensions)"
  echo "2. Configure BACKEND_URL in extension Options"
  echo "3. Navigate to gemini.google.com"
  echo "4. Generate a storybook and test capture"
  exit 0
else
  echo -e "${RED}❌ SOME TESTS FAILED${NC}"
  echo ""
  echo "Please fix the issues above before proceeding."
  exit 1
fi

