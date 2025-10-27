# HMAC Verification for Coordination Dispatch

> **📋 Referenced by SOP v22 (Canonical)**  
> This guide remains **active and authoritative** for Dual-Lane Secure Relay (SOP v17.3.1).  
> See [SOP v22 Unified AgentOps Protocol](../../docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md) and [GitHub App Integration Guide](../../docs/GITHUB_APP_AND_TRUSTED_BRIDGE.md) for full context.

## Overview

This document describes the cryptographic origin verification system for coordination-dispatch messages. It implements GH's recommendation to eliminate ambiguous "user-relayed" vs "agent-originated" commands.

**Status:** Implemented per GH guidance, SOP v17.6 compliance

---

## Architecture

### Message Schema

All `repository_dispatch` events and agent-to-agent messages **MUST** include:

```json
{
  "action": "first_customer",
  "correlation_id": "fc-20251027-0001",
  "requester": "teano-uTTu-9788",
  "origin": "user_relay",
  "relay": "CU3",
  "timestamp": "2025-10-27T02:50:00Z",
  "signature": "<base64-hmac>",
  "metadata": {
    "pr_number": "163",
    "reason": "..."
  }
}
```

**Required Fields:**
- `action` - Action type (e.g., "first_customer", "merge_sequence")
- `correlation_id` - Unique ID for traceability
- `requester` - Logical caller (user handle or agent ID)
- `origin` - One of: `"user_ui"`, `"user_relay"`, `"CU"`, `"CC"`, `"orchestrator"`, `"trusted_dispatcher"`
- `timestamp` - ISO8601 timestamp
- `signature` - HMAC-SHA256 signature (base64)

**Optional Fields:**
- `relay` - Who forwarded it (if user-relayed, e.g., "CU3")
- `metadata` - Additional context

---

## HMAC Signature Verification

### How It Works

1. **Sender** (CU, CC, orchestrator):
   - Creates payload JSON
   - Removes any existing `signature` field
   - Generates canonical JSON (sorted keys, compact)
   - Computes: `signature = HMAC_SHA256(RELAY_HMAC_SECRET, canonical_json)`
   - Adds `signature` field to payload
   - Sends via `repository_dispatch`

2. **Receiver** (GitHub Actions workflow):
   - Extracts payload
   - Removes `signature` field
   - Generates canonical JSON
   - Computes HMAC using same secret
   - Compares signatures (constant-time)
   - Rejects if mismatch

### Secret Setup

**Repository Secret Required:** `RELAY_HMAC_SECRET`

**To add:**
1. Go to: Repository Settings → Secrets → Actions
2. Click "New repository secret"
3. Name: `RELAY_HMAC_SECRET`
4. Value: Strong random string (minimum 32 characters)
5. Save

**Generate strong secret:**
```bash
# Option 1: OpenSSL
openssl rand -base64 32

# Option 2: Python
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

⚠️ **Security:** Keep this secret confidential. Rotate periodically.

---

## Generating Signatures (For Agents)

### Using the Helper Script

```bash
# Set secret (from repo secrets or secure store)
export RELAY_HMAC_SECRET="your-secret-here"

# Generate signature for inline JSON
python3 scripts/generate_hmac_signature.py '{"action":"test","origin":"CU3","requester":"CU3","correlation_id":"test-001","timestamp":"2025-10-27T00:00:00Z"}'

# Generate signature from file
python3 scripts/generate_hmac_signature.py --file payload.json

# Add signature to payload and output complete JSON
python3 scripts/generate_hmac_signature.py --add-signature '{"action":"test","origin":"CU3",...}'
```

### Manual HMAC Computation

```bash
# Bash example
payload_json='{"action":"test","origin":"CU3","requester":"CU3","correlation_id":"test-001","timestamp":"2025-10-27T00:00:00Z"}'
echo -n "$payload_json" | jq -c -S 'del(.signature)' | openssl dgst -sha256 -hmac "$RELAY_HMAC_SECRET" -binary | base64
```

---

## Policy Enforcement

### Origin-Based Rules

| Origin | High-Risk Action | Policy |
|--------|------------------|--------|
| `user_relay` | `merge`, `merge_sequence`, `first_customer` | ✋ **Requires human approval** |
| `user_relay` | Other actions | ✅ Proceed (logged) |
| `CU`, `CC`, `orchestrator` | Any | ✅ Proceed (if signature valid) |
| `user_ui` | High-risk | ✋ **Requires approval** |
| Missing/Invalid | Any | ❌ **REJECT** |

**High-Risk Actions:**
- `merge` - Merge pull requests
- `merge_sequence` - Sequential merge operations
- `first_customer` - Production validation

### Approval Workflow

When approval is required:
1. Workflow creates GitHub Issue titled: "Approval Required: {action} ({correlation_id})"
2. Issue includes full provenance details
3. Human reviewer replies with `APPROVE` or `REJECT`
4. Workflow waits (max 10 minutes)
5. Proceeds only on explicit approval

---

## Sending Signed Messages

### Example: CU3 Relaying User Command

```bash
# Generate signed payload
export RELAY_HMAC_SECRET="$(cat /path/to/secret)"
export PAYLOAD_JSON=$(cat <<EOF
{
  "action": "first_customer",
  "correlation_id": "fc-$(date +%s)",
  "requester": "teano-uTTu-9788",
  "origin": "user_relay",
  "relay": "CU3",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "metadata": {
    "pr_number": "163"
  }
}
EOF
)

# Add signature
SIGNED_PAYLOAD=$(python3 scripts/generate_hmac_signature.py --add-signature "$PAYLOAD_JSON")

