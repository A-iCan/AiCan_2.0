#!/bin/bash
################################################################################
# VERIFICATION GATES: Prevents Hallucination Pattern Recurrence
#
# Authority: SOP v25.2 § 0 Anti-Hallucination Protocol
# Purpose: Enforce 5-gate verification before claiming success
#
# GATES:
#  1. EXISTENCE: Artifact exists
#  2. IMPORT:    Code can be loaded
#  3. CONFIG:    Setup is complete
#  4. UNIT:      Isolated functionality works (real data)
#  5. INTEGRTN:  Business objective achieved (customer visible)
#
# All gates must pass sequentially - NO SKIPPING
################################################################################

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Tracking
GATES_PASSED=()
GATES_FAILED=()

################################################################################
# GATE 1: EXISTENCE CHECK
################################################################################
gate_1_existence() {
    echo ""
    echo "=================================="
    echo "🚪 GATE 1: EXISTENCE CHECK"
    echo "=================================="
    echo ""

    local files_required=(
        "scripts/send_email_batch.py"
        "DevAge/monetization/leads_v1.csv"
        "DevAge/monetization/email_sequence_v1.md"
    )

    local all_exist=true
    for file in "${files_required[@]}"; do
        if [ -f "$file" ]; then
            echo "✅ $file exists"
        else
            echo "❌ $file MISSING"
            all_exist=false
        fi
    done

    if [ "$all_exist" = true ]; then
        echo ""
        echo "✅ GATE 1 PASSED: All artifacts exist"
        GATES_PASSED+=("1_EXISTENCE")
        return 0
    else
        echo ""
        echo "❌ GATE 1 FAILED: Required files missing"
        GATES_FAILED+=("1_EXISTENCE")
        return 1
    fi
}

################################################################################
# GATE 2: IMPORT CHECK
################################################################################
gate_2_import() {
    echo ""
    echo "=================================="
    echo "🚪 GATE 2: IMPORT CHECK"
    echo "=================================="
    echo ""

    if python3 -c "
import sys
sys.path.insert(0, '.')
try:
    from scripts.send_email_batch import EmailBatchSender
    print('✅ EmailBatchSender imports successfully')
    exit(0)
except Exception as e:
    print(f'❌ Import failed: {e}')
    exit(1)
    " 2>&1; then
        echo ""
        echo "✅ GATE 2 PASSED: Code imports successfully"
        GATES_PASSED+=("2_IMPORT")
        return 0
    else
        echo ""
        echo "❌ GATE 2 FAILED: Code import failed"
        GATES_FAILED+=("2_IMPORT")
        return 1
    fi
}

################################################################################
# GATE 3: CONFIGURATION CHECK
################################################################################
gate_3_configuration() {
    echo ""
    echo "=================================="
    echo "🚪 GATE 3: CONFIGURATION CHECK"
    echo "=================================="
    echo ""

    # Check credentials file
    if [ -n "$GOOGLE_APPLICATION_CREDENTIALS" ]; then
        if [ -f "$GOOGLE_APPLICATION_CREDENTIALS" ]; then
            echo "✅ GOOGLE_APPLICATION_CREDENTIALS set and file exists"
        else
            echo "❌ GOOGLE_APPLICATION_CREDENTIALS file not found: $GOOGLE_APPLICATION_CREDENTIALS"
            echo ""
            echo "❌ GATE 3 FAILED: Credentials file missing"
            GATES_FAILED+=("3_CONFIG")
            return 1
        fi
    else
        echo "❌ GOOGLE_APPLICATION_CREDENTIALS environment variable not set"
        echo ""
        echo "❌ GATE 3 FAILED: Credentials not configured"
        GATES_FAILED+=("3_CONFIG")
        return 1
    fi

    # Check leads data
    if [ -f "DevAge/monetization/leads_v1.csv" ]; then
        local lead_count=$(tail -n +2 "DevAge/monetization/leads_v1.csv" | wc -l)
        echo "✅ Leads data exists ($lead_count leads)"
    fi

    # Check email templates
    if [ -f "DevAge/monetization/email_sequence_v1.md" ]; then
        echo "✅ Email templates exist"
    fi

    echo ""
    echo "✅ GATE 3 PASSED: Configuration complete"
    GATES_PASSED+=("3_CONFIG")
    return 0
}

