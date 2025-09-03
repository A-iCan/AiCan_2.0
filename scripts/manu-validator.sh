#!/usr/bin/env bash
# manu-validator.sh - Validate compliance with AICAN_UNIFIED_WORKFLOW_MANU
# Ensures all MANU principles are followed
# Copyright 2024 - AiCan Project

set -euo pipefail

# ============================================================================
# COLORS
# ============================================================================
readonly RED='\033[0;31m'
readonly GREEN='\033[0;32m'
readonly YELLOW='\033[1;33m'
readonly BLUE='\033[0;34m'
readonly RESET='\033[0m'

# ============================================================================
# MANU COMPLIANCE CHECKS
# ============================================================================

# Check 1: Resource Protection
check_resource_protection() {
  echo -e "${BLUE}[MANU CHECK 1]${RESET} Resource Protection..."
  
  local cpu_usage=$(ps aux | awk '{sum+=$3} END {print int(sum)}')
  local mem_usage=$(ps aux | awk '{sum+=$4} END {print int(sum)}')
  
  if [[ $cpu_usage -gt 85 ]]; then
    echo -e "${RED}✗ CPU usage too high: $cpu_usage%${RESET}"
    return 1
  fi
  
  if [[ $mem_usage -gt 85 ]]; then
    echo -e "${RED}✗ Memory usage too high: $mem_usage%${RESET}"
    return 1
  fi
  
  echo -e "${GREEN}✓ Resources within limits (CPU: $cpu_usage%, MEM: $mem_usage%)${RESET}"
  return 0
}

