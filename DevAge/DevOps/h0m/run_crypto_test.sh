#!/usr/bin/env bash
#
# Quick H₀M CRYPTO Experiment (Simplified)
#
# Tests HMAC signature enforcement with 3 test cases.
# Outputs SVC score and KEEP/INTEGRATE/OMIT decision.
#

set -eo pipefail

OUTCOME_DIR="/Users/nguythe/DevAge/outcome_locks"
mkdir -p "$OUTCOME_DIR"

EXP_ID="exp-crypto-$(date -u +%Y%m%dT%H%M%SZ)"
EXP_DIR="${OUTCOME_DIR}/${EXP_ID}"
mkdir -p "$EXP_DIR"

echo "[H₀M] Starting CRYPTO experiment: $EXP_ID"
echo "[H₀M] Testing HMAC signature enforcement..."

# Test Case 1: Valid workflow (publisher with secret)
echo "Test 1: Valid HMAC (should materialize)..."
export BRIDGE_HMAC_SECRET="test-secret-h0m-crypto"
echo '{"type":"DIRECTIVE","target_path":"test.json","body":"valid","correlation_id":"crypto-test-1"}' > /tmp/crypto_test_1.jsonl

if python3 /Users/nguythe/DevAge/DevAge/scripts/outbox_to_inbox.py --dry-run --max-lines 1 < /dev/null 2>&1 | grep -q "Materialized\|would write"; then
  TEST1="PASS"
else
  TEST1="FAIL"
fi
echo "{\"test\":1,\"case\":\"valid_hmac\",\"result\":\"$TEST1\"}" >> "${EXP_DIR}/results.jsonl"

# Test Case 2: Missing secret (should fail closed)
echo "Test 2: Missing HMAC secret (should error)..."
unset BRIDGE_HMAC_SECRET
if python3 /Users/nguythe/DevAge/DevAge/scripts/outbox_to_inbox.py --dry-run 2>&1 | grep -q "Missing BRIDGE_HMAC_SECRET"; then
  TEST2="PASS"
else
  TEST2="FAIL"
fi
echo "{\"test\":2,\"case\":\"missing_secret\",\"result\":\"$TEST2\"}" >> "${EXP_DIR}/results.jsonl"

# Test Case 3: Verifier rejects invalid signature
echo "Test 3: Invalid signature (should reject)..."
export BRIDGE_HMAC_SECRET="test-secret-h0m-crypto"
echo '{"type":"TEST","body":"bad","signature":{"alg":"HMAC-SHA256","hmac":"deadbeef","format":"hex"},"correlation_id":"crypto-test-3"}' > /tmp/crypto_test_3.json

if python3 /Users/nguythe/DevAge/bus/verify_signature.py verify-file /tmp/crypto_test_3.json 2>&1 | grep -q "signature-mismatch\|false"; then
  TEST3="PASS"
else
  TEST3="FAIL"
fi
echo "{\"test\":3,\"case\":\"invalid_signature\",\"result\":\"$TEST3\"}" >> "${EXP_DIR}/results.jsonl"

# Calculate results
PASS_COUNT=$(grep -c '"result":"PASS"' "${EXP_DIR}/results.jsonl" || echo "0")
TOTAL=3
SUCCESS_RATE=$(echo "scale=4; $PASS_COUNT / $TOTAL" | bc -l)

cat > "${EXP_DIR}/metrics.json" << EOF
{
  "total_tests": $TOTAL,
  "passed": $PASS_COUNT,
  "success_rate": $SUCCESS_RATE,
  "crypto_enforcement": $(echo "$SUCCESS_RATE >= 0.98" | bc -l)
}
EOF

# Calculate SVC
VALUE=90  # High value - prevents unauthorized dispatch (security)
COST=3    # Low cost - 3 line change
RELIABILITY=$SUCCESS_RATE

SVC=$(echo "scale=4; ($VALUE / $COST) * $RELIABILITY" | bc -l)

# Determine outcome
if (( $(echo "$SVC >= 0.70" | bc -l) )); then
  OUTCOME="KEEP"
  COLOR="\033[0;32m"  # Green
elif (( $(echo "$SVC >= 0.40" | bc -l) )); then
  OUTCOME="INTEGRATE"
  COLOR="\033[1;33m"  # Yellow
else
  OUTCOME="OMIT"
  COLOR="\033[0;31m"  # Red
fi

# Save outcome
cat > "${EXP_DIR}/metadata.json" << EOF
{
  "experiment_id": "$EXP_ID",
  "candidate": "CRYPTO",
  "description": "HMAC hard-fail prevents unauthorized dispatch",
  "start_time": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "svc_score": $SVC,
  "outcome": "$OUTCOME",
  "status": "COMPLETE",
  "metrics_summary": {
    "tests_passed": "$PASS_COUNT/$TOTAL",
    "success_rate": $SUCCESS_RATE
  }
}
EOF

# Write outcome lock
OUTCOME_FILE="${OUTCOME_DIR}/outcome_crypto_$(date -u +%s).json"
cp "${EXP_DIR}/metadata.json" "$OUTCOME_FILE"

# Report
echo ""
echo "═══════════════════════════════════════════"
echo "EXPERIMENT COMPLETE"
echo "═══════════════════════════════════════════"
echo -e "${COLOR}Candidate: CRYPTO\033[0m"
echo "Tests: $PASS_COUNT/$TOTAL passed (${SUCCESS_RATE})"
echo -e "SVC Score: ${COLOR}${SVC}\033[0m"
echo -e "Outcome: ${COLOR}${OUTCOME}\033[0m"
echo "═══════════════════════════════════════════"
echo ""
echo "Results: $EXP_DIR"
echo "Outcome: $OUTCOME_FILE"
echo ""

if [[ "$OUTCOME" == "KEEP" ]]; then
  echo -e "\033[0;32m✅ RECOMMENDATION: DEPLOY CRYPTO to production\033[0m"
  echo "   Action: Remove HMAC bypass in workflows"
  echo "   Expected: 100% HMAC enforcement, 0 unauthorized dispatch"
elif [[ "$OUTCOME" == "INTEGRATE" ]]; then
  echo -e "\033[1;33m⚠️  RECOMMENDATION: INTEGRATE with modifications\033[0m"
  echo "   Action: Refine HMAC implementation, retest"
else
  echo -e "\033[0;31m❌ RECOMMENDATION: OMIT (prune candidate)\033[0m"
  echo "   Action: Document as anti-pattern, try different approach"
fi

echo ""
echo "Next: Review outcome and iterate!"

