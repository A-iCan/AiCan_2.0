# GitHub App and Trusted Bridge Integration Guide

**Version:** 1.0 (SOP v22 Compatible)  
**Effective:** 2025-10-27  
**Purpose:** Configure GitHub App and Dual-Lane Trusted Bridge for secure agent-to-GitHub communication

---

## Overview

SOP v22 requires **GitHub App** for programmatic PR/workflow management and **Trusted Bridge (Dual-Lane)** for cryptographically verified agent communication. This guide covers:

1. GitHub App setup and secrets
2. Dual-Lane Trusted Bridge (HMAC + JWT)
3. Smoke testing
4. Troubleshooting

---

## §1. GitHub App (Orchestrator App)

### 1.1 Purpose

The GitHub App enables:
- Programmatic PR creation/updates with AGENT_META
- Workflow dispatch via `repository_dispatch`
- Status checks (conformance, H0M gates)
- Commit status updates

### 1.2 Required Secrets

**Secret 1: GITHUB_APP_PRIVATE_KEY**

- **Format:** PEM (RSA private key)
- **Source:** GitHub App settings → Generate private key
- **Storage:** Repository Secrets (Settings → Secrets → Actions)
- **Security:** NEVER commit to code, rotate every 90 days

**How to obtain:**
1. Go to GitHub App settings: https://github.com/settings/apps/YOUR_APP
2. Scroll to "Private keys" → Click "Generate a private key"
3. Download PEM file (e.g., `your-app.2025-10-27.private-key.pem`)
4. Copy entire file contents (including `-----BEGIN RSA PRIVATE KEY-----` and `-----END RSA PRIVATE KEY-----`)
5. Add to repository secrets as `GITHUB_APP_PRIVATE_KEY`

**Secret 2: GITHUB_APP_ID**

- **Format:** Numeric (e.g., `123456`)
- **Source:** GitHub App settings → About → App ID
- **Storage:** Repository Secrets

**Secret 3: GITHUB_INSTALLATION_ID**

- **Format:** Numeric (e.g., `78901234`)
- **Source:** GitHub App installations → Your repo → Installation ID (in URL)
- **Storage:** Repository Secrets

**Example URL:** `https://github.com/settings/installations/78901234`

### 1.3 Adding Secrets to Repository

```bash
# Using GitHub CLI (recommended)
gh secret set GITHUB_APP_PRIVATE_KEY < your-app.2025-10-27.private-key.pem
gh secret set GITHUB_APP_ID --body "123456"
gh secret set GITHUB_INSTALLATION_ID --body "78901234"

# Or via UI: Settings → Secrets → Actions → New repository secret
```

### 1.4 Security Best Practices

- ✅ Use fine-grained permissions (PRs, workflows, contents: write)
- ✅ Rotate private key every 90 days
- ✅ Never log private key in workflows
- ✅ Use `${{ secrets.GITHUB_APP_PRIVATE_KEY }}` in workflows only
- ❌ Never commit PEM files to repository
- ❌ Never share private key via chat/email

---

## §2. Trusted Bridge: Dual-Lane Secure Relay (SOP v17.3.1)

### 2.1 Purpose

Dual-Lane provides cryptographic verification for agent-to-GitHub communication:

- **Lane 1 (HMAC):** Sandbox/browser agents (CU, CC) relay user commands
- **Lane 2 (JWT):** Server agents (Orchestrator, backend) automated dispatch

### 2.2 Lane 1: HMAC (Sandbox/Browser Agents)

**Secret: RELAY_HMAC_SECRET**

- **Format:** Base64 string, minimum 32 characters
- **Purpose:** Symmetric HMAC-SHA256 signature for `repository_dispatch` payloads
- **Used by:** CU, CC when relaying user commands

**Generate secret:**

```bash
# Option 1: OpenSSL
openssl rand -base64 32

# Option 2: Python
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# Example output: "Qx7vZ3kJ9mL2pN4rT8wY1bC5dF6gH0iA3jK7nM9oP2sU5vX8yZ"
```

**Add to repository secrets:**

```bash
gh secret set RELAY_HMAC_SECRET --body "Qx7vZ3kJ9mL2pN4rT8wY1bC5dF6gH0iA3jK7nM9oP2sU5vX8yZ"
```

**Usage by agents (CU/CC):**

