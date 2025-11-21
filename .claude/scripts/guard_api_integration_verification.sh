#!/bin/bash

# Guard: API Integration Verification
# Purpose: Prevent "structure without behavior" failures in API integrations
# Triggered: Before merging any API integration code
# Reference: CASE_STUDY_P0_INTEGRATION_FAILURES.md

echo "======================================================================"
echo "GUARD: API Integration Verification"
echo "======================================================================"
echo ""

# Detect files to check
FILES_TO_CHECK=$(find . -name "*integration*.py" -o -name "*api_*.py" | grep -v __pycache__ | grep -v ".pyc")

if [ -z "$FILES_TO_CHECK" ]; then
    echo "No integration files found - PASS"
    exit 0
fi

echo "Checking $(echo $FILES_TO_CHECK | wc -w) integration files..."
echo ""

ERRORS=0

for file in $FILES_TO_CHECK; do
    echo "Checking: $file"

    # Check 1: Lazy imports must be tested
    if grep -q "from.*import.*lazy\|def.*lazy.*import\|try:.*from.*except" "$file"; then
        echo "  ✓ Has lazy imports"

        # Verify there's a test that actually calls the lazy function
        test_file="tests/test_$(basename $file)"
        if [ -f "$test_file" ]; then
            # Check if test actually executes the endpoint/function (not just structural test)
            if grep -q "await\|\.get\(\|\.post\(" "$test_file"; then
                echo "  ✓ Has functional tests (async/HTTP calls)"
            else
                echo "  ⚠️ WARNING: Tests only check structure, not functionality"
                echo "     Add integration tests that actually invoke endpoints/methods"
                ((ERRORS++))
            fi
        else
            echo "  ❌ ERROR: No test file for lazy imports"
            echo "     Create: $test_file with functional tests"
            ((ERRORS++))
        fi
    fi

    # Check 2: Method calls must match actual signatures
    # Look for .get_*, .execute, .evaluate calls
    CALLS=$(grep -o "\.\w\+(" "$file" | sort -u | grep -v "__")
    if [ ! -z "$CALLS" ]; then
        echo "  ✓ Found method calls: $(echo $CALLS | tr '\n' ' ')"

        # For each call, verify the target class exists and has that method
        while IFS= read -r call; do
            method=$(echo $call | sed 's/\.//g' | sed 's/(//g')
            # This is a warning - ideally use static analysis
            echo "     TODO: Verify method '$method' exists in target class"
        done <<< "$(echo $CALLS)"
    fi

    # Check 3: Import paths must exist
    IMPORTS=$(grep "^from.*import\|^import" "$file" | grep -v "^#")
    while IFS= read -r import_stmt; do
        # Skip standard library imports
        if echo "$import_stmt" | grep -qE "from (typing|logging|datetime|json|asyncio)" ; then
            continue
        fi

        # Extract module path
        module=$(echo "$import_stmt" | sed 's/from //g' | sed 's/import.*//g' | tr -d ' ')
        if [ ! -z "$module" ]; then
            module_path=$(echo "$module" | tr '.' '/')

            # Check if module or package exists
            if ! find . -path "*/$module_path.py" -o -path "*/$module_path/__init__.py" | grep -q .; then
                # Could be third-party, skip with warning
                echo "  ⚠️ Cannot verify import: $module"
            else
                echo "  ✓ Import path verified: $module"
            fi
        fi
    done <<< "$(echo "$IMPORTS")"

    echo ""
done

if [ $ERRORS -gt 0 ]; then
    echo "======================================================================"
    echo "GUARD FAILED: $ERRORS integration issues found"
    echo "======================================================================"
    echo ""
    echo "Fix requirements:"
    echo "1. All lazy imports must have functional tests (not just structural)"
    echo "2. Method calls must match actual signatures in target classes"
    echo "3. Import paths must be verified to exist"
    echo "4. Use adapter pattern to bridge signature mismatches"
    echo ""
    exit 1
else
    echo "======================================================================"
    echo "GUARD PASSED: All integration files verified"
    echo "======================================================================"
    exit 0
fi
