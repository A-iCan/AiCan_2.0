#!/bin/bash

# Deployment Verification Script for License Verification Endpoint
# Usage: ./verify-deployment.sh [BASE_URL]
# Example: ./verify-deployment.sh https://devage-api-XXXXXX.run.app

set -e

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default URL or use provided argument (update with your Cloud Run URL)
BASE_URL="${1:-https://devage-api.run.app}"
ENDPOINT="${BASE_URL}/api/verify-license"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}License Verification Endpoint Test${NC}"
echo -e "${BLUE}========================================${NC}"
echo -e "Testing endpoint: ${ENDPOINT}\n"

# Test counter
PASSED=0
FAILED=0

# Test 1: GET request (should return 405)
echo -e "${YELLOW}Test 1: GET request (expecting 405 Method Not Allowed)${NC}"
RESPONSE=$(curl -s -w "\n%{http_code}" -X GET "${ENDPOINT}")
HTTP_CODE=$(echo "$RESPONSE" | tail -n 1)
BODY=$(echo "$RESPONSE" | head -n -1)

if [ "$HTTP_CODE" = "405" ]; then
  echo -e "${GREEN}✅ PASSED${NC} - Status: ${HTTP_CODE}"
  echo -e "Response: ${BODY}\n"
  ((PASSED++))
else
  echo -e "${RED}❌ FAILED${NC} - Expected 405, got ${HTTP_CODE}"
  echo -e "Response: ${BODY}\n"
  ((FAILED++))
fi

# Test 2: POST without body (should return 400)
echo -e "${YELLOW}Test 2: POST without body (expecting 400 Bad Request)${NC}"
RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "${ENDPOINT}" -H "Content-Type: application/json")
HTTP_CODE=$(echo "$RESPONSE" | tail -n 1)
BODY=$(echo "$RESPONSE" | head -n -1)

if [ "$HTTP_CODE" = "400" ]; then
  echo -e "${GREEN}✅ PASSED${NC} - Status: ${HTTP_CODE}"
  echo -e "Response: ${BODY}\n"
  ((PASSED++))
else
  echo -e "${RED}❌ FAILED${NC} - Expected 400, got ${HTTP_CODE}"
  echo -e "Response: ${BODY}\n"
  ((FAILED++))
fi

# Test 3: POST with empty object (should return 400)
echo -e "${YELLOW}Test 3: POST with empty object (expecting 400 Bad Request)${NC}"
RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "${ENDPOINT}" \
  -H "Content-Type: application/json" \
  -d '{}')
HTTP_CODE=$(echo "$RESPONSE" | tail -n 1)
BODY=$(echo "$RESPONSE" | head -n -1)

if [ "$HTTP_CODE" = "400" ]; then
  echo -e "${GREEN}✅ PASSED${NC} - Status: ${HTTP_CODE}"
  echo -e "Response: ${BODY}\n"
  ((PASSED++))
else
  echo -e "${RED}❌ FAILED${NC} - Expected 400, got ${HTTP_CODE}"
  echo -e "Response: ${BODY}\n"
  ((FAILED++))
fi

# Test 4: POST with invalid license format (should return 401)
echo -e "${YELLOW}Test 4: POST with invalid license format (expecting 401 Unauthorized)${NC}"
RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "${ENDPOINT}" \
  -H "Content-Type: application/json" \
  -d '{"licenseKey": "invalid-key-format"}')
HTTP_CODE=$(echo "$RESPONSE" | tail -n 1)
BODY=$(echo "$RESPONSE" | head -n -1)

if [ "$HTTP_CODE" = "401" ]; then
  echo -e "${GREEN}✅ PASSED${NC} - Status: ${HTTP_CODE}"
  echo -e "Response: ${BODY}\n"
  ((PASSED++))
else
  echo -e "${RED}❌ FAILED${NC} - Expected 401, got ${HTTP_CODE}"
  echo -e "Response: ${BODY}\n"
  ((FAILED++))
fi

# Test 5: POST with valid license (should return 200)
echo -e "${YELLOW}Test 5: POST with valid license (expecting 200 OK)${NC}"
RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "${ENDPOINT}" \
  -H "Content-Type: application/json" \
  -d '{"licenseKey": "AICA-1234-5678-9012", "productId": "aican-pro", "userId": "test-user"}')
HTTP_CODE=$(echo "$RESPONSE" | tail -n 1)
BODY=$(echo "$RESPONSE" | head -n -1)

if [ "$HTTP_CODE" = "200" ]; then
  echo -e "${GREEN}✅ PASSED${NC} - Status: ${HTTP_CODE}"
  echo -e "Response: ${BODY}\n"
  ((PASSED++))
else
  echo -e "${RED}❌ FAILED${NC} - Expected 200, got ${HTTP_CODE}"
  echo -e "Response: ${BODY}\n"
  ((FAILED++))
fi

# Test 6: OPTIONS request (CORS preflight, should return 200)
echo -e "${YELLOW}Test 6: OPTIONS request for CORS (expecting 200 OK)${NC}"
RESPONSE=$(curl -s -w "\n%{http_code}" -X OPTIONS "${ENDPOINT}" \
  -H "Origin: https://example.com" \
  -H "Access-Control-Request-Method: POST")
HTTP_CODE=$(echo "$RESPONSE" | tail -n 1)

if [ "$HTTP_CODE" = "200" ]; then
  echo -e "${GREEN}✅ PASSED${NC} - Status: ${HTTP_CODE}"
  echo -e "CORS preflight successful\n"
  ((PASSED++))
else
  echo -e "${RED}❌ FAILED${NC} - Expected 200, got ${HTTP_CODE}"
  ((FAILED++))
fi

# Summary
echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Test Summary${NC}"
echo -e "${BLUE}========================================${NC}"
echo -e "Total Tests: $((PASSED + FAILED))"
echo -e "${GREEN}Passed: ${PASSED}${NC}"
echo -e "${RED}Failed: ${FAILED}${NC}"

if [ "$FAILED" -eq 0 ]; then
  echo -e "\n${GREEN}🎉 All tests passed! Endpoint is working correctly.${NC}"
  exit 0
else
  echo -e "\n${RED}❌ Some tests failed. Please check the deployment.${NC}"
  exit 1
fi
