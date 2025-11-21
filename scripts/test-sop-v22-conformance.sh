#!/bin/bash
# Test SOP v22 conformance check locally

set -e

PR_BODY='## Test PR

sop: "v22.0"

<!--AGENT_META
{
  "sop": "v22.0",
  "correlation_id": "test-001",
  "agent_id": "CU"
}
-->

This is a test PR to validate SOP v22 conformance.'

echo "Testing SOP v22 conformance check..."
echo ""

# Test 1: Check for SOP v22 declaration
echo "Test 1: Checking for SOP v22 declaration..."
if echo "$PR_BODY" | grep -qE '(sop:\s*v22|sop:\s*"v22(\.[0-9]+)?")'; then
  echo "✅ PASS: Found SOP v22 declaration"
else
  echo "❌ FAIL: No SOP v22 declaration"
  exit 1
fi

# Test 2: Check for AGENT_META block
echo ""
echo "Test 2: Checking for AGENT_META block..."
if echo "$PR_BODY" | grep -q '<!--AGENT_META'; then
  echo "✅ PASS: Found AGENT_META block"
else
  echo "⚠️  WARNING: No AGENT_META block (optional but recommended)"
fi

# Test 3: Validate AGENT_META JSON
echo ""
echo "Test 3: Validating AGENT_META JSON..."
META_JSON=$(echo "$PR_BODY" | sed -n '/<!--AGENT_META/,/-->/p' | sed '1d;$d')

if [ -n "$META_JSON" ]; then
  if echo "$META_JSON" | jq empty 2>/dev/null; then
    echo "✅ PASS: AGENT_META JSON is valid"
    
    # Check required fields
    if echo "$META_JSON" | jq -e '.sop' >/dev/null 2>&1; then
      SOP_VERSION=$(echo "$META_JSON" | jq -r '.sop')
      echo "  SOP version: $SOP_VERSION"
    fi
    
    if echo "$META_JSON" | jq -e '.correlation_id' >/dev/null 2>&1; then
      CORRELATION_ID=$(echo "$META_JSON" | jq -r '.correlation_id')
      echo "  Correlation ID: $CORRELATION_ID"
    fi
    
    if echo "$META_JSON" | jq -e '.agent_id' >/dev/null 2>&1; then
      AGENT_ID=$(echo "$META_JSON" | jq -r '.agent_id')
      echo "  Agent ID: $AGENT_ID"
    fi
  else
    echo "❌ FAIL: AGENT_META JSON is invalid"
    exit 1
  fi
fi

# Test 4: Canonical SOP file exists
echo ""
echo "Test 4: Checking for canonical SOP file..."
if [ -f "docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md" ]; then
  echo "✅ PASS: Canonical SOP v22 file exists"
else
  echo "❌ FAIL: Canonical SOP v22 file not found"
  exit 1
fi

echo ""
echo "=========================================="
echo "✅ All conformance checks PASSED"
echo "=========================================="
