#!/bin/bash
# Hallucination Guard: Mandatory Evidence Requirement for Validation Claims
#
# Purpose: Ensure all "validation", "proof", "confirmed" claims require real evidence
#
# This guard prevents the pattern:
# "Infrastructure built" ≠ "Product validated"
# "Tests pass" ≠ "Feature works with customers"
# "Code written" ≠ "Real execution happened"
#
# Trigger: Before posting ANY claim to Team Bus about product validation/proof
#
# Usage:
# ~/.claude/hooks/evidence_requirement_guard.sh --check-message "Your Team Bus message"
# ~/.claude/hooks/evidence_requirement_guard.sh --evidence-checklist

set -e

SCRIPT_NAME="evidence_requirement_guard.sh"

# Color codes
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
NC='\033[0m' # No Color

# Display help
show_help() {
    cat << 'EOF'
Hallucination Guard: Mandatory Evidence Requirement

PURPOSE: Prevent infrastructure readiness being claimed as product validation

USAGE:
    evidence_requirement_guard.sh --check-message "Team Bus message text"
    evidence_requirement_guard.sh --evidence-checklist
    evidence_requirement_guard.sh --help

KEY PRINCIPLE:
    Infrastructure ≠ Validation
    Code ≠ Execution
    Tests ≠ Real Customers

EVIDENCE LEVELS (from weakest to strongest):
    Level 0: Code written, files exist
    Level 1: Tests pass, imports work
    Level 2: Infrastructure deployed
    Level 3: ← MIN FOR "READY" CLAIMS
    Level 4: Real execution on staging
    Level 5: Real customer production use ← MIN FOR "VALIDATED" CLAIMS

CLAIM LEVEL REQUIREMENTS:
    "Infrastructure ready": Needs Level 3 evidence
    "Feature built": Needs Level 2 evidence
    "Product validated": Needs Level 5 evidence
    "Claim proven": Needs Level 5 evidence
    "Success demonstrated": Needs Level 5 evidence

EXIT CODES:
    0 = PASS (claim backed by sufficient evidence)
    1 = FAIL (claim needs higher evidence level)
EOF
}

# Check if message contains validation claim keywords
check_message() {
    local message="$1"

    echo "Analyzing Team Bus message for validation claims..."
    echo ""

    # Keywords that indicate validation claims
    local validation_keywords=("validated" "proven" "confirmed" "verified" "confirmed" "success" "working" "executed" "deployed" "live" "production")
    local infrastructure_keywords=("ready" "built" "created" "deployed" "infrastructure" "setup" "configured")

    local has_validation_claim=0
    local has_evidence=0
    local required_evidence_level=5

    # Check for validation keywords (HIGH bar)
    for keyword in "${validation_keywords[@]}"; do
        if echo "$message" | grep -iq "$keyword"; then
            echo "⚠️  Found validation keyword: '$keyword'"
            has_validation_claim=1
            required_evidence_level=5  # Requires real customer evidence
        fi
    done

    # Check for infrastructure keywords (LOWER bar)
    for keyword in "${infrastructure_keywords[@]}"; do
        if echo "$message" | grep -iq "$keyword"; then
            echo "⚠️  Found infrastructure keyword: '$keyword'"
            if [ "$required_evidence_level" -eq 5 ]; then
                # Only override to 3 if no validation claim yet
                required_evidence_level=3
            fi
        fi
    done

    echo ""
    echo "Checking for evidence level..."

    # Evidence indicators
    local evidence_level=0

    # Level 1: Code/tests exist
    if echo "$message" | grep -iqE "(test|import|code|file)"; then
        echo "  Level 1: Code/tests mentioned"
        evidence_level=1
    fi

    # Level 2: Tests pass/imports work
    if echo "$message" | grep -iqE "(pass|import|function)"; then
        echo "  Level 2: Functional tests/imports"
        evidence_level=2
    fi

    # Level 3: Infrastructure deployed
    if echo "$message" | grep -iqE "(endpoint|api|deploy|running|ps aux|curl)"; then
        echo "  Level 3: Deployment evidence"
        evidence_level=3
    fi

    # Level 4: Real execution on staging
    if echo "$message" | grep -iqE "(executed|run|staging|test data|metrics)"; then
        echo "  Level 4: Staging/test execution"
        evidence_level=4
    fi

    # Level 5: Real customer/production
    if echo "$message" | grep -iqE "(customer|production|real|actual|revenue|live|user feedback)"; then
        echo "  Level 5: Production/customer evidence"
        evidence_level=5
    fi

    echo ""
    echo "Assessment:"
    echo "  Claim level required: $required_evidence_level"
    echo "  Evidence level provided: $evidence_level"
    echo ""

    if [ "$has_validation_claim" -eq 1 ] && [ "$evidence_level" -lt 5 ]; then
        echo -e "${RED}❌ FAILED: Validation claim requires Level 5 evidence (real customer)${NC}"
        echo ""
        echo "Your claim uses validation language but lacks production evidence."
        echo "Options:"
        echo "1. Provide real customer/production evidence (Level 5)"
        echo "2. Revise claim to 'infrastructure ready' (Level 3 sufficient)"
        echo "3. Post 'in progress' status instead of validation claim"
        return 1
    elif [ "$evidence_level" -lt "$required_evidence_level" ]; then
        echo -e "${YELLOW}⚠️  WARNING: Evidence level below claim requirement${NC}"
        echo ""
        echo "Recommendation: Upgrade evidence or revise claim"
        return 1
    else
        echo -e "${GREEN}✅ PASS: Claim backed by sufficient evidence${NC}"
        return 0
    fi
}