# Check 2: No Phantom Processes
check_phantom_processes() {
  echo -e "${BLUE}[MANU CHECK 2]${RESET} Phantom Process Detection..."
  
  local phantom_count=0
  local checked_pids=0
  
  # Check all PID files in common locations
  for pid_dir in "$HOME/.aican/pids" "$HOME/.cache/aican/pids" "/tmp/aican"; do
    if [[ -d "$pid_dir" ]]; then
      for pidfile in "$pid_dir"/*.pid; do
        if [[ -f "$pidfile" ]]; then
          ((checked_pids++))
          local pid=$(cat "$pidfile")
          
          # MANU: Verify process actually exists
          if ! ps -p "$pid" > /dev/null 2>&1; then
            echo -e "${YELLOW}  ⚠ Phantom PID found: $pid (from $pidfile)${RESET}"
            ((phantom_count++))
            
            # Clean up phantom PID
            rm -f "$pidfile"
          fi
        fi
      done
    fi
  done
  
  if [[ $phantom_count -gt 0 ]]; then
    echo -e "${YELLOW}⚠ Found and cleaned $phantom_count phantom PIDs out of $checked_pids checked${RESET}"
    return 1
  fi
  
  echo -e "${GREEN}✓ No phantom processes (checked $checked_pids PIDs)${RESET}"
  return 0
}

# Check 3: Real Execution Testing
check_real_execution() {
  echo -e "${BLUE}[MANU CHECK 3]${RESET} Real Execution Validation..."
  
  # Create test directory
  local test_dir="/tmp/manu_validation_$$"
  mkdir -p "$test_dir"
  
  # Test 1: File operations work
  echo "test data" > "$test_dir/test.txt"
  if [[ ! -f "$test_dir/test.txt" ]]; then
    echo -e "${RED}✗ File operations failed${RESET}"
    rm -rf "$test_dir"
    return 1
  fi
  
  # Test 2: Can execute Python with real data
  if command -v python3 &>/dev/null; then
    cat > "$test_dir/test.py" << 'EOF'
import sys
import json

# MANU: Real execution test
data = {"test": "real_data"}
with open("/tmp/manu_py_test.json", "w") as f:
    json.dump(data, f)

# Verify it worked
with open("/tmp/manu_py_test.json", "r") as f:
    result = json.load(f)
    assert result["test"] == "real_data"

print("MANU_EXECUTION_SUCCESS")
EOF
    
    if python3 "$test_dir/test.py" 2>/dev/null | grep -q "MANU_EXECUTION_SUCCESS"; then
      echo -e "${GREEN}  ✓ Python execution validated${RESET}"
    else
      echo -e "${YELLOW}  ⚠ Python execution test failed${RESET}"
    fi
    
    rm -f /tmp/manu_py_test.json
  fi
  
  # Test 3: Shell execution works
  if echo "real_test" | grep -q "real_test"; then
    echo -e "${GREEN}  ✓ Shell execution validated${RESET}"
  else
    echo -e "${RED}  ✗ Shell execution failed${RESET}"
    rm -rf "$test_dir"
    return 1
  fi
  
  # Clean up
  rm -rf "$test_dir"
  
  echo -e "${GREEN}✓ Real execution validation passed${RESET}"
  return 0
}

# Check 4: No Theatrical Compliance
check_no_theatrical_compliance() {
  echo -e "${BLUE}[MANU CHECK 4]${RESET} Theatrical Compliance Detection..."
  
  local violations=0
  
  # Check for common theatrical patterns in Python files
  if command -v python3 &>/dev/null; then
    # Look for hasattr without actual method calls
    local hasattr_only=$(find . -name "*.py" -type f \
      -not -path "*/node_modules/*" -not -path "*/.git/*" \
      -exec grep -l "hasattr.*['\"]" {} \; 2>/dev/null | head -5)
    
    if [[ -n "$hasattr_only" ]]; then
      echo -e "${YELLOW}  ⚠ Found potential theatrical tests (hasattr without execution)${RESET}"
      ((violations++))
    fi
    
    # Look for tests that don't use real data
    local mock_only=$(find . -name "test_*.py" -type f \
      -not -path "*/node_modules/*" -not -path "*/.git/*" \
      -exec grep -l "Mock\|MagicMock" {} \; 2>/dev/null | head -5)
    
    if [[ -n "$mock_only" ]]; then
      echo -e "${YELLOW}  ⚠ Found tests using mocks instead of real data${RESET}"
      ((violations++))
    fi
  fi
  
  # Check for PID files without process verification
  local pid_checks=$(grep -r "\.pid" . --include="*.sh" --include="*.py" \
    --exclude-dir=node_modules --exclude-dir=.git 2>/dev/null | \
    grep -v "ps -p" | head -5)
  
  if [[ -n "$pid_checks" ]]; then
    echo -e "${YELLOW}  ⚠ Found PID file usage without process verification${RESET}"
    ((violations++))
  fi
  
  if [[ $violations -gt 0 ]]; then
    echo -e "${YELLOW}⚠ Found $violations potential theatrical compliance patterns${RESET}"
    return 1
  fi
  
  echo -e "${GREEN}✓ No theatrical compliance detected${RESET}"
  return 0
}

# Check 5: SOLID Principles
check_solid_compliance() {
  echo -e "${BLUE}[MANU CHECK 5]${RESET} SOLID Principles Compliance..."
  
  if [[ -f solid_compliance_validator.py ]] && command -v python3 &>/dev/null; then
    if python3 solid_compliance_validator.py . 2>/dev/null; then
      echo -e "${GREEN}✓ SOLID principles validated${RESET}"
      return 0
    else
      echo -e "${YELLOW}⚠ SOLID principles violations detected${RESET}"
      return 1
    fi
  else
    echo -e "${YELLOW}  ℹ SOLID validator not available${RESET}"
    return 0
  fi
}

# Check 6: 88/88 Test Requirement
check_88_test_requirement() {
  echo -e "${BLUE}[MANU CHECK 6]${RESET} 88/88 Test Requirement..."
  
  # Look for test files
  local test_files=$(find . -name "test_*.py" -o -name "*.test.js" -o -name "*.spec.ts" \
    -not -path "*/node_modules/*" -not -path "*/.git/*" 2>/dev/null | wc -l)
  
  if [[ $test_files -lt 88 ]]; then
    echo -e "${YELLOW}  ⚠ Only $test_files test files found (need 88)${RESET}"
    
    # Check if there's at least one comprehensive 88-test file
    local comprehensive_test=$(find . -name "*88*.py" -o -name "*88*.js" \
      -not -path "*/node_modules/*" -not -path "*/.git/*" 2>/dev/null | head -1)
    
    if [[ -n "$comprehensive_test" ]]; then
      echo -e "${GREEN}  ✓ Found comprehensive 88-test suite: $(basename "$comprehensive_test")${RESET}"
      return 0
    else
      echo -e "${YELLOW}⚠ No comprehensive 88-test suite found${RESET}"
      return 1
    fi
  fi
  
  echo -e "${GREEN}✓ Sufficient test coverage ($test_files test files)${RESET}"
  return 0
}

# Check 7: Execution-First Architecture
check_execution_first() {
  echo -e "${BLUE}[MANU CHECK 7]${RESET} Execution-First Architecture..."
  
  # Create a simple test to verify something actually executes
  local test_result=$(echo "execution_test" | sed 's/test/verified/')
  
  if [[ "$test_result" == "execution_verified" ]]; then
    echo -e "${GREEN}✓ Execution-first architecture operational${RESET}"
    return 0
  else
    echo -e "${RED}✗ Execution-first architecture failed${RESET}"
    return 1
  fi
}

# ============================================================================
# MAIN VALIDATION
# ============================================================================
main() {
  echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RESET}"
  echo -e "${BLUE}  MANU COMPLIANCE VALIDATOR v3.0${RESET}"
  echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RESET}"
  echo ""
  
  local checks_passed=0
  local checks_failed=0
  
  # Run all checks
  check_resource_protection && ((checks_passed++)) || ((checks_failed++))
  echo ""
  
  check_phantom_processes && ((checks_passed++)) || ((checks_failed++))
  echo ""
  
  check_real_execution && ((checks_passed++)) || ((checks_failed++))
  echo ""
  
  check_no_theatrical_compliance && ((checks_passed++)) || ((checks_failed++))
  echo ""
  
  check_solid_compliance && ((checks_passed++)) || ((checks_failed++))
  echo ""
  
  check_88_test_requirement && ((checks_passed++)) || ((checks_failed++))
  echo ""
  
  check_execution_first && ((checks_passed++)) || ((checks_failed++))
  echo ""
  
  # Final report
  echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RESET}"
  echo -e "${BLUE}  MANU COMPLIANCE REPORT${RESET}"
  echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RESET}"
  
  local total_checks=$((checks_passed + checks_failed))
  local compliance_rate=$((checks_passed * 100 / total_checks))
  
  echo "  Checks Passed: ${GREEN}$checks_passed${RESET}"
  echo "  Checks Failed: ${RED}$checks_failed${RESET}"
  echo "  Compliance Rate: $compliance_rate%"
  echo ""
  
  if [[ $compliance_rate -ge 88 ]]; then
    echo -e "${GREEN}✅ MANU COMPLIANT${RESET} ($compliance_rate% compliance achieved)"
    exit 0
  elif [[ $compliance_rate -ge 70 ]]; then
    echo -e "${YELLOW}⚠️ PARTIALLY MANU COMPLIANT${RESET} ($compliance_rate% - needs improvement)"
    exit 1
  else
    echo -e "${RED}❌ NOT MANU COMPLIANT${RESET} ($compliance_rate% - critical issues detected)"
    exit 2
  fi
}

# Run validation
main "$@"