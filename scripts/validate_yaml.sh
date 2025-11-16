#!/bin/bash
# YAML Validation Guard Script
# Prevents Cloud Build failures due to invalid YAML syntax
# Per CLAUDE.md "Let science lead" - verify before submit

set -e

echo "=== YAML Validation Guard ==="
echo "Checking all YAML files for syntax errors..."

# Function to validate a single YAML file
validate_yaml() {
    local file="$1"
    echo "  Checking: $file"
    python3 -c "import yaml; yaml.safe_load(open('$file'))" 2>&1 || {
        echo "❌ INVALID YAML: $file"
        return 1
    }
}

# Find and validate all YAML files
YAML_FILES=$(find . -name "*.yaml" -o -name "*.yml" | grep -v ".git" | grep -v "node_modules" | grep -v "DevAge")

ERROR_COUNT=0
for file in $YAML_FILES; do
    if ! validate_yaml "$file"; then
        ((ERROR_COUNT++))
    fi
done

if [ $ERROR_COUNT -gt 0 ]; then
    echo ""
    echo "❌ VALIDATION FAILED: $ERROR_COUNT YAML file(s) contain syntax errors"
    echo "Fix errors before submitting to Cloud Build"
    exit 1
fi

echo ""
echo "✅ All YAML files validated successfully"
exit 0