```bash
export RELAY_HMAC_SECRET="$(gh secret list | grep RELAY_HMAC_SECRET | awk '{print $2}')"

# Generate signed payload
PAYLOAD_JSON='{"action":"test","origin":"CU","requester":"CU","correlation_id":"test-001","timestamp":"2025-10-27T00:00:00Z"}'

# Sign and add signature
SIGNED_PAYLOAD=$(python3 DevAge/scripts/generate_hmac_signature.py --add-signature "$PAYLOAD_JSON")

# Dispatch
gh api repos/teano-uTTu-9788/AiCan_2.0/dispatches \
  -f event_type=coordination-loop \
  -F client_payload="$SIGNED_PAYLOAD"
```

**Verification (in workflow):**

See `.github/workflows/coordination-dispatch.yml` (if exists) or [HMAC Verification Guide](../DevAge/docs/HMAC_VERIFICATION_GUIDE.md)

### 2.3 Lane 2: JWT RS256 (Server Agents)

**Secret: SERVICE_JWT_PUBLIC_KEY**

- **Format:** PEM (RSA public key)
- **Purpose:** Verify RS256 JWT signatures from Orchestrator/backend
- **Used by:** GitHub Actions workflows to verify automated dispatches

**Generate key pair (if not using GitHub App key):**

```bash
# Generate private key (keep secure, never commit)
openssl genrsa -out service_jwt_private.pem 2048

# Extract public key (add to secrets)
openssl rsa -in service_jwt_private.pem -pubout -out service_jwt_public.pem

# Add public key to repository secrets
gh secret set SERVICE_JWT_PUBLIC_KEY < service_jwt_public.pem
```

**Alternative:** Use GitHub App private key for JWT signing (same key, different usage).

**Usage by Orchestrator (server-side):**

```python
import jwt
import datetime

# Load private key
with open('service_jwt_private.pem', 'r') as f:
    private_key = f.read()

# Create JWT
payload = {
    "action": "merge_sequence",
    "correlation_id": "orch-merge-001",
    "requester": "Orchestrator",
    "origin": "orchestrator",
    "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
    "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=5),
    "aud": "github-actions"
}

token = jwt.encode(payload, private_key, algorithm="RS256")

# Dispatch with JWT
import requests
requests.post(
    "https://api.github.com/repos/teano-uTTu-9788/AiCan_2.0/dispatches",
    headers={"Authorization": f"Bearer {github_token}"},
    json={
        "event_type": "coordination-loop",
        "client_payload": {
            **payload,
            "signature": token
        }
    }
)
```

**Verification (in workflow):**

```yaml
- name: Verify JWT Signature
  env:
    SERVICE_JWT_PUBLIC_KEY: ${{ secrets.SERVICE_JWT_PUBLIC_KEY }}
  run: |
    echo "$SERVICE_JWT_PUBLIC_KEY" > public_key.pem
    python3 scripts/verify_jwt.py "${{ github.event.client_payload.signature }}" public_key.pem
```

### 2.4 Schema Validation

All `repository_dispatch` payloads MUST include:

```json
{
  "action": "string",
  "correlation_id": "string",
  "requester": "string",
  "origin": "user_relay|user_ui|CU|CC|orchestrator|trusted_dispatcher",
  "timestamp": "ISO8601",
  "signature": "HMAC_base64 or JWT_token"
}
```

**Policy Enforcement:**

| Origin | High-Risk Action* | Policy |
|--------|------------------|--------|
| `user_relay` | Yes | ✋ Requires human approval |
| `user_relay` | No | ✅ Proceed (logged) |
| `orchestrator` | Any | ✅ Proceed (if JWT valid) |
| Missing/Invalid | Any | ❌ REJECT |

*High-risk actions: `merge`, `merge_sequence`, `deploy_prod`, `first_customer`

### 2.5 Replay Prevention

**Mechanism:** Correlation ID + Timestamp uniqueness check

**Workflow logic:**

```yaml
- name: Check Replay
  run: |
    # Check if correlation_id exists in provenance log
    if grep -q "${{ github.event.client_payload.correlation_id }}" provenance.log; then
      echo "ERROR: Replay detected"
      exit 1
    fi
    
    # Check timestamp freshness (< 5 minutes old)
    timestamp="${{ github.event.client_payload.timestamp }}"
    now=$(date -u +%s)
    event_time=$(date -d "$timestamp" +%s)
    age=$((now - event_time))
    
    if [ $age -gt 300 ]; then
      echo "ERROR: Timestamp too old ($age seconds)"
      exit 1
    fi
```

### 2.6 Audit Logging

All verified dispatches log to `provenance.json`:

