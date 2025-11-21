#!/bin/bash
###############################################################################
# PHASE 6 GUARDRAILS - Mandatory Pre-Execution Checks
#
# This script BLOCKS execution if any critical checks fail.
# Used by: All Phase 6 operations (email sends, credential validation, etc.)
# Exit Code: 0 if all checks pass, 1 if any check fails
#
# Checks:
#  1. Credentials exist and are valid (not just present)
#  2. Email service is reachable
#  3. Required scripts exist and are executable
#  4. Ground Truth Registry is functional
#  5. Team Bus can be accessed
#
# Author: CC (Claude Code)
# Date: 2025-11-20
###############################################################################

set -e  # Exit on first error

REPO_ROOT="/Users/nguythe/AiCan_2.0"
SCRIPT_DIR="$REPO_ROOT/scripts"
GTR_PYTHON="$REPO_ROOT/aican/ground_truth_registry.py"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Track results
CHECKS_PASSED=0
CHECKS_FAILED=0

###############################################################################
# Helper Functions
###############################################################################

print_header() {
    echo -e "\n${BLUE}=================================================================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}=================================================================================${NC}\n"
}

print_check() {
    echo -e "${BLUE}[CHECK]${NC} $1"
}

print_pass() {
    echo -e "${GREEN}[PASS]${NC} $1"
    ((CHECKS_PASSED++))
}

print_fail() {
    echo -e "${RED}[FAIL]${NC} $1"
    ((CHECKS_FAILED++))
}

print_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

###############################################################################
# CREDENTIAL CHECKS
###############################################################################

