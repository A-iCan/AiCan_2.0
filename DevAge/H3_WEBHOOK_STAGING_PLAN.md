# H3: Revenue Webhook - Staging Plan

## Objective
Deploy a REAL webhook handler (not simulated) to Vercel staging environment and test against actual Gumroad API sandbox.

## Current Status
- ❌ Previous test: Python `concurrent.futures` with `random.randint()` simulation
- ❌ Evidence quality: Simulated data, no real API integration
- 🟡 Classification: INTEGRATE (staging, real testing required)

## Staging Architecture

### 1. Webhook Handler Deployment

**Location**: `/Users/nguythe/DevAge/projects/AiCan_2.0/webhook-service`

**Requirements**:
- Node.js/Express HTTP server
- Gumroad API HMAC signature verification
- Event logging to database
- Idempotency (duplicate prevention)
- Retry mechanism

**Environment Variables** (Vercel):
```
GUMROAD_SECRET=xxxx  (from Gumroad App Settings)
WEBHOOK_URL=https://webhook-staging.vercel.app/webhooks/gumroad
LOG_LEVEL=debug
```

### 2. Gumroad Sandbox Setup

**Steps**:
1. Create Gumroad Developer Account
2. Create test product in Sandbox
3. Configure webhook endpoint: `https://webhook-staging.vercel.app/webhooks/gumroad`
4. Copy GUMROAD_SECRET to environment

### 3. Test Scenarios

#### 3a: Signature Verification
```bash
# Test HMAC validation
curl -X POST https://webhook-staging.vercel.app/webhooks/gumroad \
  -H "X-Gumroad-Signature: $(echo -n '{"id":123}' | openssl dgst -sha256 -hmac $GUMROAD_SECRET | base64)" \
  -H "Content-Type: application/json" \
  -d '{"id":123,"product_id":"abc"}'

# Expected: HTTP 200 + {"success":true,"signature":"verified"}
```

#### 3b: Real Event Capture
1. Trigger sale in Gumroad Sandbox
2. Verify webhook receives POST request
3. Verify signature validation passes
4. Check database has event record

#### 3c: Load Testing
```bash
# Simulate 100 concurrent webhook events
ab -n 100 -c 10 -p payload.json \
  https://webhook-staging.vercel.app/webhooks/gumroad

# Measure:
# - Response time: < 500ms target
# - Success rate: 100%
# - No dropped events
```

### 4. Success Criteria

| Criteria | Target | Current |
|----------|--------|---------|
| Signature verification | ✅ PASS | PENDING |
| Real Gumroad API integration | ✅ PASS | PENDING |
| Event persistence | ✅ 100% | PENDING |
| Response latency | < 500ms | PENDING |
| Concurrent throughput | 100 req/s | PENDING |
| Error handling | Graceful | PENDING |

## Deployment Steps

### Phase 1: Deploy Handler (5 min)
```bash
cd webhook-service
npm install
vercel deploy --prod
# Update .vercel/project.json
```

### Phase 2: Configure Sandbox (10 min)
```bash
# Set GUMROAD_SECRET in Vercel environment
vercel env set GUMROAD_SECRET "your_secret_here"

# Update Gumroad webhook URL to production
# https://webhook-staging.vercel.app/webhooks/gumroad
```

### Phase 3: Test (15 min)
```bash
# 1. Test signature validation
./tests/test-signature.sh

# 2. Trigger real Gumroad event
# (Manual: purchase in Sandbox)

# 3. Verify in logs
curl https://webhook-staging.vercel.app/debug/events

# 4. Load test
npm run test:load
```

## Real Testing Evidence

When complete, will collect:
- [ ] Webhook handler source code
- [ ] Vercel deployment logs
- [ ] GUMROAD_SECRET configuration verification
- [ ] Signature validation test results
- [ ] Real Gumroad sandbox event logs
- [ ] Load test results (concurrent requests)
- [ ] Database event persistence verification
- [ ] Error handling test results

## Post-Staging Decision

✅ **IF ALL TESTS PASS**:
- Promote webhook-service to production
- Update prod Gumroad webhook URL
- Reclassify H3 to DEPLOYED
- Update SVC to final score

❌ **IF ANY TEST FAILS**:
- Document failure reason
- Fix in staging
- Re-test before promotion
- Extend SVC timeline

---

**Staging Environment**: vercel (staging domain)
**Real API**: Gumroad API (sandbox mode)
**Timeline**: 30 minutes total
**Evidence Quality**: HIGH (real API, real signatures, real events)
