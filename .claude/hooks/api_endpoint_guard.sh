#!/bin/bash

# API Endpoint Guard - Prevents deployment of broken endpoints
# Activated before any commit that modifies API endpoints
# Part of SOP v25.2 Anti-Hallucination Protocol

set -e

echo "🔐 API ENDPOINT GUARD ACTIVATED"
echo "=================================="
echo ""

# Check if api.py was modified
if ! git diff --cached --name-only | grep -q "aican/api.py"; then
    echo "✓ No API changes detected - skipping endpoint validation"
    exit 0
fi

echo "⚠️  api.py modified - Running endpoint validation tests..."
echo ""

# Test 1: Syntax validation
echo "TEST 1: Python syntax validation"
if python3 -m py_compile aican/api.py 2>/dev/null; then
    echo "  ✅ Syntax valid"
else
    echo "  ❌ SYNTAX ERROR - Fix before commit"
    exit 1
fi

# Test 2: Import validation
echo ""
echo "TEST 2: Import validation"
if python3 -c "from aican.api import app" 2>/dev/null; then
    echo "  ✅ API imports successfully"
else
    echo "  ❌ IMPORT ERROR - Fix before commit"
    exit 1
fi

# Test 3: Endpoint registration check
echo ""
echo "TEST 3: Endpoint registration"
endpoints=$(python3 << 'PYEOF'
from aican.api import app
endpoints = [route.path for route in app.routes if "api" in str(route.path)]
print(len(endpoints))
PYEOF
)

if [ "$endpoints" -gt 0 ]; then
    echo "  ✅ $endpoints endpoints registered"
else
    echo "  ⚠️  No /api/* endpoints found"
fi

# Test 4: Critical new endpoint test (if POST /api/* endpoint added)
echo ""
echo "TEST 4: New endpoint functionality test"
if grep -q "def.*mergeproof" aican/api.py; then
    echo "  Detected MergeProof endpoint - running functional test..."

    python3 << 'TESTEOF'
from fastapi.testclient import TestClient
from aican.api import app
import sys

client = TestClient(app)

# Test the MergeProof endpoint specifically
try:
    response = client.post("/api/mergeproof/evaluate", json={
        "dashboard_url": "https://test.example.com",
        "page_title": "Test Dashboard",
        "priority_level": "normal"
    })

    if response.status_code == 200:
        data = response.json()
        # Verify response structure
        assert "score" in data, "Missing 'score' in response"
        assert "status" in data, "Missing 'status' in response"
        print("    ✅ MergeProof endpoint test passed (200 OK)")
        sys.exit(0)
    else:
        print(f"    ❌ MergeProof endpoint returned {response.status_code}: {response.text[:100]}")
        sys.exit(1)

except Exception as e:
    print(f"    ❌ MergeProof endpoint test failed: {e}")
    sys.exit(1)
TESTEOF

    if [ $? -ne 0 ]; then
        echo "  ❌ Endpoint test FAILED - Fix before commit"
        exit 1
    fi
else
    echo "  ✓ No new /api/mergeproof* endpoints detected"
fi

# Final summary
echo ""
echo "=================================="
echo "✅ ALL ENDPOINT VALIDATION PASSED"
echo "Safe to commit API changes"
echo ""
