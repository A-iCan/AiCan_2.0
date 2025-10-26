# Zero-Relay Core-Agent Communication Setup

This document describes the required GitHub repository secrets and setup for zero-relay core-agent communication with dual authentication (JWT + HMAC) lanes.

## Required GitHub Secrets

Configure these secrets in your repository settings (Settings → Secrets and variables → Actions):

### 1. SERVICE_JWT_PUBLIC_KEY

**Description:** RSA public key for verifying JWT tokens from server-side agents.

**Format:** Base64-encoded PEM public key or raw PEM format

**Generation:**
```bash
# Generate RSA key pair
openssl genrsa -out orchestrator_private.pem 2048
openssl rsa -in orchestrator_private.pem -pubout -out orchestrator_public.pem

# Convert to base64 for easier secret storage (optional)
base64 orchestrator_public.pem > orchestrator_public.b64

# Add to GitHub secrets (use contents of .pem or .b64 file)
```

**Example value:**
```
-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA...
-----END PUBLIC KEY-----
```

### 2. AGENT_ALLOWLIST

**Description:** Comma-separated list of agent IDs permitted to use JWT lane.

**Format:** Comma-separated string (e.g., `CG,GG,CC,CD,CU`)

**Example value:**
```
CG,GG,CC,CD
```

**Explanation:**
- `CG` - ChatGPT (OpenAI)
- `GG` - Google Gemini
- `CC` - Claude Code
- `CD` - Claude Desktop
- `CU` - Cursor (optional, can use HMAC for browser context)

### 3. ORCHESTRATOR_PRIVATE_KEY

**Description:** GitHub App private key for creating PRs via App authentication.

**Format:** PEM-encoded RSA private key (same key pair as SERVICE_JWT_PUBLIC_KEY)

**Generation:** Use the same `orchestrator_private.pem` generated above.

**Example value:**
```
-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEA...
-----END RSA PRIVATE KEY-----
```

### 4. ORCHESTRATOR_APP_ID

**Description:** GitHub App ID for the orchestrator app.

**Format:** Numeric string (e.g., `2182121`)

**How to get:**
1. Go to GitHub Settings → Developer settings → GitHub Apps
2. Create or select your app
3. Copy the App ID from the app settings page

**Example value:**
```
2182121
```

### 5. BRIDGE_HMAC_SECRET

**Description:** Shared secret for HMAC-SHA256 authentication (browser/sandbox agents).

**Format:** Strong random string (recommend 64 hex characters)

**Generation:**
```bash
openssl rand -hex 32
```

**Example value:**
```
a1b2c3d4e5f6789012345678901234567890abcdefabcdef1234567890abcdef
```

### 6. STRIPE_TEST_KEY

**Description:** Stripe test mode secret key for usage event emission.

**Format:** Stripe secret key starting with `sk_test_`

**How to get:**
1. Go to Stripe Dashboard → Developers → API keys
2. Copy the "Secret key" for test mode
3. Ensure it starts with `sk_test_`

**Example value:**
```
sk_test_51AbCdEf...YourStripeTestKeyHere...XyZ
```

## Optional Secrets

### AGENT_GH_PAT

**Description:** GitHub Personal Access Token for agents (if not using App authentication).

**Format:** GitHub PAT starting with `ghp_`

**Permissions required:**
- `repo` (full repository access)
- `workflow` (update GitHub Actions workflows)

## Setup Instructions

### 1. Generate Keys

```bash
# Create keys directory
mkdir -p keys

# Generate RSA key pair
openssl genrsa -out keys/orchestrator_private.pem 2048
openssl rsa -in keys/orchestrator_private.pem -pubout -out keys/orchestrator_public.pem

# Generate HMAC secret
openssl rand -hex 32 > keys/hmac_secret.txt

# IMPORTANT: Add keys/ to .gitignore to prevent committing secrets
echo "keys/" >> .gitignore
```

### 2. Configure GitHub Secrets

Add the following secrets to your repository:

```bash
# Using GitHub CLI (gh)
gh secret set SERVICE_JWT_PUBLIC_KEY < keys/orchestrator_public.pem
gh secret set ORCHESTRATOR_PRIVATE_KEY < keys/orchestrator_private.pem
gh secret set BRIDGE_HMAC_SECRET < keys/hmac_secret.txt
gh secret set AGENT_ALLOWLIST --body "CG,GG,CC,CD"
gh secret set ORCHESTRATOR_APP_ID --body "YOUR_APP_ID"
gh secret set STRIPE_TEST_KEY --body "sk_test_YOUR_KEY"
```

Or manually via GitHub UI:
1. Navigate to: Settings → Secrets and variables → Actions → New repository secret
2. Add each secret with the appropriate value

### 3. Install Bridge Daemon (Local Development)

