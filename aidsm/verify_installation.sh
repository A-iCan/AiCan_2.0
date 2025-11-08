#!/bin/bash
# verify_installation.sh - Verify AiDSM framework installation
# Run this script to ensure all components are properly installed

set -euo pipefail

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

CHECKS_PASSED=0
CHECKS_FAILED=0

check() {
    local name=$1
    local command=$2

    if eval "$command" &> /dev/null; then
        echo -e "${GREEN}✓${NC} $name"
        ((CHECKS_PASSED++))
    else
        echo -e "${RED}✗${NC} $name"
        ((CHECKS_FAILED++))
    fi
}

echo "AiDSM Framework Installation Verification"
echo "=========================================="
echo ""

echo "Directory Structure:"
check "slots/ directory" "[[ -d slots ]]"
check "automation/ directory" "[[ -d automation ]]"
check "results/ directory" "[[ -d results ]]"
echo ""

echo "Hypothesis Slots:"
check "slot_1_hypothesis_a.py" "[[ -f slots/slot_1_hypothesis_a.py ]]"
check "slot_2_hypothesis_b.py" "[[ -f slots/slot_2_hypothesis_b.py ]]"
check "slot_3_hypothesis_c.py" "[[ -f slots/slot_3_hypothesis_c.py ]]"
check "slot_config.json" "[[ -f slots/slot_config.json ]]"
echo ""

echo "Automation Scripts:"
check "parallel_executor.sh" "[[ -x automation/parallel_executor.sh ]]"
check "test_harness.py" "[[ -x automation/test_harness.py ]]"
check "npp_scorer.py" "[[ -x automation/npp_scorer.py ]]"
check "regression_gates.sh" "[[ -x automation/regression_gates.sh ]]"
echo ""

echo "Configuration Files:"
check "outcome_locks.jsonl" "[[ -f results/outcome_locks.jsonl ]]"
check "AIDSM_FRAMEWORK.md" "[[ -f AIDSM_FRAMEWORK.md ]]"
check "README.md" "[[ -f README.md ]]"
echo ""

echo "System Prerequisites:"
check "python3 available" "command -v python3"
check "jq available" "command -v jq"
check "git available" "command -v git"
check "gh available" "command -v gh"
echo ""

echo "Python Script Validation:"
check "test_harness.py syntax" "python3 -m py_compile automation/test_harness.py"
check "npp_scorer.py syntax" "python3 -m py_compile automation/npp_scorer.py"
check "slot_1 syntax" "python3 -m py_compile slots/slot_1_hypothesis_a.py"
check "slot_2 syntax" "python3 -m py_compile slots/slot_2_hypothesis_b.py"
check "slot_3 syntax" "python3 -m py_compile slots/slot_3_hypothesis_c.py"
echo ""

echo "Configuration Validation:"
check "slot_config.json valid JSON" "jq empty slots/slot_config.json"
check "outcome_locks.jsonl valid JSONL" "[[ \$(wc -l < results/outcome_locks.jsonl) -ge 1 ]]"
echo ""

echo "=========================================="
echo "Verification Complete"
echo "Passed: $CHECKS_PASSED"
echo "Failed: $CHECKS_FAILED"
echo "=========================================="

if [[ $CHECKS_FAILED -eq 0 ]]; then
    echo -e "${GREEN}✓ All checks passed - AiDSM framework ready to use${NC}"
    echo ""
    echo "Quick start:"
    echo "  ./automation/parallel_executor.sh"
    exit 0
else
    echo -e "${RED}✗ Some checks failed - review errors above${NC}"
    exit 1
fi