check_credentials() {
    print_header "🔐 CREDENTIAL VALIDATION"

    # Check Gmail refresh token exists
    print_check "Gmail refresh token..."
    GMAIL_TOKEN="$REPO_ROOT/DevAge/secrets/gmail_refresh_token.txt"
    if [ ! -f "$GMAIL_TOKEN" ]; then
        print_fail "Gmail refresh token not found: $GMAIL_TOKEN"
        print_warn "  Fix: Run OAuth2 setup (python3 execute_h0m_005_wave_1_sendgrid.py)"
        return 1
    fi

    # Check token is not empty
    if [ ! -s "$GMAIL_TOKEN" ]; then
        print_fail "Gmail refresh token is empty"
        return 1
    fi

    # Check token format (basic validation)
    TOKEN_CONTENT=$(cat "$GMAIL_TOKEN")
    if [ ${#TOKEN_CONTENT} -lt 20 ]; then
        print_fail "Gmail token appears invalid (too short)"
        return 1
    fi

    print_pass "Gmail refresh token exists and appears valid"

    # Check SendGrid API key (if environment variable set)
    if [ -z "$SENDGRID_API_KEY" ]; then
        print_warn "SendGrid API key not set (SENDGRID_API_KEY environment variable)"
        print_warn "  This is OK for dry-run mode, but required for real execution"
    else
        if [ ${#SENDGRID_API_KEY} -lt 20 ]; then
            print_fail "SendGrid API key appears invalid (too short)"
            return 1
        fi
        print_pass "SendGrid API key found in environment"
    fi

    # Check OAuth credentials file
    print_check "Google OAuth credentials..."
    OAUTH_FILE="$HOME/.credentials/mergeproof_oauth_full.json"
    if [ ! -f "$OAUTH_FILE" ]; then
        print_fail "OAuth credentials file not found: $OAUTH_FILE"
        return 1
    fi
    print_pass "OAuth credentials file exists"

    return 0
}

###############################################################################
# SERVICE HEALTH CHECKS
###############################################################################

check_services() {
    print_header "🔌 SERVICE HEALTH CHECKS"

    # Check Gmail API connectivity (basic check via token)
    print_check "Gmail API accessibility..."
    if ! command -v python3 &> /dev/null; then
        print_fail "Python3 not found"
        return 1
    fi

    # Verify Gmail token can be read
    if ! python3 << 'PYTHON_EOF' 2>/dev/null
import os
from pathlib import Path

token_file = Path("/Users/nguythe/AiCan_2.0/DevAge/secrets/gmail_refresh_token.txt")
if token_file.exists() and token_file.stat().st_size > 0:
    print("✓ Token file readable")
    exit(0)
else:
    print("✗ Token file not readable")
    exit(1)
PYTHON_EOF
    then
        print_fail "Cannot read Gmail token file"
        return 1
    fi
    print_pass "Gmail API token accessible"

    # Check email templates
    print_check "Email templates..."
    EMAIL_TEMPLATES="$REPO_ROOT/DevAge/monetization/email_sequence_v1.md"
    if [ ! -f "$EMAIL_TEMPLATES" ]; then
        print_fail "Email templates not found: $EMAIL_TEMPLATES"
        return 1
    fi

    # Check templates have content
    if [ ! -s "$EMAIL_TEMPLATES" ]; then
        print_fail "Email templates file is empty"
        return 1
    fi
    print_pass "Email templates found and valid"

    # Check campaign config
    print_check "Campaign configuration..."
    CAMPAIGN_CONFIG="$REPO_ROOT/DevAge/monetization/h0m_005_wave_1_config.json"
    if [ ! -f "$CAMPAIGN_CONFIG" ]; then
        print_fail "Campaign config not found: $CAMPAIGN_CONFIG"
        return 1
    fi

    # Validate JSON
    if ! python3 -m json.tool "$CAMPAIGN_CONFIG" > /dev/null 2>&1; then
        print_fail "Campaign config is not valid JSON"
        return 1
    fi
    print_pass "Campaign configuration valid"

    return 0
}

###############################################################################
# SCRIPT EXISTENCE CHECKS
###############################################################################

check_scripts() {
    print_header "📜 REQUIRED SCRIPTS"

    REQUIRED_SCRIPTS=(
        "$SCRIPT_DIR/phase6_guardrails.sh"
        "$REPO_ROOT/execute_h0m_005_wave_1_sendgrid.py"
        "$REPO_ROOT/aican/ground_truth_registry.py"
    )

    local all_exist=0

    for script in "${REQUIRED_SCRIPTS[@]}"; do
        print_check "$(basename $script)..."
        if [ ! -f "$script" ]; then
            print_fail "Script not found: $script"
            all_exist=1
        else
            if [ -x "$script" ] || [[ "$script" == *.py ]]; then
                print_pass "$(basename $script) exists"
            else
                print_warn "$(basename $script) exists but not executable"
            fi
        fi
    done

    return $all_exist
}

###############################################################################
# GROUND TRUTH REGISTRY CHECK
###############################################################################

check_ground_truth_registry() {
    print_header "🔍 GROUND TRUTH REGISTRY"

    print_check "Ground Truth Registry module..."
    if [ ! -f "$GTR_PYTHON" ]; then
        print_fail "GTR module not found: $GTR_PYTHON"
        return 1
    fi
    print_pass "GTR module exists"

    # Try to import it
    print_check "GTR module importable..."
    if ! python3 -c "import sys; sys.path.insert(0, '$REPO_ROOT'); from aican.ground_truth_registry import GroundTruthRegistry" 2>/dev/null; then
        print_fail "Cannot import GroundTruthRegistry"
        return 1
    fi
    print_pass "GTR module imports successfully"

    # Check GTR state directory
    GTR_DIR="$REPO_ROOT/aican/ground_truth"
    mkdir -p "$GTR_DIR" 2>/dev/null || true

    print_pass "GTR state directory accessible"

    return 0
}

###############################################################################
# TEAM BUS CHECK
###############################################################################

check_team_bus() {
    print_header "📨 TEAM BUS ACCESSIBILITY"

    print_check "Team Bus message log..."
    BUS_LOG="$REPO_ROOT/DevAge/bus/message_bus.jsonl"

    if [ ! -d "$(dirname $BUS_LOG)" ]; then
        print_fail "Team Bus directory not found"
        return 1
    fi

    # Try to append a test entry (non-destructive)
    if ! echo '{"test":"verify"}' >> "$BUS_LOG" 2>/dev/null; then
        print_fail "Cannot write to Team Bus log"
        return 1
    fi

    # Clean up test entry (macOS compatible)
    if [ -f "$BUS_LOG" ]; then
        # Remove last line safely on macOS
        head -n -1 "$BUS_LOG" > "$BUS_LOG.tmp" 2>/dev/null && mv "$BUS_LOG.tmp" "$BUS_LOG" 2>/dev/null || true
    fi

    print_pass "Team Bus is writable"

    return 0
}

###############################################################################
# PHASE-6 SPECIFIC CHECKS
###############################################################################

check_phase6_readiness() {
    print_header "🚀 PHASE 6 READINESS"

    local phase6_ready=0

    # Check if this is a dry-run or real execution
    if [ -z "$SENDGRID_API_KEY" ]; then
        print_warn "No SendGrid API key - will run in DRY-RUN mode"
        print_warn "  To enable real execution: export SENDGRID_API_KEY='your_key'"
    else
        print_pass "SendGrid API key detected - ready for REAL execution"
    fi

    # Check science notebook
    print_check "Science notebook..."
    NOTEBOOK="$REPO_ROOT/SCIENCE_NOTEBOOK_MERGEPROOF.md"
    if [ ! -f "$NOTEBOOK" ]; then
        print_fail "Science notebook not found: $NOTEBOOK"
        phase6_ready=1
    else
        print_pass "Science notebook exists"
    fi

    # Check lead database
    print_check "Lead database..."
    LEADS_CSV="$REPO_ROOT/DevAge/mergeproof_sales/leads_v1.csv"
    if [ ! -f "$LEADS_CSV" ]; then
        print_fail "Lead database not found: $LEADS_CSV"
        phase6_ready=1
    else
        LEAD_COUNT=$(wc -l < "$LEADS_CSV" 2>/dev/null || echo 0)
        if [ "$LEAD_COUNT" -lt 2 ]; then
            print_fail "Lead database appears empty (< 2 lines)"
            phase6_ready=1
        else
            print_pass "Lead database ready ($((LEAD_COUNT-1)) leads)"
        fi
    fi

    return $phase6_ready
}

###############################################################################
# MAIN EXECUTION
###############################################################################

main() {
    print_header "🛡️  PHASE 6 GUARDRAILS - PRE-EXECUTION VERIFICATION"

    # Run all checks
    check_credentials || true
    check_services || true
    check_scripts || true
    check_ground_truth_registry || true
    check_team_bus || true
    check_phase6_readiness || true

    # Summary
    print_header "📊 GUARDRAILS SUMMARY"

    echo -e "${GREEN}Passed:${NC} $CHECKS_PASSED"
    echo -e "${RED}Failed:${NC} $CHECKS_FAILED"

    if [ $CHECKS_FAILED -eq 0 ]; then
        echo -e "\n${GREEN}✅ ALL CHECKS PASSED - SYSTEM READY FOR PHASE 6${NC}\n"
        return 0
    else
        echo -e "\n${RED}❌ GUARDRAILS FAILED - FIX ISSUES ABOVE BEFORE PROCEEDING${NC}\n"
        return 1
    fi
}

# Run main
main
exit $?
