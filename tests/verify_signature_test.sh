#!/usr/bin/env bash
# verify_signature_test.sh
#
# Test suite for HMAC signature verification
# Tests the verify_signature.sh script with valid and invalid signatures
#
# Usage:
#   export RELAY_HMAC_SECRET="your-test-secret"
#   ./verify_signature_test.sh

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test configuration
if [[ -z "${RELAY_HMAC_SECRET:-}" ]]; then
    echo -e "${RED}ERROR: RELAY_HMAC_SECRET environment variable must be set for tests${NC}" >&2
    echo "Usage: export RELAY_HMAC_SECRET=\"your-test-secret\" && ./verify_signature_test.sh" >&2
    exit 1
fi
TEST_SECRET="$RELAY_HMAC_SECRET"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERIFY_SCRIPT="${SCRIPT_DIR}/../DevAge/bus/verify_signature.sh"
TEMP_DIR=$(mktemp -d)

# Cleanup function
cleanup() {
    rm -rf "$TEMP_DIR"
}
trap cleanup EXIT

echo "================================"
echo "HMAC Signature Verification Test"
echo "================================"
echo ""

# Check dependencies
echo "Checking dependencies..."
if ! command -v jq >/dev/null 2>&1; then
    echo -e "${RED}ERROR: jq is required but not installed${NC}" >&2
    exit 1
fi
if ! command -v openssl >/dev/null 2>&1; then
    echo -e "${RED}ERROR: openssl is required but not installed${NC}" >&2
    exit 1
fi
if [[ ! -f "$VERIFY_SCRIPT" ]]; then
    echo -e "${RED}ERROR: verify_signature.sh not found at $VERIFY_SCRIPT${NC}" >&2
    exit 1
fi
echo -e "${GREEN}✓${NC} All dependencies available"
echo ""

# Test counters
tests_passed=0
tests_failed=0

# Helper function to run a test
run_test() {
    local test_name="$1"
    local expected_exit_code="$2"
    shift 2
    
    echo "Running: $test_name"
    
    if "$@" >/dev/null 2>&1; then
        actual_exit_code=0
    else
        actual_exit_code=$?
    fi
    
    if [[ $actual_exit_code -eq $expected_exit_code ]]; then
        echo -e "${GREEN}✓ PASS${NC}: $test_name"
        tests_passed=$((tests_passed + 1))
        return 0
    else
        echo -e "${RED}✗ FAIL${NC}: $test_name (expected exit $expected_exit_code, got $actual_exit_code)"
        tests_failed=$((tests_failed + 1))
        return 1
    fi
}

# Function to compute HMAC signature using openssl
compute_signature() {
    local json_payload="$1"
    local secret="$2"
    
    # Create canonical JSON (sorted keys, compact)
    local canonical_json
    canonical_json=$(echo "$json_payload" | jq -c -S 'del(.signature)')
    
    # Compute HMAC-SHA256 and encode in base64
    echo -n "$canonical_json" | openssl dgst -sha256 -hmac "$secret" -binary | base64
}

# Test 1: Valid signature
echo "Test 1: Valid signed message"
TEST_FILE_1="$TEMP_DIR/test_valid.jsonl"
TEST_PAYLOAD='{"from":"test_agent","to":"ALL","type":"STATUS","ts":"2025-10-27T13:00:00Z","correlation_id":"test-123","payload":{"status":"OK"}}'
SIGNATURE=$(compute_signature "$TEST_PAYLOAD" "$TEST_SECRET")
SIGNED_PAYLOAD=$(echo "$TEST_PAYLOAD" | jq -c --arg sig "$SIGNATURE" '. + {signature: $sig}')
echo "$SIGNED_PAYLOAD" > "$TEST_FILE_1"

export RELAY_HMAC_SECRET="$TEST_SECRET"
run_test "Valid signature verification" 0 "$VERIFY_SCRIPT" "$TEST_FILE_1"
echo ""

# Test 2: Invalid signature
echo "Test 2: Invalid signed message"
TEST_FILE_2="$TEMP_DIR/test_invalid.jsonl"
INVALID_SIGNATURE="invalid_signature_base64=="
INVALID_PAYLOAD=$(echo "$TEST_PAYLOAD" | jq -c --arg sig "$INVALID_SIGNATURE" '. + {signature: $sig}')
echo "$INVALID_PAYLOAD" > "$TEST_FILE_2"

