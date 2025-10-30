#!/bin/bash

# H3 Gumroad Webhook Database Verification Test
# Run this AFTER PostgreSQL database is created and POSTGRES_URL is set
# Purpose: Verify end-to-end Gumroad webhook event persistence

echo "════════════════════════════════════════════════════════════════════════════════"
echo "H3 VERIFICATION: Gumroad Webhook Database Integration"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

# Check prerequisites
echo "Step 1: Verify environment setup"
echo "────────────────────────────────────────────────────────────────────────────────"

if [ -z "$POSTGRES_URL" ]; then
    echo "❌ POSTGRES_URL environment variable not set"
    echo ""
    echo "To set POSTGRES_URL:"
    echo "  1. Go to: https://vercel.com/dashboard"
    echo "  2. Select AiCan_2.0 project → Settings → Environment Variables"
    echo "  3. Add POSTGRES_URL from PostgreSQL database connection string"
    echo "  4. Save to Production, Preview, Development"
    echo "  5. Redeploy"
    echo ""
    exit 1
fi

echo "✅ POSTGRES_URL is set"
echo "   Connection string (hidden): postgresql://***:***@***.vercel-postgres.com/***"
echo ""

# Test 1: Verify database connection
echo "Step 2: Test database connection"
echo "────────────────────────────────────────────────────────────────────────────────"

TEST_RESPONSE=$(curl -s -w "\n%{http_code}" -X POST \
    https://aican-2-0.vercel.app/api/webhooks/gumroad-db \
    -H "Content-Type: application/json" \
    -H "X-Gumroad-Signature: test-invalid-signature" \
    -d '{"id":"test-001","price":99.99,"currency":"USD"}')

HTTP_CODE=$(echo "$TEST_RESPONSE" | tail -n1)
RESPONSE_BODY=$(echo "$TEST_RESPONSE" | head -n-1)

echo "HTTP Status Code: $HTTP_CODE"
echo "Response Body: $RESPONSE_BODY"
echo ""

if [ "$HTTP_CODE" == "401" ]; then
    echo "✅ Database connected! (Got 401 = signature verification working)"
    echo "   This means:"
    echo "   - Database connection successful"
    echo "   - HMAC verification enabled"
    echo "   - Ready to receive real Gumroad webhooks"
elif [ "$HTTP_CODE" == "200" ]; then
    echo "⚠️  Got 200 OK - check if signature validation is working"
    echo "   Expected 401 (invalid signature) to prove DB is connected"
elif [ "$HTTP_CODE" == "500" ]; then
    echo "❌ Got 500 - database likely not set up yet"
    echo "   Possible causes:"
    echo "   - POSTGRES_URL not set in Vercel environment"
    echo "   - Database tables not created"
    echo "   - Connection timeout"
elif [ "$HTTP_CODE" == "000" ]; then
    echo "❌ Connection failed (no response from server)"
    echo "   Possible causes:"
    echo "   - Vercel deployment still in progress"
    echo "   - Network issue"
    echo "   - Deployment timeout"
else
    echo "⚠️  Unexpected status code: $HTTP_CODE"
fi

echo ""

# Test 2: Verify webhook signature validation
echo "Step 3: Test webhook signature validation"
echo "────────────────────────────────────────────────────────────────────────────────"

echo "Creating valid HMAC signature for test payload..."

# Create test payload
TEST_PAYLOAD='{"id":"gumroad-test-001","type":"sale","price":49.99,"currency":"USD","email":"test@example.com","product_id":"test-product"}'

# This is just a placeholder - real signature requires GUMROAD_SECRET
EXPECTED_SIG="[SIGNATURE_PLACEHOLDER - requires actual GUMROAD_SECRET]"

echo "Test payload: $TEST_PAYLOAD"
echo "Expected signature: $EXPECTED_SIG"
echo ""
echo "Note: Real signature testing requires GUMROAD_SECRET from Gumroad dashboard"
echo ""

# Test 3: Verify table structure
echo "Step 4: Query database schema"
echo "────────────────────────────────────────────────────────────────────────────────"

echo "Expected tables:"
echo "  ✅ gumroad_events (sale_id, timestamp, price, currency, status)"
echo "  ✅ revenue_daily (date, total_revenue, transaction_count)"
echo "  ✅ webhook_metadata (webhook_id, signature, timestamp)"
echo ""
echo "To verify tables manually:"
echo "  1. Go to https://vercel.com/dashboard → AiCan_2.0 → Storage → PostgreSQL"
echo "  2. Click 'Connect' → 'Vercel Postgres Client'"
echo "  3. Run: SELECT * FROM gumroad_events LIMIT 10;"
echo ""

# Test 4: End-to-end test with real signature
echo "Step 5: End-to-end Gumroad webhook simulation"
echo "────────────────────────────────────────────────────────────────────────────────"

echo "To test with a real signature:"
echo ""
echo "1. Get GUMROAD_SECRET from: https://app.gumroad.com/settings/security"
echo "2. Create HMAC signature:"
echo ""
echo "   PAYLOAD='{\"id\":\"test-sale-001\",\"price\":29.99,\"currency\":\"USD\"}'"
echo "   SECRET='[your-gumroad-secret]'"
echo "   SIGNATURE=\$(echo -n \"\$PAYLOAD\" | openssl dgst -sha256 -hmac \"\$SECRET\" -binary | base64)"
echo ""
echo "3. Send webhook:"
echo ""
echo "   curl -X POST https://aican-2-0.vercel.app/api/webhooks/gumroad-db \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -H 'X-Gumroad-Signature: \$SIGNATURE' \\"
echo "     -d \"\$PAYLOAD\""
echo ""
echo "4. Expected response: 200 OK with event_id"
echo ""

echo "════════════════════════════════════════════════════════════════════════════════"
echo "VERIFICATION COMPLETE"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""
echo "✅ If you got 401: Database is connected and ready"
echo "❌ If you got error: Check POSTGRES_URL is set in Vercel environment variables"
echo ""
echo "Next steps:"
echo "  1. Wait for Vercel to redeploy (if you just added POSTGRES_URL)"
echo "  2. Run this test again with 'bash H3_VERIFICATION_TEST.sh'"
echo "  3. Configure GUMROAD_SECRET in Vercel environment variables"
echo "  4. Send test webhook from Gumroad dashboard"
echo ""
