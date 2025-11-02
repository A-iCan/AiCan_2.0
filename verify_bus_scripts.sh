#!/usr/bin/env bash
# Bus Script Verification & Testing Suite
# Run this in Cursor IDE Terminal to verify all agent bus scripts
# Per SOP v13 - AiDSM Framework (H0M, F2S2, NNP)

set -uo pipefail  # Removed -e to allow test failures without exit

# Configuration
BUS_DIR="DevAge/bus"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "======================================"
echo "  Bus Scripts Verification Suite"
echo "  SOP v13 Compliance Check"
echo "======================================"
echo ""

# H0M: Hypothesis-Outcome-Measurement
echo "H0 (Null Hypothesis): All agent bus scripts are functional and accurate"
echo ""

# Test Suite
TESTS_PASSED=0
TESTS_FAILED=0

# Test 1: Syntax Check
echo "Test 1: Syntax Check"
echo "-------------------"
for script in ${BUS_DIR}/*_bus_append.sh; do
  agent=$(basename "$script" | cut -d_ -f1 | tr '[:lower:]' '[:upper:]')
  if bash -n "$script" 2>/dev/null; then
    echo -e "${GREEN}✅${NC} $agent: Syntax valid"
    ((TESTS_PASSED++))
  else
    echo -e "${RED}❌${NC} $agent: Syntax error"
    ((TESTS_FAILED++))
  fi
done
echo ""

# Test 2: Path Detection
echo "Test 2: Path Detection"
echo "----------------------"
if [[ -f "${BUS_DIR}/bus_path.sh" ]]; then
  echo -e "${GREEN}✅${NC} bus_path.sh exists"
  
  # Test sourcing
  if source "${BUS_DIR}/bus_path.sh" 2>/dev/null; then
    echo -e "${GREEN}✅${NC} bus_path.sh sources correctly"
    echo "   Detected path: $BUS_FILE"
    
    if [[ -f "$BUS_FILE" ]]; then
      echo -e "${GREEN}✅${NC} Bus file accessible: $BUS_FILE"
      ((TESTS_PASSED+=3))
    else
      echo -e "${RED}❌${NC} Bus file not found: $BUS_FILE"
      ((TESTS_FAILED++))
    fi
  else
    echo -e "${RED}❌${NC} bus_path.sh has errors"
    ((TESTS_FAILED+=2))
  fi
else
  echo -e "${RED}❌${NC} bus_path.sh not found"
  ((TESTS_FAILED+=3))
fi
echo ""

# Test 3: Functional Test (each agent)
echo "Test 3: Functional Tests"
echo "------------------------"
for agent in GH CG GG CC CD; do
  SCRIPT="${BUS_DIR}/${agent,,}_bus_append.sh"
  
  # Create test message
  MSG=$(cat <<JSON
{"from":"${agent}","to":["ALL"],"type":"STATUS","priority":"P3","sop":"v13","stream":"infrastructure","correlation_id":"verify-${agent,,}-$(date +%s)","ts":"${TIMESTAMP}","payload":{"status":"ACK","summary":"Verification test for ${agent}"}}
JSON
)
  
  # Run script
  if OUTPUT=$(bash "$SCRIPT" "$MSG" 2>&1); then
    # Verify message in bus
    if tail -1 "${BUS_DIR}/message_bus.jsonl" | jq -e ".from == \"${agent}\"" > /dev/null 2>&1; then
      echo -e "${GREEN}✅${NC} $agent: Write successful & verified"
      ((TESTS_PASSED++))
    else
      echo -e "${RED}❌${NC} $agent: Write succeeded but message not in bus"
      ((TESTS_FAILED++))
    fi
  else
    echo -e "${RED}❌${NC} $agent: Write failed"
    echo "   Error: $OUTPUT"
    ((TESTS_FAILED++))
  fi
done
echo ""

# Test 4: Error Handling
echo "Test 4: Error Handling"
echo "---------------------"

# Test 4a: No arguments (disable pipefail for this test)
set +o pipefail
if bash "${BUS_DIR}/gh_bus_append.sh" 2>&1 | grep -q "Usage:"; then
  echo -e "${GREEN}✅${NC} Correctly rejects missing argument"
  ((TESTS_PASSED++))
else
  echo -e "${RED}❌${NC} Failed to reject missing argument"
  ((TESTS_FAILED++))
fi
set -o pipefail

# Test 4b: Invalid JSON (disable pipefail for this test)
set +o pipefail
if bash "${BUS_DIR}/gh_bus_append.sh" 'not json' 2>&1 | grep -q "ERROR: Invalid JSON"; then
  echo -e "${GREEN}✅${NC} Correctly rejects invalid JSON"
  ((TESTS_PASSED++))
else
  echo -e "${RED}❌${NC} Failed to reject invalid JSON"
  ((TESTS_FAILED++))
fi
set -o pipefail
echo ""

# Test 5: Dependency Check
echo "Test 5: Dependencies"
echo "-------------------"
if command -v jq >/dev/null 2>&1; then
  echo -e "${GREEN}✅${NC} jq is installed ($(jq --version))"
  ((TESTS_PASSED++))
else
  echo -e "${RED}❌${NC} jq is NOT installed (required for scripts)"
  ((TESTS_FAILED++))
fi
echo ""

# Calculate Results
TOTAL_TESTS=$((TESTS_PASSED + TESTS_FAILED))
SUCCESS_RATE=$(awk "BEGIN {printf \"%.1f\", ($TESTS_PASSED/$TOTAL_TESTS)*100}")

echo "======================================"
echo "  Test Results (H0M Measurement)"
echo "======================================"
echo "Total Tests:   $TOTAL_TESTS"
echo -e "Passed:        ${GREEN}$TESTS_PASSED${NC}"
echo -e "Failed:        ${RED}$TESTS_FAILED${NC}"
echo "Success Rate:  ${SUCCESS_RATE}%"
echo ""

# NNP Score Calculation
# NNP = Success Rate / 100 (normalized to 0.0-1.0)
NNP=$(awk "BEGIN {printf \"%.2f\", $SUCCESS_RATE/100}")

echo "NNP Score:     $NNP"
echo ""

# KIO Decision
if (( $(echo "$NNP >= 0.70" | bc -l) )); then
  echo -e "${GREEN}KIO Decision: KEEP${NC} (NNP ≥ 0.70)"
  echo "All scripts are production-ready"
  exit 0
elif (( $(echo "$NNP >= 0.40" | bc -l) )); then
  echo -e "${YELLOW}KIO Decision: INTEGRATE${NC} (0.40 ≤ NNP < 0.70)"
  echo "Scripts need minor fixes before production"
  exit 1
else
  echo -e "${RED}KIO Decision: OMIT${NC} (NNP < 0.40)"
  echo "Scripts require major rework"
  exit 2
fi