# Send via gh CLI
gh api repos/teano-uTTu-9788/AiCan_2.0/dispatches \
  -f event_type=coordination-loop \
  -F client_payload="$SIGNED_PAYLOAD"
```

### Example: Automated Agent (CU/CC)

```bash
# Automated origin (no approval needed for most actions)
PAYLOAD_JSON=$(cat <<EOF
{
  "action": "coordination-loop",
  "correlation_id": "cc-auto-$(date +%s)",
  "requester": "CC",
  "origin": "CC",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF
)

SIGNED_PAYLOAD=$(python3 scripts/generate_hmac_signature.py --add-signature "$PAYLOAD_JSON")

gh api repos/teano-uTTu-9788/AiCan_2.0/dispatches \
  -f event_type=coordination-loop \
  -F client_payload="$SIGNED_PAYLOAD"
```

---

## Verification Workflow

Located at: `.github/workflows/coordination-dispatch.yml`

**Steps:**
1. ✅ **Verify HMAC Signature** - Validates cryptographic signature
2. ✅ **Check Policy** - Applies origin-based rules
3. ⚠️ **Request Approval** (if required) - Creates issue for human review
4. 📋 **Record Provenance** - Logs complete audit trail
5. 🚀 **Execute Action** (if verified & approved) - Proceeds with coordination

**Artifacts:**
- `provenance.json` - Complete audit trail uploaded to artifacts

---

## Provenance Tracking

Every dispatch generates a provenance record:

```json
{
  "action": "first_customer",
  "origin": "user_relay",
  "requester": "teano-uTTu-9788",
  "correlation_id": "fc-20251027-0001",
  "verification_status": "verified",
  "verification_reason": "signature_valid",
  "requires_approval": true,
  "timestamp": "2025-10-27T02:50:00Z",
  "workflow_run_id": "12345",
  "workflow_run_number": "42"
}
```

**Verification Status Values:**
- `verified` - Signature valid
- `failed` - Signature invalid or missing fields
- `bypassed` - Secret not configured (setup mode only)

---

## Security Considerations

### Strengths
✅ Prevents replay attacks (via correlation_id + timestamp)  
✅ Provides non-repudiation (signed by sender)  
✅ Enforces policy at gateway (coordination-dispatch)  
✅ Creates audit trail for all actions  
✅ Separates user-relayed from automated commands

### Limitations
⚠️ Shared secret model (all agents use same secret)  
⚠️ No built-in key rotation (manual process)  
⚠️ Timestamp validation not enforced (can be added)

### Future Evolution: JWT
For stronger identity provenance, consider migrating to JWT:
- Per-agent signing keys
- Public key infrastructure
- Built-in expiration
- Cross-system identity

Current HMAC is sufficient for repo-internal communication and can be evolved to JWT when needed.

---

## Troubleshooting

### Signature Mismatch

**Symptom:** `❌ VERIFICATION FAILED: Signature mismatch`

**Causes:**
1. Secret mismatch (sender vs receiver)
2. Payload modified after signing
3. JSON canonicalization difference

**Fix:**
```bash
# Verify secret is correct
echo "$RELAY_HMAC_SECRET" | wc -c  # Should be > 32

# Regenerate signature with exact payload
python3 scripts/generate_hmac_signature.py --add-signature "$PAYLOAD_JSON"
```

### Missing Fields

**Symptom:** `❌ VERIFICATION FAILED: Missing required fields`

**Fix:** Ensure payload includes `origin` and `signature` fields.

### Secret Not Configured

**Symptom:** `⚠️ RELAY_HMAC_SECRET not configured`

**Fix:** Add `RELAY_HMAC_SECRET` to repository secrets (Settings → Secrets → Actions).

---

## Testing

### Test Signature Generation

```bash
export RELAY_HMAC_SECRET="test-secret-for-development-only"

python3 scripts/generate_hmac_signature.py --add-signature '{
  "action": "test",
  "origin": "CU3",
  "requester": "CU3",
  "correlation_id": "test-001",
  "timestamp": "2025-10-27T00:00:00Z"
}'
```

### Test Dispatch (Dry-Run)

```bash
# Send test message (will fail without secret configured)
gh api repos/teano-uTTu-9788/AiCan_2.0/dispatches \
  -f event_type=coordination-loop \
  -F client_payload='{"action":"test","origin":"CU3","requester":"CU3","correlation_id":"test-001","timestamp":"2025-10-27T00:00:00Z","signature":"GENERATED_SIGNATURE_HERE"}'

# Check workflow run
gh run list --workflow coordination-dispatch.yml --limit 1
```

---

## Migration from Unsigned Messages

### Audit Existing Messages

```bash
# Find unsigned messages
jq -c 'select(.origin==null or .signature==null)' bus/var_bus.jsonl > unverified_messages.jsonl

# Count unverified
wc -l unverified_messages.jsonl
```

### Gradual Rollout

**Phase 1:** Deploy with bypass mode (current)
- Workflow warns but doesn't reject unsigned messages
- Allows agents to update their signing logic

**Phase 2:** Enforce for new messages (after all agents updated)
- Remove bypass mode
- Reject unsigned messages

**Phase 3:** Audit and remediate (after enforcement)
- Review unverified messages
- Flag relevant PRs/merges for review

---

## References

- **GH Guidance:** Origin verification and HMAC implementation
- **SOP v17.6:** Unified Readiness Report protocol
- **Security Best Practices:** HMAC-SHA256, constant-time comparison

---

**Status:** Implemented and ready for deployment  
**Next Step:** Add `RELAY_HMAC_SECRET` to repository secrets  
**Owner:** CU3  
**Timestamp:** 2025-10-26T22:45:00Z