```json
{
  "action": "merge_sequence",
  "origin": "orchestrator",
  "requester": "Orchestrator",
  "correlation_id": "orch-merge-001",
  "verification_status": "verified",
  "verification_method": "jwt_rs256",
  "timestamp": "2025-10-27T12:00:00Z",
  "workflow_run_id": "12345",
  "workflow_run_number": "42"
}
```

**Retention:** Uploaded as workflow artifact, retained for 90 days.

---

## §3. Smoke Testing

### 3.1 Test GitHub App Authentication

**Script:** `scripts/test_github_app.py`

```python
import jwt
import time
import requests
import os

# Load secrets
app_id = os.environ['GITHUB_APP_ID']
private_key = os.environ['GITHUB_APP_PRIVATE_KEY']
installation_id = os.environ['GITHUB_INSTALLATION_ID']

# Generate JWT
payload = {
    'iat': int(time.time()),
    'exp': int(time.time()) + 600,
    'iss': app_id
}
token = jwt.encode(payload, private_key, algorithm='RS256')

# Get installation token
resp = requests.post(
    f'https://api.github.com/app/installations/{installation_id}/access_tokens',
    headers={'Authorization': f'Bearer {token}'}
)

if resp.status_code == 201:
    print("✅ GitHub App authentication successful")
    print(f"Installation token: {resp.json()['token'][:20]}...")
else:
    print(f"❌ GitHub App authentication failed: {resp.status_code}")
    print(resp.text)
```

**Run:**

```bash
export GITHUB_APP_ID=$(gh secret list | grep GITHUB_APP_ID | awk '{print $2}')
export GITHUB_APP_PRIVATE_KEY=$(gh secret list | grep GITHUB_APP_PRIVATE_KEY | awk '{print $2}')
export GITHUB_INSTALLATION_ID=$(gh secret list | grep GITHUB_INSTALLATION_ID | awk '{print $2}')

python3 scripts/test_github_app.py
```

**Expected output:**
```
✅ GitHub App authentication successful
Installation token: ghs_1234567890abcdef...
```

### 3.2 Test HMAC Signing and Verification

**Script:** `scripts/test_hmac.sh`

```bash
#!/bin/bash
set -e

export RELAY_HMAC_SECRET="test-secret-for-smoke-test-only"

# Generate test payload
PAYLOAD='{"action":"smoke_test","origin":"CU","requester":"CU","correlation_id":"smoke-001","timestamp":"2025-10-27T00:00:00Z"}'

# Sign payload
SIGNED=$(python3 DevAge/scripts/generate_hmac_signature.py --add-signature "$PAYLOAD")

# Extract signature
SIGNATURE=$(echo "$SIGNED" | jq -r '.signature')

# Verify signature
echo "Payload: $PAYLOAD"
echo "Signature: $SIGNATURE"

# Re-compute signature
EXPECTED=$(echo -n "$PAYLOAD" | jq -c -S 'del(.signature)' | openssl dgst -sha256 -hmac "$RELAY_HMAC_SECRET" -binary | base64)

if [ "$SIGNATURE" == "$EXPECTED" ]; then
    echo "✅ HMAC verification successful"
else
    echo "❌ HMAC verification failed"
    echo "Expected: $EXPECTED"
    echo "Got: $SIGNATURE"
    exit 1
fi
```

**Run:**

```bash
bash scripts/test_hmac.sh
```

**Expected output:**
```
Payload: {"action":"smoke_test",...}
Signature: Qx7vZ3kJ9mL2pN4rT8wY1bC5dF6gH0iA3jK7nM9oP2sU5vX8yZ==
✅ HMAC verification successful
```

### 3.3 Test Repository Dispatch (End-to-End)

**Prerequisites:**
- `RELAY_HMAC_SECRET` configured
- Workflow listening for `coordination-loop` event

**Test:**

```bash
export RELAY_HMAC_SECRET="$(gh secret list | grep RELAY_HMAC_SECRET | awk '{print $2}')"

# Create signed payload
PAYLOAD=$(cat <<EOF
{
  "action": "smoke_test",
  "correlation_id": "smoke-$(date +%s)",
  "requester": "test-runner",
  "origin": "user_relay",
  "relay": "test-script",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF
)

SIGNED=$(python3 DevAge/scripts/generate_hmac_signature.py --add-signature "$PAYLOAD")

# Dispatch
gh api repos/teano-uTTu-9788/AiCan_2.0/dispatches \
  -f event_type=coordination-loop \
  -F client_payload="$SIGNED"

echo "✅ Dispatch sent, check workflow runs:"
echo "https://github.com/teano-uTTu-9788/AiCan_2.0/actions"
```

