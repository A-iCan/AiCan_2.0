#!/usr/bin/env bash
# P0 End-to-End Test: Verify HMAC + Dispatch + Workflow
set -euo pipefail

OWNER="teano-uTTu-9788"
REPO="AiCan_2.0"

echo "════════════════════════════════════════════════════════"
echo "  P0 END-TO-END TEST"
echo "════════════════════════════════════════════════════════"
echo ""
echo "Test Flow:"
echo "  1. Verify RELAY_HMAC_SECRET accessible"
echo "  2. Generate signed payload"
echo "  3. Dispatch to coordination-loop"
echo "  4. Monitor workflow execution"
echo "  5. Verify signature validation"
echo ""

# 1. Check if secret is configured (indirect check)
echo "=== Step 1: Verify Secret Access ==="
if [ -z "${RELAY_HMAC_SECRET:-}" ]; then
  echo "❌ BLOCKED: RELAY_HMAC_SECRET not set in environment"
  echo ""
  echo "This test requires the secret to be available as an environment variable."
  echo "Export it temporarily for this test:"
  echo ""
  echo "  export RELAY_HMAC_SECRET=\"<value-from-github-secrets>\""
  echo ""
  echo "Or run this test via GitHub Actions where secrets are automatically available."
  exit 1
fi
echo "✅ RELAY_HMAC_SECRET present in environment"
echo ""

# 2. Generate signed payload
echo "=== Step 2: Generate Signed Payload ==="
CID="p0-e2e-test-$(date +%s)"
cat > /tmp/p0_payload.json <<EOF
{
  "action": "coordination-loop",
  "correlation_id": "${CID}",
  "requester": "CU3",
  "origin": "CU",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "metadata": {
    "test": "p0_end_to_end",
    "purpose": "Verify HMAC verification + dispatch flow"
  }
}
EOF

echo "Payload prepared:"
cat /tmp/p0_payload.json | jq .
echo ""

# Generate signature
python3 scripts/generate_hmac_signature.py --add-signature "$(cat /tmp/p0_payload.json)" > /tmp/p0_payload_signed.json

if [ ! -s /tmp/p0_payload_signed.json ]; then
  echo "❌ FAILED: Signature generation failed"
  exit 1
fi

echo "✅ Payload signed successfully:"
cat /tmp/p0_payload_signed.json | jq .
echo ""

# 3. Dispatch to coordination-loop
echo "=== Step 3: Dispatch to GitHub ==="

# Build dispatch payload with proper format
# client_payload must be a JSON object, not a string
DISPATCH_PAYLOAD=$(jq -n \
  --arg event "coordination-loop" \
  --argjson payload "$(cat /tmp/p0_payload_signed.json)" \
  '{event_type: $event, client_payload: $payload}')

gh api "repos/${OWNER}/${REPO}/dispatches" \
  --method POST \
  --input <(echo "$DISPATCH_PAYLOAD")

if [ $? -eq 0 ]; then
  echo "✅ Dispatch sent successfully"
else
  echo "❌ FAILED: Dispatch failed"
  exit 1
fi
echo ""

# 4. Monitor workflow
echo "=== Step 4: Monitor Workflow Execution ==="
echo "Waiting 10 seconds for workflow to start..."
sleep 10

echo "Recent workflow runs:"
gh run list --repo "${OWNER}/${REPO}" --workflow coordination-dispatch.yml --limit 5 --json status,conclusion,name,databaseId,createdAt

echo ""
echo "Looking for correlation_id: ${CID}"
echo ""

# Find the specific run
RUN_ID=$(gh run list --repo "${OWNER}/${REPO}" --workflow coordination-dispatch.yml --limit 10 --json databaseId,createdAt --jq '.[0].databaseId' 2>/dev/null || echo "")

if [ -n "$RUN_ID" ]; then
  echo "Most recent run ID: $RUN_ID"
  echo ""
  echo "=== Step 5: Verify Workflow Logs ==="
  echo "Waiting for run to complete (max 60s)..."
  
  # Wait for completion
  for i in {1..12}; do
    STATUS=$(gh run view "$RUN_ID" --repo "${OWNER}/${REPO}" --json status,conclusion --jq '.status' 2>/dev/null || echo "unknown")
    
    if [ "$STATUS" = "completed" ]; then
      CONCLUSION=$(gh run view "$RUN_ID" --repo "${OWNER}/${REPO}" --json conclusion --jq '.conclusion')
      echo "✅ Run completed with conclusion: $CONCLUSION"
      break
    fi
    
    echo "Status: $STATUS (attempt $i/12)"
    sleep 5
  done
  
  echo ""
  echo "=== Verification Step Logs ==="
  gh run view "$RUN_ID" --repo "${OWNER}/${REPO}" --log | grep -A 10 "Verify HMAC Signature" || echo "⚠️  Could not extract verification logs"
  
  echo ""
  echo "Full run details:"
  gh run view "$RUN_ID" --repo "${OWNER}/${REPO}"
else
  echo "⚠️  Could not find workflow run"
fi

echo ""
echo "════════════════════════════════════════════════════════"
echo "  P0 E2E TEST COMPLETE"
echo "════════════════════════════════════════════════════════"
echo ""
echo "Correlation ID: ${CID}"
echo "Test artifacts saved to /tmp/p0_payload*.json"
echo ""
echo "To verify manually:"
echo "  1. Check workflow run logs for signature verification"
echo "  2. Confirm 'verification_status=verified' in logs"
echo "  3. Verify provenance artifact uploaded"

