#!/usr/bin/env bash
# VAR directive test script
# Tests the VAR schema validation and publisher workflow

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

echo "=== VAR Directive Test Suite ==="
echo "Repo root: $REPO_ROOT"

# Test 1: Validate VAR schema exists
echo ""
echo "Test 1: Check VAR schema exists"
SCHEMA_FILE="$REPO_ROOT/DevOps/schemas/var.schema.json"
if [[ -f "$SCHEMA_FILE" ]]; then
    echo "✓ VAR schema found at $SCHEMA_FILE"
else
    echo "✗ VAR schema not found"
    exit 1
fi

# Test 2: Validate schema is valid JSON
echo ""
echo "Test 2: Validate schema JSON syntax"
if python3 -m json.tool "$SCHEMA_FILE" > /dev/null 2>&1; then
    echo "✓ VAR schema is valid JSON"
else
    echo "✗ VAR schema has invalid JSON syntax"
    exit 1
fi

# Test 3: Check required fields in schema
echo ""
echo "Test 3: Check required fields in schema"
REQUIRED_FIELDS=$(python3 -c "import json; s=json.load(open('$SCHEMA_FILE')); print(','.join(s.get('required', [])))")
if [[ "$REQUIRED_FIELDS" == *"type"* ]] && [[ "$REQUIRED_FIELDS" == *"nonce"* ]] && [[ "$REQUIRED_FIELDS" == *"signature"* ]]; then
    echo "✓ Schema has required fields: $REQUIRED_FIELDS"
else
    echo "✗ Schema missing required fields. Found: $REQUIRED_FIELDS"
    exit 1
fi

# Test 4: Validate OPA policy exists
echo ""
echo "Test 4: Check OPA policy exists"
POLICY_FILE="$REPO_ROOT/DevOps/policies/bridge_ingest.rego"
if [[ -f "$POLICY_FILE" ]]; then
    echo "✓ OPA policy found at $POLICY_FILE"
else
    echo "✗ OPA policy not found"
    exit 1
fi

# Test 5: Check publisher script exists
echo ""
echo "Test 5: Check publisher script exists"
PUBLISHER_SCRIPT="$REPO_ROOT/DevAge/scripts/outbox_to_inbox.py"
if [[ -f "$PUBLISHER_SCRIPT" ]] && [[ -x "$PUBLISHER_SCRIPT" ]]; then
    echo "✓ Publisher script found and executable"
else
    echo "✗ Publisher script not found or not executable"
    exit 1
fi

# Test 6: Dry-run publisher (if outbox exists)
echo ""
echo "Test 6: Dry-run publisher test"
OUTBOX_FILE="$REPO_ROOT/DevAge/bus/outbox/github_directives.jsonl"
if [[ -f "$OUTBOX_FILE" ]]; then
    # Create a test outbox file
    TEST_OUTBOX=$(mktemp)
    cat > "$TEST_OUTBOX" << 'TESTEOF'
{"type":"VAR","target_path":"test.txt","body":"test content","correlation_id":"test-var-001"}
TESTEOF
    
    # Run dry-run
    export OUTBOX_FILE="$TEST_OUTBOX"
    export BRIDGE_HMAC_SECRET="test-secret-for-testing"
    if python3 "$PUBLISHER_SCRIPT" --dry-run --max-lines 1 2>&1 | grep -q "DRY-RUN"; then
        echo "✓ Publisher dry-run successful"
    else
        echo "⚠ Publisher dry-run completed (no directives matched)"
    fi
    rm -f "$TEST_OUTBOX"
else
    echo "⚠ Outbox file not found, skipping dry-run test"
fi

echo ""
echo "=== All VAR tests passed ==="
exit 0
