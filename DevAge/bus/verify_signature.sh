#!/usr/bin/env bash
# verify_signature.sh
#
# Verifies HMAC-SHA256 signatures in message_bus.jsonl
# 
# Usage:
#   export RELAY_HMAC_SECRET="your-secret-here"
#   ./verify_signature.sh [path/to/message_bus.jsonl]
#
# Exit codes:
#   0 - All signatures valid (or no signed messages found)
#   1 - Signature verification failed
#   2 - Missing RELAY_HMAC_SECRET
#   3 - Missing input file

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check for RELAY_HMAC_SECRET
if [[ -z "${RELAY_HMAC_SECRET:-}" ]]; then
    echo -e "${RED}ERROR: RELAY_HMAC_SECRET environment variable not set${NC}" >&2
    exit 2
fi

# Get input file (default to message_bus.jsonl in same directory)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INPUT_FILE="${1:-${SCRIPT_DIR}/message_bus.jsonl}"

if [[ ! -f "$INPUT_FILE" ]]; then
    echo -e "${RED}ERROR: Input file not found: $INPUT_FILE${NC}" >&2
    exit 3
fi

# Counters
total_lines=0
signed_lines=0
verified_lines=0
failed_lines=0

echo "Verifying signatures in: $INPUT_FILE"
echo "----------------------------------------"

# Function to compute HMAC signature for a JSON payload
compute_signature() {
    local json_payload="$1"
    
    # Remove signature field and sort keys to get canonical JSON
    # Using jq for canonical JSON (sorted keys, compact)
    local canonical_json
    canonical_json=$(echo "$json_payload" | jq -c -S 'del(.signature)')
    
    # Compute HMAC-SHA256 and encode in base64
    echo -n "$canonical_json" | openssl dgst -sha256 -hmac "$RELAY_HMAC_SECRET" -binary | base64
}

# Read and verify each line
while IFS= read -r line || [[ -n "$line" ]]; do
    total_lines=$((total_lines + 1))
    
    # Skip empty lines
    if [[ -z "$line" ]]; then
        continue
    fi
    
    # Check if line has a signature field
    if echo "$line" | jq -e '.signature' >/dev/null 2>&1; then
        signed_lines=$((signed_lines + 1))
        
        # Extract the signature from the message
        claimed_signature=$(echo "$line" | jq -r '.signature')
        
        # Compute the expected signature
        expected_signature=$(compute_signature "$line")
        
        # Compare signatures
        if [[ "$claimed_signature" == "$expected_signature" ]]; then
            verified_lines=$((verified_lines + 1))
            echo -e "${GREEN}✓${NC} Line $total_lines: Signature valid"
        else
            failed_lines=$((failed_lines + 1))
            echo -e "${RED}✗${NC} Line $total_lines: Signature INVALID"
            echo "  Expected: $expected_signature"
            echo "  Got:      $claimed_signature"
        fi
    fi
done < "$INPUT_FILE"

echo "----------------------------------------"
echo "Total lines:    $total_lines"
echo "Signed lines:   $signed_lines"
echo "Verified:       $verified_lines"
echo "Failed:         $failed_lines"

if [[ $failed_lines -gt 0 ]]; then
    echo -e "${RED}VERIFICATION FAILED${NC}"
    exit 1
elif [[ $signed_lines -eq 0 ]]; then
    echo -e "${YELLOW}No signed messages found${NC}"
    exit 0
else
    echo -e "${GREEN}ALL SIGNATURES VALID${NC}"
    exit 0
fi
