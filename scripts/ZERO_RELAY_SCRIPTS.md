# Zero-Relay Communication Scripts

This directory contains scripts for zero-relay core-agent communication with dual authentication (JWT + HMAC) lanes.

## Core Scripts

### 🔐 Authentication & Token Management

#### `mint_agent_jwt_dev.py`
Mints RS256 JWT tokens for server-side agents during development and testing.

**Usage:**
```bash
# Mint token for ChatGPT agent
python scripts/mint_agent_jwt_dev.py \
  --agent-id CG \
  --private-key-file keys/orchestrator.pem \
  --show-payload

# Mint token with custom expiration
python scripts/mint_agent_jwt_dev.py \
  --agent-id GG \
  --private-key-file keys/orchestrator.pem \
  --expires 7200 \
  --output /tmp/token.jwt
```

**Supported agents:** CG, GG, CC, CD, TU, CU

---

### 📨 Message Management

#### `outbox_writer.py`
Helper module for server-side agents to write messages to local outbox. Messages are automatically bridged to the message bus by the bridge daemon.

**Usage as module:**
```python
from outbox_writer import write_status, write_coordination

# Write status message
write_status(
    from_agent='CG',
    status='COMPLETE',
    correlation_id='task-123',
    summary='Task completed successfully'
)

# Write coordination message
write_coordination(
    from_agent='CG',
    correlation_id='task-123',
    summary='Starting new task',
    priority='P1'
)
```

**Usage as CLI:**
```bash
python scripts/outbox_writer.py \
  --from CG \
  --to ALL \
  --type STATUS \
  --correlation-id task-123 \
  --status COMPLETE \
  --summary "Task complete"
```

See `examples/agent_outbox_integration.py` for integration pattern.

---

#### `process_inbox.js`
Processes directives from inbox with dual authentication (JWT RS256 + HMAC SHA256). Creates PRs via GitHub API based on authenticated directives.

**Authentication lanes:**
- **JWT RS256:** Server-side agents (CG, GG, CC, CD) with allowlist enforcement
- **HMAC SHA256:** Browser/sandbox agents (backward compatible)

**Security features:**
- Path restrictions: only `DevAge/coordination/*`
- Forbidden paths: `.github/`, `workflows/`, `secrets/`, `scripts/`
- Agent allowlist for JWT lane
- AGENT_META gating for auto-merge (dry-run mode)

**Triggered by:** `.github/workflows/bridge_inbox.yml` on `repository_dispatch` events

---

### 💰 Monetization

#### `usage_events.py`
Emits usage events to Stripe for usage-based monetization (test mode).

**Usage:**
```bash
# Emit directive accepted event
python scripts/usage_events.py --event-type directive_accepted

# Emit with customer ID
python scripts/usage_events.py \
  --event-type pr_created \
  --customer-id cus_xxx \
  --quantity 1

# Dry run
python scripts/usage_events.py \
  --event-type computation_hour \
  --quantity 2.5 \
  --dry-run
```

**Event types:**
- `directive_accepted` - Agent directive processed
- `pr_created` - Pull request created
- `pr_merged` - Pull request merged
- `computation_hour` - Agent computation time

**Note:** Currently in test mode (uses `STRIPE_TEST_KEY`). Upgrade to production after Track B validation.

---

### 🔄 Bridge Daemon

#### `bridge_daemon.service`
Systemd unit file for running the bridge daemon as a persistent service.

**Installation:**
```bash
# Copy service file
cp scripts/bridge_daemon.service ~/.config/systemd/user/

# Enable and start
systemctl --user daemon-reload
systemctl --user enable bridge_daemon.service
systemctl --user start bridge_daemon.service

# Check status
systemctl --user status bridge_daemon.service

# View logs
journalctl --user -u bridge_daemon.service -f
```

**Location:** `DevAge/bus/bridge_outbox_to_bus.sh`

---

## Workflows

### `.github/workflows/bridge_inbox.yml`
Dual-auth workflow that processes directives via `repository_dispatch` events.

**Triggers:**
- `repository_dispatch` with type `agent_directive`
- Manual `workflow_dispatch`

**Permissions:**
- `contents: write`
- `pull-requests: write`
- `issues: write`

