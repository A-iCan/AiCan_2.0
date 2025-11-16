#!/bin/bash
# Cloud Build Configuration Validator
# Prevents invalid substitution variable errors by checking for unescaped bash variables
#
# Usage: ./scripts/validate-cloudbuild.sh
# Returns: 0 if valid, 1 if validation errors found

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "================================================"
echo "Cloud Build Configuration Validator"
echo "================================================"
echo ""

# Valid Cloud Build built-in substitutions
# Reference: https://cloud.google.com/build/docs/configuring-builds/substitute-variable-values
VALID_BUILTINS=(
    "PROJECT_ID"
    "PROJECT_NUMBER"
    "BUILD_ID"
    "COMMIT_SHA"
    "SHORT_SHA"
    "REPO_NAME"
    "BRANCH_NAME"
    "TAG_NAME"
    "REVISION_ID"
    "REPO_FULL_NAME"
    "TRIGGER_NAME"
)

# Find all cloudbuild files
CLOUDBUILD_FILES=$(find "$PROJECT_ROOT" -name "cloudbuild*.yaml" -o -name "cloudbuild*.yml")

ERRORS_FOUND=0
WARNINGS_FOUND=0

for FILE in $CLOUDBUILD_FILES; do
    echo "Checking: $FILE"

    # Extract custom substitutions from the file
    CUSTOM_SUBS=$(grep -A 100 "^substitutions:" "$FILE" | grep "^  _" | sed 's/:.*//' | sed 's/  _//' || true)

    # Find all variable references that look like Cloud Build substitutions
    # Pattern: $VARIABLE_NAME (not $$VARIABLE_NAME which is escaped)
    POTENTIAL_ISSUES=$(grep -n '\$[A-Z_][A-Z_0-9]*' "$FILE" | grep -v '\$\$' || true)

    if [ -n "$POTENTIAL_ISSUES" ]; then
        while IFS= read -r line; do
            LINE_NUM=$(echo "$line" | cut -d: -f1)
            LINE_CONTENT=$(echo "$line" | cut -d: -f2-)

            # Extract variable name
            VAR_NAME=$(echo "$LINE_CONTENT" | grep -o '\$[A-Z_][A-Z_0-9]*' | head -1 | sed 's/\$//')

            # Check if it's a valid built-in
            IS_BUILTIN=0
            for BUILTIN in "${VALID_BUILTINS[@]}"; do
                if [ "$VAR_NAME" == "$BUILTIN" ]; then
                    IS_BUILTIN=1
                    break
                fi
            done

            # Check if it's a custom substitution (starts with _)
            IS_CUSTOM=0
            if [[ "$VAR_NAME" =~ ^_ ]]; then
                # Check if it's actually defined in substitutions section
                if echo "$CUSTOM_SUBS" | grep -q "^${VAR_NAME#_}$"; then
                    IS_CUSTOM=1
                fi
            fi

            # If it's neither built-in nor custom, it's likely a bash variable that needs escaping
            if [ $IS_BUILTIN -eq 0 ] && [ $IS_CUSTOM -eq 0 ]; then
                # Check if it's in a bash script context (between - | or in args)
                CONTEXT=$(sed -n "$((LINE_NUM-5)),$((LINE_NUM+2))p" "$FILE" | grep -E "(- \||args:|entrypoint: 'bash')" || true)

                if [ -n "$CONTEXT" ]; then
                    echo "  ❌ ERROR: Line $LINE_NUM: Unescaped bash variable '\$$VAR_NAME' detected"
                    echo "     → Should be '\$\$$VAR_NAME' to prevent substitution errors"
                    echo "     → Content: $(echo "$LINE_CONTENT" | xargs)"
                    echo ""
                    ERRORS_FOUND=$((ERRORS_FOUND + 1))
                else
                    echo "  ⚠️  WARNING: Line $LINE_NUM: Unknown variable '\$$VAR_NAME'"
                    echo "     → Content: $(echo "$LINE_CONTENT" | xargs)"
                    echo ""
                    WARNINGS_FOUND=$((WARNINGS_FOUND + 1))
                fi
            fi
        done <<< "$POTENTIAL_ISSUES"
    fi
done

echo "================================================"
echo "Validation Summary"
echo "================================================"
echo "Errors found: $ERRORS_FOUND"
echo "Warnings found: $WARNINGS_FOUND"
echo ""

if [ $ERRORS_FOUND -gt 0 ]; then
    echo "❌ VALIDATION FAILED"
    echo ""
    echo "Fix errors by escaping bash variables with double $$:"
    echo "  Before: \$MY_VAR"
    echo "  After:  \$\$MY_VAR"
    echo ""
    exit 1
else
    echo "✅ VALIDATION PASSED"
    exit 0
fi