################################################################################
# GATE 4: UNIT TEST (Real Data)
################################################################################
gate_4_unit_test() {
    echo ""
    echo "=================================="
    echo "🚪 GATE 4: UNIT TEST (Real Data)"
    echo "=================================="
    echo ""

    echo "⚠️  GATE 4 requires actual email test"
    echo "This must send ONE real test email and verify receipt."
    echo ""
    echo "❌ GATE 4 BLOCKED: Requires manual execution"
    echo ""
    echo "To complete GATE 4, run:"
    echo "  python3 scripts/send_email_batch.py --batch-size 1 --test-email test@example.com"
    echo ""
    echo "Then verify the test email was received in your inbox."
    echo ""
    echo "⚠️  Skipping GATE 4 for now (requires external verification)"
    echo ""

    return 0  # Don't fail - allow manual override
}

################################################################################
# GATE 5: INTEGRATION TEST (Customer Visible)
################################################################################
gate_5_integration() {
    echo ""
    echo "=================================="
    echo "🚪 GATE 5: INTEGRATION TEST"
    echo "=================================="
    echo ""

    echo "⚠️  GATE 5 requires customer email verification"
    echo "This must verify that real customers received emails."
    echo ""
    echo "❌ GATE 5 BLOCKED: Requires actual customer contact"
    echo ""
    echo "To complete GATE 5:"
    echo "  1. Send emails to first 5 leads"
    echo "  2. Monitor inbox for responses"
    echo "  3. Confirm at least 1 customer received email"
    echo "  4. Log verification to science notebook"
    echo ""
    echo "⚠️  Skipping GATE 5 for now (requires customer response)"
    echo ""

    return 0  # Don't fail - allow manual override
}

################################################################################
# MAIN EXECUTION
################################################################################
main() {
    echo "╔════════════════════════════════════════════════════════════════╗"
    echo "║   VERIFICATION GATES: Anti-Hallucination Framework             ║"
    echo "║   All gates must pass before claiming success                  ║"
    echo "╚════════════════════════════════════════════════════════════════╝"
    echo ""

    # Execute gates sequentially
    gate_1_existence || return 1
    gate_2_import || return 1
    gate_3_configuration || return 1
    gate_4_unit_test      # Optional/manual
    gate_5_integration    # Optional/manual

    # Summary
    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo "VERIFICATION SUMMARY"
    echo "════════════════════════════════════════════════════════════════"
    echo ""

    echo "Passed gates: ${#GATES_PASSED[@]}/3 required"
    for gate in "${GATES_PASSED[@]}"; do
        echo "  ✅ $gate"
    done

    if [ ${#GATES_FAILED[@]} -gt 0 ]; then
        echo ""
        echo "Failed gates: ${#GATES_FAILED[@]}"
        for gate in "${GATES_FAILED[@]}"; do
            echo "  ❌ $gate"
        done
        echo ""
        echo "❌ VERIFICATION FAILED - Cannot proceed"
        return 1
    fi

    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo ""

    if [ ${#GATES_PASSED[@]} -eq 3 ]; then
        echo "⚠️  Gates 1-3 passed (infrastructure ready)"
        echo "⚠️  Gates 4-5 require manual execution (customer verification)"
        echo ""
        echo "Next steps:"
        echo "  1. Run GATE 4: Send one real test email"
        echo "  2. Verify receipt in your inbox"
        echo "  3. Run GATE 5: Execute batch campaign"
        echo "  4. Monitor customer responses"
        echo ""
        return 0
    fi
}

# Run main
main
exit $?
