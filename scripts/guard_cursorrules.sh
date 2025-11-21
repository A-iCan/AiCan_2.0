#!/bin/bash
# guard_cursorrules.sh
# Pre-commit guard to ensure .cursorrules files exist and reference SOP v25.2
# Exit code: 0 if valid, 1 if missing/invalid (blocks commit)

set -e

REPO_ROOT="$(git rev-parse --show-toplevel)"
ERRORS=0
WARNINGS=0

echo "🛡️  Guard: Verifying .cursorrules files before commit..."
echo ""

# Check root .cursorrules
ROOT_RULES="$REPO_ROOT/.cursorrules"
if [ ! -f "$ROOT_RULES" ]; then
    echo "❌ BLOCKING: Missing $ROOT_RULES"
    echo "   → Create file with SOP v25.2 reference"
    ERRORS=$((ERRORS + 1))
else
    if grep -q "SOP v25.2" "$ROOT_RULES"; then
        echo "✅ $ROOT_RULES exists and references SOP v25.2"
    else
        echo "⚠️  WARNING: $ROOT_RULES exists but missing SOP v25.2 reference"
        WARNINGS=$((WARNINGS + 1))
    fi
fi

# Check DevAge/.cursorrules
DEVAGE_RULES="$REPO_ROOT/DevAge/.cursorrules"
if [ ! -f "$DEVAGE_RULES" ]; then
    echo "❌ BLOCKING: Missing $DEVAGE_RULES"
    echo "   → Create file with SOP v25.2 reference"
    ERRORS=$((ERRORS + 1))
else
    if grep -q "SOP v25.2" "$DEVAGE_RULES"; then
        echo "✅ $DEVAGE_RULES exists and references SOP v25.2"
    else
        echo "⚠️  WARNING: $DEVAGE_RULES exists but missing SOP v25.2 reference"
        WARNINGS=$((WARNINGS + 1))
    fi
fi

# Check file sizes (should not be empty)
if [ -f "$ROOT_RULES" ]; then
    SIZE=$(wc -c < "$ROOT_RULES")
    if [ "$SIZE" -lt 100 ]; then
        echo "⚠️  WARNING: $ROOT_RULES is too small ($SIZE bytes) - may be incomplete"
        WARNINGS=$((WARNINGS + 1))
    fi
fi

if [ -f "$DEVAGE_RULES" ]; then
    SIZE=$(wc -c < "$DEVAGE_RULES")
    if [ "$SIZE" -lt 100 ]; then
        echo "⚠️  WARNING: $DEVAGE_RULES is too small ($SIZE bytes) - may be incomplete"
        WARNINGS=$((WARNINGS + 1))
    fi
fi

echo ""
if [ $ERRORS -eq 0 ] && [ $WARNINGS -eq 0 ]; then
    echo "✅ All .cursorrules files verified"
    exit 0
elif [ $ERRORS -eq 0 ]; then
    echo "⚠️  Found $WARNINGS warning(s) - commit allowed but review recommended"
    exit 0
else
    echo "❌ BLOCKING: Found $ERRORS error(s) - commit blocked"
    echo ""
    echo "Fix by running:"
    echo "  ./scripts/verify_cursorrules.sh $REPO_ROOT"
    exit 1
fi
