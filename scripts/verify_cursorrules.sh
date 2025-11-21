#!/bin/bash
# verify_cursorrules.sh
# Verifies .cursorrules files exist and contain SOP v25.2 references
# Exit code: 0 if valid, 1 if missing/invalid

set -e

REPO_ROOT="${1:-$(pwd)}"
ERRORS=0

echo "🔍 Verifying .cursorrules files in: $REPO_ROOT"
echo ""

# Check root .cursorrules
ROOT_RULES="$REPO_ROOT/.cursorrules"
if [ ! -f "$ROOT_RULES" ]; then
    echo "❌ Missing: $ROOT_RULES"
    ERRORS=$((ERRORS + 1))
else
    if grep -q "SOP v25.2" "$ROOT_RULES"; then
        echo "✅ $ROOT_RULES exists and references SOP v25.2"
    else
        echo "⚠️  $ROOT_RULES exists but missing SOP v25.2 reference"
        ERRORS=$((ERRORS + 1))
    fi
fi

# Check DevAge/.cursorrules
DEVAGE_RULES="$REPO_ROOT/DevAge/.cursorrules"
if [ ! -f "$DEVAGE_RULES" ]; then
    echo "❌ Missing: $DEVAGE_RULES"
    ERRORS=$((ERRORS + 1))
else
    if grep -q "SOP v25.2" "$DEVAGE_RULES"; then
        echo "✅ $DEVAGE_RULES exists and references SOP v25.2"
    else
        echo "⚠️  $DEVAGE_RULES exists but missing SOP v25.2 reference"
        ERRORS=$((ERRORS + 1))
    fi
fi

# Check file sizes (should not be empty)
if [ -f "$ROOT_RULES" ]; then
    SIZE=$(wc -c < "$ROOT_RULES")
    if [ "$SIZE" -lt 100 ]; then
        echo "⚠️  $ROOT_RULES is too small ($SIZE bytes) - may be incomplete"
        ERRORS=$((ERRORS + 1))
    fi
fi

if [ -f "$DEVAGE_RULES" ]; then
    SIZE=$(wc -c < "$DEVAGE_RULES")
    if [ "$SIZE" -lt 100 ]; then
        echo "⚠️  $DEVAGE_RULES is too small ($SIZE bytes) - may be incomplete"
        ERRORS=$((ERRORS + 1))
    fi
fi

echo ""
if [ $ERRORS -eq 0 ]; then
    echo "✅ All .cursorrules files verified"
    exit 0
else
    echo "❌ Found $ERRORS issue(s)"
    exit 1
fi