# Show full evidence checklist
evidence_checklist() {
    cat << 'EOF'
EVIDENCE REQUIREMENT CHECKLIST

Before posting ANY claim to Team Bus, complete this checklist:

CLAIM: "Product is validated/proven"
Required: Level 5 Evidence (Real Customer)
  ☐ Real customer has used product
  ☐ Actual metrics measured (not simulated)
  ☐ Customer provided feedback
  ☐ Revenue generated (if applicable)
  ☐ Real before/after comparison
  → Only proceed if ALL checked

CLAIM: "Feature is ready/deployed"
Required: Level 3 Evidence (Infrastructure)
  ☐ Code written and committed
  ☐ Tests pass (real tests, not mocks)
  ☐ API endpoints respond (curl test)
  ☐ Process running (ps aux)
  ☐ Documentation complete
  → Proceed if 3+ checked

CLAIM: "Infrastructure works"
Required: Level 2 Evidence (Functional)
  ☐ Code compiles/parses
  ☐ Imports work (no errors)
  ☐ Functions callable
  ☐ Tests exist and pass
  → Proceed if 3+ checked

CLAIM: "Feature is built"
Required: Level 1 Evidence (File Existence)
  ☐ File committed to git
  ☐ Code is readable
  ☐ Logic is clear
  → Proceed if file exists

---

RED FLAG PATTERNS (DO NOT POST):

❌ "Product validated" + only infrastructure evidence
❌ "Success demonstrated" + only test evidence
❌ "Works with customers" + only staging tests
❌ "X% improvement proven" + only simulated data
❌ "Ready for production" + not actually deployed
❌ "Verified" + only code review comment

---

CORRECTION PROCESS:

If you discover you posted a claim WITHOUT sufficient evidence:
1. Post correction immediately (don't hide mistake)
2. Explain: "I claimed X but only had Level Y evidence"
3. Provide honest status: "Actually at Level Z"
4. Outline what real evidence would require
5. Adjust timeline expectations

Example correction:
"CORRECTION: I claimed 'MergeProof validated' but that was based on
simulated data, not real customers. Actual status: infrastructure ready
(Level 3), needs real customer execution for validation (Level 5)."
EOF
}

# Main execution
main() {
    if [ $# -eq 0 ]; then
        show_help
        return 1
    fi

    case "$1" in
        --check-message)
            shift
            check_message "$@"
            ;;
        --evidence-checklist)
            evidence_checklist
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
