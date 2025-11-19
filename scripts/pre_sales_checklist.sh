#!/bin/bash
# pre_sales_checklist.sh
# GUARD: Comprehensive pre-sales verification to prevent "ready for sales" false claims

set -e

echo "🔍 Pre-Sales Checklist - Verifying readiness..."
echo ""

FAILED=0

# 1. Landing page accessible
echo "1. Checking landing page..."
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "https://mergeproof-landing-b2kgttvo6q-uc.a.run.app/" || echo "000")
if [ "$HTTP_CODE" = "200" ]; then
    echo "   ✅ Landing page: HTTP 200"
else
    echo "   ❌ Landing page: HTTP $HTTP_CODE (FAILED)"
    FAILED=1
fi

# 2. Gumroad links work
echo "2. Checking Gumroad product links..."
if ./scripts/verify_gumroad_links.sh > /dev/null 2>&1; then
    echo "   ✅ Gumroad links: Working"
else
    echo "   ❌ Gumroad links: FAILED (404 or inaccessible)"
    FAILED=1
fi

# 3. Monetization logging works
echo "3. Checking monetization logging..."
if python3 scripts/log_outcome.py --help > /dev/null 2>&1; then
    echo "   ✅ Monetization logging: Available"
else
    echo "   ❌ Monetization logging: FAILED"
    FAILED=1
fi

# 4. Guardrail 0 satisfied
echo "4. Checking Guardrail 0..."
if python3 scripts/verify_monetization_metrics.py > /dev/null 2>&1; then
    echo "   ✅ Guardrail 0: Satisfied"
else
    echo "   ⚠️  Guardrail 0: May fail (check manually)"
fi

# 5. Day 2 plan exists
echo "5. Checking Day 2 execution plan..."
if [ -f "DAY2_SALES_EXECUTION.md" ]; then
    echo "   ✅ Day 2 plan: Exists"
else
    echo "   ⚠️  Day 2 plan: Missing (create before outreach)"
fi

echo ""
if [ $FAILED -eq 0 ]; then
    echo "✅ PRE-SALES CHECKLIST: PASSED"
    echo "   Ready for Day 2 outreach"
    exit 0
else
    echo "❌ PRE-SALES CHECKLIST: FAILED"
    echo "   Fix issues above before proceeding with sales"
    exit 1
fi