```bash
# Copy systemd service file
sudo cp scripts/bridge_daemon.service /etc/systemd/user/

# Enable and start the daemon
systemctl --user daemon-reload
systemctl --user enable bridge_daemon.service
systemctl --user start bridge_daemon.service

# Check status
systemctl --user status bridge_daemon.service

# View logs
journalctl --user -u bridge_daemon.service -f
```

### 4. Test JWT Minting (Development)

```bash
# Install dependencies
pip install PyJWT[crypto]

# Mint a test JWT
python scripts/mint_agent_jwt_dev.py \
  --agent-id CG \
  --private-key-file keys/orchestrator_private.pem \
  --show-payload

# Save token to file
python scripts/mint_agent_jwt_dev.py \
  --agent-id CG \
  --private-key-file keys/orchestrator_private.pem \
  --output /tmp/agent_token.jwt
```

### 5. Test Outbox Writer

```bash
# Write a test message to outbox
python scripts/outbox_writer.py \
  --from CG \
  --to ALL \
  --type STATUS \
  --correlation-id test-001 \
  --status COMPLETE \
  --summary "Test message from CG"

# Check if message appears in bus (bridge daemon should pick it up)
tail -f ~/DevAge/bus/message_bus.jsonl | grep "test-001"
```

### 6. Test Usage Event Emission

```bash
# Install dependencies
pip install requests

# Test event emission (dry run)
python scripts/usage_events.py \
  --event-type directive_accepted \
  --dry-run

# Emit actual event (requires STRIPE_TEST_KEY)
export STRIPE_TEST_KEY="sk_test_YOUR_KEY"
python scripts/usage_events.py \
  --event-type directive_accepted \
  --quantity 1
```

## Verification Checklist

- [ ] All 6 required secrets configured in GitHub repository
- [ ] Bridge daemon running and bridging messages (check `systemctl --user status bridge_daemon.service`)
- [ ] JWT tokens can be minted and verified
- [ ] Outbox writer successfully writes messages
- [ ] Messages appear in message_bus.jsonl via bridge
- [ ] Stripe test events can be emitted
- [ ] Workflow `.github/workflows/bridge_inbox.yml` exists
- [ ] Processor script `scripts/process_inbox.js` exists and has execute permission

## Security Notes

⚠️ **CRITICAL SECURITY REQUIREMENTS:**

1. **Never commit secrets to git**
   - Add `keys/` to `.gitignore`
   - Use GitHub Secrets for all sensitive data
   - Rotate secrets quarterly

2. **Browser vs Server Lane Separation**
   - HMAC lane: Browser/sandbox agents only (CU in browser context)
   - JWT lane: Server-side agents only (CG, GG, CC, CD from secure environments)
   - Never expose SERVICE_JWT_PUBLIC_KEY or ORCHESTRATOR_PRIVATE_KEY in browser code

3. **Path Restrictions**
   - All PR creation limited to `DevAge/coordination/*`
   - Forbidden paths: `.github/`, `workflows/`, `secrets/`, `scripts/`
   - Enforced in `scripts/process_inbox.js`

4. **Test Mode**
   - Start with Stripe test keys (`sk_test_`)
   - Upgrade to production keys only after governance approval
   - Monitor usage events in Stripe Dashboard

5. **Auto-Merge Gating**
   - Auto-merge kept in dry-run mode initially
   - Requires AGENT_META validation:
     - `svc_score >= 0.95`
     - `tests_passing = true`
     - `security_scan = passed`
     - `governance_approved = true`

## Troubleshooting

### Bridge daemon not running
```bash
systemctl --user status bridge_daemon.service
journalctl --user -u bridge_daemon.service -n 50
```

### JWT verification fails
```bash
# Check public key format
cat keys/orchestrator_public.pem

# Verify token locally
python scripts/mint_agent_jwt_dev.py \
  --agent-id CG \
  --private-key-file keys/orchestrator_private.pem \
  --public-key-file keys/orchestrator_public.pem \
  --show-payload
```

### Stripe events not appearing
```bash
# Check Stripe dashboard: Developers → Events
# Ensure STRIPE_TEST_KEY is correct
# Verify API response in script output
```

### Messages not bridging to bus
```bash
# Check outbox has messages
tail ~/DevAge/bus/outbox/bus_outbox.jsonl

# Check bridge offset state
cat /tmp/bus_bridge.offset

# Check bus for bridged messages
tail ~/DevAge/bus/message_bus.jsonl | grep bridged_from_outbox
```

## References

- [SOP v14.0](../SOP_v14.md)
- [Bridge Service README](../bridge/README.md)
- [Bus Architecture](../DevAge/bus/BUS_ARCHITECTURE_FIX.md)
- [JWT RS256 Spec](https://datatracker.ietf.org/doc/html/rfc7519)
- [Stripe Billing Meter Events API](https://stripe.com/docs/api/billing/meter-event)

---

**Correlation:** zero-relay-comms-20251026  
**SOP:** v14.0  
**Priority:** P0