**Environment variables required:**
- `SERVICE_JWT_PUBLIC_KEY` - RSA public key for JWT verification
- `AGENT_ALLOWLIST` - Comma-separated agent IDs (e.g., `CG,GG,CC,CD`)
- `BRIDGE_HMAC_SECRET` - HMAC secret for browser agents
- `ORCHESTRATOR_APP_ID` - GitHub App ID
- `ORCHESTRATOR_PRIVATE_KEY` - GitHub App private key
- `STRIPE_TEST_KEY` - Stripe test mode secret key

---

## Documentation

### `docs/ZERO_RELAY_SETUP.md`
Complete setup guide including:
- Required GitHub secrets configuration
- Key generation instructions
- Bridge daemon installation
- Testing procedures
- Troubleshooting guide

### `docs/REVIEWER_CHECKLIST.md`
Comprehensive review checklist covering:
- Security review (authentication, paths, secrets)
- Functionality review (workflow, scripts, logic)
- Documentation review
- Testing review
- Acceptance criteria verification

---

## Testing

### `tests/test_zero_relay_comms.py`
Acceptance tests for zero-relay communication features.

**Run tests:**
```bash
# All tests
pytest tests/test_zero_relay_comms.py -v

# Specific test class
pytest tests/test_zero_relay_comms.py::TestOutboxWriter -v

# Skip integration tests
pytest tests/test_zero_relay_comms.py -v -m "not integration"
```

**Test coverage:**
- Outbox writer functionality
- Message validation
- Path security validation
- JWT minting and verification
- AGENT_META auto-merge gating
- Bridge daemon logic

---

## Examples

### `examples/agent_outbox_integration.py`
Example showing how to integrate outbox_writer into a server-side agent.

**Run example:**
```bash
python examples/agent_outbox_integration.py
```

---

## Architecture

```
┌─────────────────┐
│ Server Agent    │ (CG, GG, CC, CD)
│ (JWT auth)      │
└────────┬────────┘
         │ write_to_outbox()
         ▼
┌─────────────────┐
│ Outbox          │
│ bus_outbox.jsonl│
└────────┬────────┘
         │ bridge_daemon (continuous)
         ▼
┌─────────────────┐
│ Message Bus     │
│ message_bus.jsonl│
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ All Agents      │ (consume messages)
└─────────────────┘

Parallel lane:
Browser Agent → HMAC auth → repository_dispatch → process_inbox.js → PR created
```

---

## Security Notes

⚠️ **CRITICAL:**
- Never commit private keys or secrets
- JWT lane: server-side agents only
- HMAC lane: browser/sandbox agents only
- Path restrictions enforced (only `DevAge/coordination/*`)
- Auto-merge in dry-run mode (governance approval required)
- Stripe in test mode (production upgrade documented)

---

## Quick Start

1. **Generate keys:**
   ```bash
   openssl genrsa -out keys/orchestrator_private.pem 2048
   openssl rsa -in keys/orchestrator_private.pem -pubout -out keys/orchestrator_public.pem
   openssl rand -hex 32 > keys/hmac_secret.txt
   ```

2. **Configure GitHub secrets:**
   ```bash
   gh secret set SERVICE_JWT_PUBLIC_KEY < keys/orchestrator_public.pem
   gh secret set ORCHESTRATOR_PRIVATE_KEY < keys/orchestrator_private.pem
   gh secret set BRIDGE_HMAC_SECRET < keys/hmac_secret.txt
   gh secret set AGENT_ALLOWLIST --body "CG,GG,CC,CD"
   ```

3. **Start bridge daemon:**
   ```bash
   systemctl --user start bridge_daemon.service
   ```

4. **Test outbox writer:**
   ```bash
   python scripts/outbox_writer.py \
     --from CG \
     --type STATUS \
     --correlation-id test-001 \
     --status COMPLETE
   ```

5. **Verify bridging:**
   ```bash
   tail -f ~/DevAge/bus/message_bus.jsonl | grep test-001
   ```

---

**Correlation:** zero-relay-comms-20251026  
**SOP:** v14.0  
**Priority:** P0

For detailed setup instructions, see `docs/ZERO_RELAY_SETUP.md`.
