#!/bin/bash
# Comprehensive validation script for agent guardrails enhancements
# Validates: schema, tests, pre-commit hooks, documentation

set -e  # Exit on error

echo "=========================================="
echo "Agent Guardrails Enhancement Validation"
echo "=========================================="
echo ""

# 1. Validate schema JSON syntax
echo "1️⃣  Validating schema JSON syntax..."
python3 -c "import json; json.load(open('DevAge/bus/schema/coordination_message.schema.json')); print('   ✅ Schema is valid JSON')"
echo ""

# 2. Check idempotency_key field exists
echo "2️⃣  Checking idempotency_key field in schema..."
if grep -q '"idempotency_key"' DevAge/bus/schema/coordination_message.schema.json; then
    echo "   ✅ idempotency_key field found in schema"
else
    echo "   ❌ idempotency_key field NOT found in schema"
    exit 1
fi
echo ""

# 3. Run idempotency tests
echo "3️⃣  Running idempotency tests..."
python3 -m pytest DevAge/tests/test_bus_idempotency.py -v --tb=short
echo "   ✅ All tests passed"
echo ""

# 4. Validate pre-commit config
echo "4️⃣  Validating pre-commit configuration..."
if grep -q 'check-jsonschema' .pre-commit-config.yaml; then
    echo "   ✅ check-jsonschema hook found in pre-commit config"
else
    echo "   ❌ check-jsonschema hook NOT found"
    exit 1
fi
echo ""

# 5. Check documentation exists
echo "5️⃣  Checking documentation..."
if [ -f "DevAge/bus/README.md" ]; then
    echo "   ✅ DevAge/bus/README.md exists"
    wc -l DevAge/bus/README.md | awk '{print "   📄 Documentation: " $1 " lines"}'
else
    echo "   ❌ DevAge/bus/README.md NOT found"
    exit 1
fi

if [ -f "CRITICAL_ANALYSIS_AGENT_GUARDRAILS.md" ]; then
    echo "   ✅ CRITICAL_ANALYSIS_AGENT_GUARDRAILS.md exists"
    wc -l CRITICAL_ANALYSIS_AGENT_GUARDRAILS.md | awk '{print "   📄 Analysis: " $1 " lines"}'
else
    echo "   ❌ CRITICAL_ANALYSIS_AGENT_GUARDRAILS.md NOT found"
    exit 1
fi
echo ""

# 6. Validate backward compatibility (existing messages without idempotency_key)
echo "6️⃣  Validating backward compatibility..."
python3 << 'PYEOF'
import json
from pathlib import Path

schema_path = Path("DevAge/bus/schema/coordination_message.schema.json")
schema = json.load(open(schema_path))

# Check that idempotency_key is NOT in required fields (backward compatibility)
if "idempotency_key" not in schema["required"]:
    print("   ✅ idempotency_key is optional (backward compatible)")
else:
    print("   ❌ idempotency_key is required (BREAKS backward compatibility)")
    exit(1)

# Check that correlation_id IS required (existing)
if "correlation_id" in schema["required"]:
    print("   ✅ correlation_id is still required")
else:
    print("   ❌ correlation_id is NOT required (schema regression)")
    exit(1)
PYEOF
echo ""

# 7. Summary
echo "=========================================="
echo "✅ ALL VALIDATIONS PASSED"
echo "=========================================="
echo ""
echo "Summary of changes:"
echo "  • Schema: Added idempotency_key field (optional)"
echo "  • Pre-commit: Added check-jsonschema validation"
echo "  • Tests: Added 7 test cases for idempotency"
echo "  • Documentation: Created comprehensive README"
echo "  • Analysis: Evidence-based critical assessment"
echo ""
echo "Ready to commit and push!"
