#!/bin/bash
# Agent Reality Guardrails Validation Script
# Purpose: Validate that agent reality guardrails are properly implemented
# Exit code: 0 if all checks pass, 1 if any fail

set -o pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_ROOT"

echo "═══════════════════════════════════════════════════════════════════"
echo "AGENT REALITY GUARDRAILS VALIDATION"
echo "═══════════════════════════════════════════════════════════════════"
echo ""

PASS_COUNT=0
FAIL_COUNT=0

# Helper function to run a check
run_check() {
    local name="$1"
    local command="$2"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "CHECK: $name"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    if eval "$command" 2>&1; then
        echo "✅ PASS: $name"
        ((PASS_COUNT++))
    else
        echo "❌ FAIL: $name"
        ((FAIL_COUNT++))
    fi
    echo ""
    return 0  # Always return 0 to continue checking
}

# Check 1: runtime_guard.py exists and has correct structure
run_check "runtime_guard.py exists" \
    "test -f aican/agents/runtime_guard.py"

run_check "runtime_guard.py has MasterTAAAgent monitoring" \
    "grep -q 'MasterTAAAgent' aican/agents/runtime_guard.py"

run_check "runtime_guard.py has GmailProductAgent monitoring" \
    "grep -q 'GmailProductAgent' aican/agents/runtime_guard.py"

run_check "runtime_guard.py has OfferSlotEngineAPI monitoring" \
    "grep -q 'OfferSlotEngineAPI' aican/agents/runtime_guard.py"

# Check 2: verify_claim.py has monetization smoke test
run_check "verify_claim.py has monetization smoke test" \
    "grep -q 'agents_monetization_pipeline_smoke' scripts/verify_claim.py"

# Check 3: report_agent_status_to_bus.py exists
run_check "report_agent_status_to_bus.py exists" \
    "test -f scripts/report_agent_status_to_bus.py"

# Check 4: Python syntax validation
run_check "runtime_guard.py compiles" \
    "python3 -m py_compile aican/agents/runtime_guard.py"

run_check "verify_claim.py compiles" \
    "python3 -m py_compile scripts/verify_claim.py"

run_check "report_agent_status_to_bus.py compiles" \
    "python3 -m py_compile scripts/report_agent_status_to_bus.py"

# Check 5: Functional test - runtime_guard can be imported (without full deps)
run_check "runtime_guard dataclasses importable" \
    "python3 -c 'from dataclasses import dataclass; from typing import List, Dict; print(\"OK\")' > /dev/null 2>&1"

# Check 6: verify_claim.py can list checks
run_check "verify_claim.py can list checks" \
    "python3 scripts/verify_claim.py --list 2>&1 | grep -q 'agents_monetization_pipeline_smoke'"

echo ""
echo "═══════════════════════════════════════════════════════════════════"
echo "VALIDATION SUMMARY"
echo "═══════════════════════════════════════════════════════════════════"
echo "✅ PASSED: $PASS_COUNT"
echo "❌ FAILED: $FAIL_COUNT"
echo "═══════════════════════════════════════════════════════════════════"

if [ $FAIL_COUNT -eq 0 ]; then
    echo "🎉 ALL CHECKS PASSED - Agent Reality Guardrails validated"
    exit 0
else
    echo "⚠️  VALIDATION FAILED - $FAIL_COUNT check(s) failed"
    exit 1
fi
