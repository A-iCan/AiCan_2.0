# Bridge Integration Guide - Usage Events

## Add to `scripts/process_inbox.js` or `DevAge/bridge/dual_lane_server.js`

### Step 1: Add helper function (top of file)

```javascript
const { spawnSync } = require("child_process");

function emitUsage(event) {
  try {
    const p = spawnSync("python3", ["scripts/usage_events.py"], {
      input: JSON.stringify(event),
      env: process.env,
      encoding: "utf-8",
    });
    console.log("USAGE_EMIT_OK");
  } catch (e) {
    console.log("USAGE_EMIT_FAIL", e?.message || String(e));
  }
}
```

### Step 2: Emit when directive accepted

```javascript
// After HMAC/JWT validation passes
emitUsage({
  event_type: "directive.accepted",
  agent_id: verifiedAgentId, // from JWT claim or allowlist
  correlation_id: body?.correlation_id || "unknown",
  unit: "directive",
  quantity: 1
});
```

### Step 3: Emit when PR created

```javascript
// After PR successfully created
emitUsage({
  event_type: "pr.created",
  agent_id: verifiedAgentId,
  pr_number: createdPrNumber,
  unit: "automation",
  quantity: 1,
  confidence: meta?.confidence || 0,
  lines_changed: meta?.lines_changed || 0
});
```

### Step 4: Test locally

```bash
# Run usage_events.py standalone
python3 scripts/usage_events.py

# Expected output:
# USAGE_EVENT {"ts":1730000000,"service":"aican-bridge","schema":"usage.v1","event_type":"directive.accepted",...}
```

### Step 5: Pipe to Stripe collector (production)

```bash
# Read logs and forward to Stripe
tail -f bridge.log | python3 billing/stripe_collector.py

# Or in Cloud Run / Actions: logs automatically piped
```

---

## Stripe Setup (Optional - For Monetization)

### 1. Create Stripe Product
```bash
# In Stripe Dashboard or via CLI
stripe products create --name "AiCan Agent Automation" --description "Metered usage for autonomous code improvements"

# Create price (metered billing)
stripe prices create \
  --product prod_XXX \
  --currency usd \
  --billing_scheme per_unit \
  --recurring '{"usage_type":"metered","interval":"month"}' \
  --unit_amount 100  # $1.00 per unit
```

### 2. Set Environment
```bash
export STRIPE_API_KEY=sk_test_...
export STRIPE_PRICE_ID_AUTOMATION=price_...
export CUSTOMER_LOOKUP_TABLE='{"AutonomousCodeImprover":"cus_abc123"}'
```

### 3. Test
```bash
echo 'USAGE_EVENT {"ts":1730000000,"agent_id":"AutonomousCodeImprover","quantity":5}' | \
  python3 billing/stripe_collector.py
```

---

## Security Notes

- **Usage events**: Logged to Actions/Cloud Run (audit trail)
- **Stripe API key**: Use test key for dry-run, live key in production secrets
- **Customer mapping**: Store in secure DB or secret manager (not hardcoded)
- **Validation**: Verify agent_id matches allowlist before emitting events

---

## End Point

**You're done when**:
1. ✅ Bridge emits USAGE_EVENT lines
2. ✅ Collector forwards to Stripe successfully
3. ✅ Stripe dashboard shows usage increments
4. ✅ First $1 charged for agent automation

**Then iterate and scale.**

