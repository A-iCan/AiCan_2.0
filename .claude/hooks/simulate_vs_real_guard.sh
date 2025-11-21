#!/bin/bash
# Hallucination Guard: Simulate vs. Real Distinction Check
#
# Purpose: Prevent claiming simulated/mocked data validates real-world claims
#
# This guard detects the hallucination pattern:
# "Code that OUTPUTS proof" ≠ "Actual proof"
#
# Trigger: Before posting ANY validation claim to Team Bus
#
# Usage:
# ~/.claude/hooks/simulate_vs_real_guard.sh --check-claim "MergeProof reliability improved 16.98%"
# ~/.claude/hooks/simulate_vs_real_guard.sh --check-file "scripts/generate_mergeproof_comparison.py"
# ~/.claude/hooks/simulate_vs_real_guard.sh --validate-output "mergeproof_case_comparison.json"

set -e

SCRIPT_NAME="simulate_vs_real_guard.sh"
PROJECT_ROOT="${PROJECT_ROOT:-.}"

# Color codes
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
NC='\033[0m' # No Color

# Display help
show_help() {
    cat << 'EOF'
Hallucination Guard: Simulate vs. Real Distinction

USAGE:
    simulate_vs_real_guard.sh --check-claim "Your claim"
    simulate_vs_real_guard.sh --check-file "path/to/script.py"
    simulate_vs_real_guard.sh --validate-output "path/to/output.json"

OPTIONS:
    --check-claim <claim>       Check if claim can be supported by simulated data
    --check-file <path>         Analyze script for mock data generation
    --validate-output <path>    Check if output file contains simulated data
    --help                      Show this help message

PATTERNS DETECTED:
    ❌ SIMULATED: return {"value": 85}  (hardcoded number)
    ❌ SIMULATED: def run_baseline_test(): return {...}  (stub function)
    ❌ SIMULATED: "optimized_pass_rate = 97.3"  (hardcoded percentage)
    ✅ REAL: from production import metrics  (actual data import)
    ✅ REAL: customer_data = load_database()  (real data source)

EXIT CODES:
    0 = PASS (claim requires real execution, not simulated data)
    1 = FAIL (claim relies on simulated data, post retraction)
EOF
}

# Check claim against simulated data patterns
check_claim() {
    local claim="$1"

    echo "Analyzing claim: $claim"
    echo ""

    # Red flags for simulated data
    local red_flags=0

    # Check if claim uses percentage improvement without real execution
    if echo "$claim" | grep -iE "(improved|improved|increased|validation|proves|validates)" | grep -qE "([0-9]+(\.[0-9]+)?%|percentage|rate)"; then
        echo "⚠️  Claim includes percentage improvement metric"

        # Check if this was validated with real customer data or simulated
        if echo "$claim" | grep -iqE "(simulated|mock|fictional|test|comparison\\.json)"; then
            echo "❌ FAIL: Claim references simulated/mock data"
            red_flags=$((red_flags + 1))
        fi
    fi

    # Check for "validation" claims
    if echo "$claim" | grep -iq "validat"; then
        echo "⚠️  Claim uses 'validation' language"
        echo "   Rule: 'VALIDATED' requires real-world evidence, not mock data output"
        red_flags=$((red_flags + 1))
    fi

    if [ "$red_flags" -gt 0 ]; then
        echo ""
        echo -e "${RED}❌ FAILED: Claim requires real execution evidence${NC}"
        echo ""
        echo "Before posting this claim to Team Bus:"
        echo "1. Verify: Is this based on actual customer execution? (YES/NO)"
        echo "2. Verify: Did real processes run? (ps aux, curl, etc.)"
        echo "3. Verify: Is data from production, not mocked?"
        echo "4. If all NO: Revise claim to match reality"
        echo ""
        return 1
    else
        echo -e "${GREEN}✅ PASS: Claim structure acceptable (if backed by real evidence)${NC}"
        return 0
    fi
}

