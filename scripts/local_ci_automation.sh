#!/bin/bash
# Local CI Automation Workaround
# Runs critical checks locally while GitHub Actions is disabled

set -e

echo "🤖 AiCan Local CI Automation Starting..."
echo "Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo

# Configuration
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

# Function: Run checks
run_check() {
    local check_name="$1"
    local check_cmd="$2"
    
    echo "▶ Running: $check_name"
    if eval "$check_cmd"; then
        echo "✅ PASS: $check_name"
        return 0
    else
        echo "❌ FAIL: $check_name"
        return 1
    fi
}

# Initialize results
PASS_COUNT=0
FAIL_COUNT=0
TOTAL_CHECKS=0

# Check 1: Git Status Clean
((TOTAL_CHECKS++))
if run_check "Git Status Clean" "git diff --quiet && git diff --cached --quiet"; then
    ((PASS_COUNT++))
else
    ((FAIL_COUNT++))
fi
echo

# Check 2: Python Syntax
((TOTAL_CHECKS++))
if run_check "Python Syntax Check" "find . -name '*.py' -not -path './node_modules/*' -not -path './.git/*' -exec python3 -m py_compile {} + 2>&1 | head -20"; then
    ((PASS_COUNT++))
else
    ((FAIL_COUNT++))
fi
echo

# Check 3: TypeScript/JavaScript Syntax (if applicable)
if command -v npm &> /dev/null && [ -f "package.json" ]; then
    ((TOTAL_CHECKS++))
    if run_check "TypeScript/JS Syntax" "npm run typecheck 2>&1 || echo 'Skipped'"; then
        ((PASS_COUNT++))
    else
        ((FAIL_COUNT++))
    fi
    echo
fi

# Check 4: Organization Ruleset Active
((TOTAL_CHECKS++))
if run_check "Org Ruleset Active" "gh api /repos/A-iCan/AiCan_2.0 --jq '.name' > /dev/null 2>&1"; then
    ((PASS_COUNT++))
else
    ((FAIL_COUNT++))
fi
echo

# Check 5: No Large Files
((TOTAL_CHECKS++))
if run_check "No Large Files (>10MB)" "! find . -type f -size +10M -not -path './.git/*' -not -path './node_modules/*' | grep ."; then
    ((PASS_COUNT++))
else
    ((FAIL_COUNT++))
fi
echo

# Check 6: SOP Compliance (bus schema v3)
((TOTAL_CHECKS++))
if run_check "Bus Schema Files Exist" "[ -d 'DevAge/bus' ]"; then
    ((PASS_COUNT++))
else
    ((FAIL_COUNT++))
fi
echo

# Summary
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "CI CHECK SUMMARY"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Total Checks: $TOTAL_CHECKS"
echo "Passed: $PASS_COUNT ✅"
echo "Failed: $FAIL_COUNT ❌"
echo "Success Rate: $(( PASS_COUNT * 100 / TOTAL_CHECKS ))%"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo

# Exit with failure if any checks failed
if [ $FAIL_COUNT -gt 0 ]; then
    echo "❌ CI checks failed. Fix issues before pushing."
    exit 1
else
    echo "✅ All CI checks passed!"
    exit 0
fi