**Expected artifacts:**
- Workflow run triggered
- `provenance.json` artifact uploaded
- Signature verification passed in logs

---

## §4. Troubleshooting

### 4.1 GitHub App Authentication Fails

**Symptom:** `401 Unauthorized` when generating installation token

**Causes:**
1. Incorrect `GITHUB_APP_ID`
2. Invalid `GITHUB_APP_PRIVATE_KEY` (wrong format, expired)
3. App not installed on repository
4. Insufficient app permissions

**Fix:**
```bash
# Verify app ID
gh api /app | jq '.id'

# Verify installation
gh api /app/installations | jq '.[] | select(.account.login=="teano-uTTu-9788")'

# Regenerate private key if needed
# (GitHub App settings → Generate new private key)
```

### 4.2 HMAC Signature Mismatch

**Symptom:** `❌ VERIFICATION FAILED: Signature mismatch` in workflow logs

**Causes:**
1. Secret mismatch (sender vs. receiver)
2. Payload modified after signing
3. JSON canonicalization difference

**Fix:**
```bash
# Verify secret (should be >32 chars)
gh secret list | grep RELAY_HMAC_SECRET

# Test with known payload
python3 DevAge/scripts/generate_hmac_signature.py '{"action":"test"}'

# Check canonical JSON
echo '{"b":"2","a":"1"}' | jq -c -S .
# Expected: {"a":"1","b":"2"}
```

### 4.3 JWT Verification Fails

**Symptom:** `Invalid signature` when verifying JWT

**Causes:**
1. Public key mismatch (wrong key in secrets)
2. JWT expired (`exp` claim)
3. Algorithm mismatch (RS256 required)

**Fix:**
```bash
# Extract public key from GitHub App private key
openssl rsa -in github_app_private.pem -pubout

# Verify JWT locally
python3 -c "
import jwt
import sys
token = sys.argv[1]
public_key = open('public_key.pem').read()
decoded = jwt.decode(token, public_key, algorithms=['RS256'], audience='github-actions')
print(decoded)
" "$JWT_TOKEN"
```

### 4.4 Provenance Log Missing

**Symptom:** No `provenance.json` artifact after workflow run

**Causes:**
1. Workflow did not complete successfully
2. Artifact upload step failed
3. Retention period expired

**Fix:**
```yaml
# Add error handling
- name: Upload Provenance
  if: always()  # Upload even on failure
  uses: actions/upload-artifact@v3
  with:
    name: provenance
    path: provenance.json
    retention-days: 90
```

---

## §5. Migration Checklist

### Repository Setup

- [ ] Create GitHub App at https://github.com/settings/apps/new
  - [ ] Set permissions: PRs (write), Workflows (write), Contents (write)
  - [ ] Generate private key
- [ ] Install app on repository
- [ ] Add secrets:
  - [ ] `GITHUB_APP_PRIVATE_KEY`
  - [ ] `GITHUB_APP_ID`
  - [ ] `GITHUB_INSTALLATION_ID`
  - [ ] `RELAY_HMAC_SECRET` (generate new, ≥32 chars)
  - [ ] `SERVICE_JWT_PUBLIC_KEY` (if using JWT lane)
- [ ] Run smoke tests:
  - [ ] GitHub App authentication
  - [ ] HMAC signing/verification
  - [ ] End-to-end repository dispatch

### Agent Updates

- [ ] CU: Update to use HMAC signing for dispatches
- [ ] CC: Update to use HMAC signing for dispatches
- [ ] Orchestrator: Implement JWT signing (if using Lane 2)
- [ ] All agents: Include `origin` field in all payloads

### Workflow Updates

- [ ] Create/update `coordination-dispatch.yml` to verify signatures
- [ ] Enable provenance logging
- [ ] Configure approval workflow for high-risk actions
- [ ] Test with `origin: user_relay` (should require approval)

---

## §6. References

- **SOP v22:** [Unified AgentOps Protocol](./SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md)
- **SOP v17.3.1:** [HMAC Verification Guide](../DevAge/docs/HMAC_VERIFICATION_GUIDE.md)
- **GitHub App Docs:** https://docs.github.com/en/apps
- **JWT Standard:** https://jwt.io/

---

**Maintained by:** AiCan DSM Governance Team  
**Last Updated:** 2025-10-27  
**Status:** Active