run_test "Invalid signature detection" 1 "$VERIFY_SCRIPT" "$TEST_FILE_2"
echo ""

# Test 3: No signatures (should pass)
echo "Test 3: Unsigned messages"
TEST_FILE_3="$TEMP_DIR/test_unsigned.jsonl"
echo '{"from":"agent1","to":"ALL","type":"STATUS"}' > "$TEST_FILE_3"
echo '{"from":"agent2","to":"ALL","type":"STATUS"}' >> "$TEST_FILE_3"

run_test "Unsigned messages (no error)" 0 "$VERIFY_SCRIPT" "$TEST_FILE_3"
echo ""

# Test 4: Mixed signed and unsigned
echo "Test 4: Mixed signed and unsigned messages"
TEST_FILE_4="$TEMP_DIR/test_mixed.jsonl"
echo '{"from":"agent1","to":"ALL","type":"STATUS"}' > "$TEST_FILE_4"
echo "$SIGNED_PAYLOAD" >> "$TEST_FILE_4"
echo '{"from":"agent2","to":"ALL","type":"STATUS"}' >> "$TEST_FILE_4"

run_test "Mixed messages with valid signature" 0 "$VERIFY_SCRIPT" "$TEST_FILE_4"
echo ""

# Test 5: Multiple valid signatures
echo "Test 5: Multiple valid signatures"
TEST_FILE_5="$TEMP_DIR/test_multiple.jsonl"
TEST_PAYLOAD_2='{"action":"deploy","origin":"GH","ts":"2025-10-27T13:00:01Z"}'
SIGNATURE_2=$(compute_signature "$TEST_PAYLOAD_2" "$TEST_SECRET")
SIGNED_PAYLOAD_2=$(echo "$TEST_PAYLOAD_2" | jq -c --arg sig "$SIGNATURE_2" '. + {signature: $sig}')
echo "$SIGNED_PAYLOAD" > "$TEST_FILE_5"
echo "$SIGNED_PAYLOAD_2" >> "$TEST_FILE_5"

run_test "Multiple valid signatures" 0 "$VERIFY_SCRIPT" "$TEST_FILE_5"
echo ""

# Test 6: Missing RELAY_HMAC_SECRET
echo "Test 6: Missing secret environment variable"
unset RELAY_HMAC_SECRET
run_test "Missing RELAY_HMAC_SECRET detection" 2 "$VERIFY_SCRIPT" "$TEST_FILE_1"
export RELAY_HMAC_SECRET="$TEST_SECRET"
echo ""

# Test 7: Missing file
echo "Test 7: Missing input file"
run_test "Missing file detection" 3 "$VERIFY_SCRIPT" "/nonexistent/file.jsonl"
echo ""

# Test 8: Signature tamper detection
echo "Test 8: Tamper detection (modified payload)"
TEST_FILE_8="$TEMP_DIR/test_tamper.jsonl"
# Create a valid signed message, then modify the payload while keeping signature
ORIGINAL_PAYLOAD='{"from":"test","to":"ALL","value":100}'
ORIGINAL_SIGNATURE=$(compute_signature "$ORIGINAL_PAYLOAD" "$TEST_SECRET")
# Modify the payload but keep the old signature
TAMPERED_PAYLOAD='{"from":"test","to":"ALL","value":999}'
TAMPERED_WITH_OLD_SIG=$(echo "$TAMPERED_PAYLOAD" | jq -c --arg sig "$ORIGINAL_SIGNATURE" '. + {signature: $sig}')
echo "$TAMPERED_WITH_OLD_SIG" > "$TEST_FILE_8"

run_test "Tamper detection" 1 "$VERIFY_SCRIPT" "$TEST_FILE_8"
echo ""

# Summary
echo "================================"
echo "Test Summary"
echo "================================"
echo "Tests passed: $tests_passed"
echo "Tests failed: $tests_failed"
echo ""

if [[ $tests_failed -eq 0 ]]; then
    echo -e "${GREEN}ALL TESTS PASSED${NC}"
    exit 0
else
    echo -e "${RED}SOME TESTS FAILED${NC}"
    exit 1
fi