# Analyze script for mock data patterns
check_file() {
    local filepath="$1"

    if [ ! -f "$filepath" ]; then
        echo "❌ File not found: $filepath"
        return 1
    fi

    echo "Analyzing file for mock data patterns: $filepath"
    echo ""

    local mock_patterns=0

    # Pattern 1: Function returning hardcoded dict
    if grep -E "def (run_baseline|run_optimized|simulate_|generate_).*:$" "$filepath" -A 5 | grep -qE "return \{|return \["; then
        echo "⚠️  Found function returning hardcoded structure"
        echo "   Pattern: def run_baseline_test(): return {...}"
        mock_patterns=$((mock_patterns + 1))
    fi

    # Pattern 2: Hardcoded percentages/numbers in return values
    if grep -E "\"[^\"]*percent|\".*pass|\".*rate" "$filepath" | grep -qE "[0-9]+\.[0-9]+|[0-9]{2,3}"; then
        echo "⚠️  Found hardcoded metrics in return values"
        echo "   These are SIMULATED, not real measurements"
        mock_patterns=$((mock_patterns + 1))
    fi

    # Pattern 3: No actual data loading (no imports from production)
    if ! grep -qE "from (aican\.|production|database|customer|real)" "$filepath"; then
        echo "⚠️  No imports from real data sources"
        echo "   This script generates mock data, not real proof"
        mock_patterns=$((mock_patterns + 1))
    fi

    # Pattern 4: Comments indicating simulation
    if grep -iE "(simulate|mock|fictional|stub|test data|fake)" "$filepath" -q; then
        echo "⚠️  File explicitly marks data as simulated/mock"
        mock_patterns=$((mock_patterns + 1))
    fi

    echo ""
    if [ "$mock_patterns" -ge 2 ]; then
        echo -e "${RED}❌ FAILED: File generates SIMULATED data, not real proof${NC}"
        echo ""
        echo "This file should NOT be claimed to 'validate' real-world claims."
        echo "Use for: Testing infrastructure, understanding flow"
        echo "Do NOT use for: Proving product works with real customers"
        echo ""
        return 1
    elif [ "$mock_patterns" -eq 1 ]; then
        echo -e "${YELLOW}⚠️  WARNING: File may contain simulated data${NC}"
        echo "Before posting results to Team Bus, verify:"
        echo "1. Are these hardcoded test values or real data?"
        echo "2. Where did the data actually come from?"
        return 1
    else
        echo -e "${GREEN}✅ PASS: File appears to use real data sources${NC}"
        return 0
    fi
}

# Validate output for simulated data markers
validate_output() {
    local filepath="$1"

    if [ ! -f "$filepath" ]; then
        echo "❌ File not found: $filepath"
        return 1
    fi

    echo "Validating output for simulated data: $filepath"
    echo ""

    local is_simulated=0

    # Check if file has markers of simulation
    if grep -qE "test|baseline|optimized|fictional|mock|simulated" "$filepath"; then
        echo "⚠️  Output contains simulation markers (test, baseline, optimized)"
        is_simulated=$((is_simulated + 1))
    fi

    # Check if file name itself indicates test/mock
    if echo "$filepath" | grep -iqE "(test|mock|comparison|dummy|fake|stub)"; then
        echo "⚠️  Filepath indicates this is test/comparison data"
        is_simulated=$((is_simulated + 1))
    fi

    # Check for unrealistic metrics (too perfect)
    if grep -E "\"[a-z_]*rate[a-z_]*\": [0-9]+\.[0-9]+" "$filepath" | grep -qE "\: (100|99|0)\.[0-9]"; then
        echo "⚠️  Output contains suspiciously perfect metrics (100%, 0%, etc.)"
        is_simulated=$((is_simulated + 1))
    fi

    echo ""
    if [ "$is_simulated" -ge 2 ]; then
        echo -e "${RED}❌ FAILED: Output appears to contain SIMULATED data${NC}"
        echo ""
        echo "Correction needed:"
        echo "1. Do NOT post this as 'validation' or 'proof'"
        echo "2. Do NOT claim this proves the product works"
        echo "3. Label as: 'Test infrastructure validation' or 'Simulation results'"
        echo "4. Real proof comes from actual customer execution"
        return 1
    else
        echo -e "${GREEN}✅ PASS: Output structure acceptable${NC}"
        return 0
    fi
}

# Main execution
main() {
    if [ $# -eq 0 ]; then
        show_help
        return 1
    fi

    case "$1" in
        --check-claim)
            shift
            check_claim "$@"
            ;;
        --check-file)
            shift
            check_file "$@"
            ;;
        --validate-output)
            shift
            validate_output "$@"
            ;;
        --help)
            show_help
            ;;
        *)
            echo "Unknown option: $1"
            show_help
            return 1
            ;;
    esac
}

main "$@"
