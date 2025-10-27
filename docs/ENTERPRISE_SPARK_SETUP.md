# Enterprise Spark Setup Guide

## Overview

This document describes how to integrate GitHub Spark with the AiCan repository using a separate enterprise organization (`enterprises/aican`) while preserving the existing GitHub Education Pack benefits.

## Architecture Principles

### Separation of Concerns

- **Personal Account (teano-uTTu-9788):** Retains GitHub Education Pack benefits
- **Enterprise Org (aican):** Dedicated org for Copilot/Spark seats and enterprise features
- **This Repository:** Configured to accept delegated work from Spark via signed dispatch requests

### Security Model

- HMAC-SHA256 signature verification for all inbound orchestrator requests
- Minimal workflow permissions (read-only by default)
- DevLab sandbox policy: Spark agents only operate on `devlab/*` or `spark/*` branches
- No direct write access to protected branches

## Organization Admin Setup

### Step 1: Enable Copilot/Spark Seats

1. Navigate to **enterprises/aican** organization settings
2. Go to **Copilot** → **Access management**
3. Enable Copilot for required members/teams
4. Ensure Spark feature flag is enabled (contact GitHub support if needed)

### Step 2: Install GitHub App Integration

If using the convert-pr workflow pattern:

1. Create or install GitHub App with permissions:
   - **Contents:** Read & Write (for branch/PR operations)
   - **Pull Requests:** Read & Write
   - **Actions:** Read (for workflow status)
2. Generate App private key and store securely
3. Note the App ID and Installation ID

### Step 3: Configure Repository Secrets

Required secrets for this repository:

| Secret Name | Purpose | Example Value |
|-------------|---------|---------------|
| `RELAY_HMAC_SECRET` | Verify signed requests from orchestrator | `base64-encoded-32-byte-key` |

Optional secrets (for convert-pr workflow):

| Secret Name | Purpose |
|-------------|---------|
| `SPARK_APP_ID` | GitHub App ID for Spark operations |
| `SPARK_APP_PRIVATE_KEY` | PEM-encoded private key |
| `SPARK_INSTALLATION_ID` | Installation ID for this repo |

### Generating RELAY_HMAC_SECRET

```bash
# Generate a secure 32-byte key
openssl rand -base64 32

# Add to repository secrets:
# Settings → Secrets and variables → Actions → New repository secret
# Name: RELAY_HMAC_SECRET
# Value: <paste generated key>
```

## DevLab Sandbox Policy

### Branch Naming Convention

Spark agents are restricted to operating on branches matching these patterns:

- `devlab/*` - General development sandbox branches
- `spark/*` - Spark-specific feature branches

### Protection Rules

1. Protected branches (main, production) are **never** modified by Spark agents
2. All Spark-generated PRs target sandbox branches first
3. Human review required before merging sandbox → main

## Dispatching Signed Orchestrator Requests

### Request Structure

The `spark-delegate.yml` workflow listens for `repository_dispatch` events with type `delegate-spark`.

#### Payload Schema

```json
{
  "task_type": "code_refactor",
  "target_branch": "spark/feature-xyz",
  "correlation_id": "uuid-v4",
  "origin": "orchestrator-service",
  "requester": "user@example.com",
  "instructions": "Refactor user authentication module",
  "signature": "base64-encoded-hmac-sha256"
}
```

### Signature Calculation

The signature is calculated over the **canonical JSON** (without the `signature` field):

```python
import hmac
import hashlib
import json
import base64

def sign_payload(payload_dict, secret_key):
    # Remove signature field if present
    canonical = {k: v for k, v in payload_dict.items() if k != 'signature'}
    
    # Sort keys for canonical form
    canonical_json = json.dumps(canonical, sort_keys=True, separators=(',', ':'))
    
    # Calculate HMAC-SHA256
    signature = hmac.new(
        secret_key.encode('utf-8'),
        canonical_json.encode('utf-8'),
        hashlib.sha256
    ).digest()
    
    # Base64 encode
    return base64.b64encode(signature).decode('utf-8')
```

### Example: Dispatch via GitHub CLI

```bash
# Set your HMAC secret (same value as in repo secrets)
export RELAY_HMAC_SECRET="your-base64-secret-here"

# Create payload (without signature)
PAYLOAD=$(cat <<EOF
{
  "task_type": "code_refactor",
  "target_branch": "spark/refactor-api",
  "correlation_id": "$(uuidgen)",
  "origin": "local-orchestrator",
  "requester": "admin@aican.dev",
  "instructions": "Refactor API endpoints for better error handling"
}
EOF
)

# Calculate signature (Python one-liner)
SIGNATURE=$(python3 -c "
import hmac, hashlib, json, base64, os
payload = json.loads('''$PAYLOAD''')
canonical = json.dumps(payload, sort_keys=True, separators=(',', ':'))
sig = hmac.new(os.environ['RELAY_HMAC_SECRET'].encode(), canonical.encode(), hashlib.sha256)
print(base64.b64encode(sig.digest()).decode())
")

# Add signature to payload
SIGNED_PAYLOAD=$(echo "$PAYLOAD" | jq --arg sig "$SIGNATURE" '. + {signature: $sig}')

# Dispatch to GitHub
gh api repos/teano-uTTu-9788/AiCan_2.0/dispatches \
  --method POST \
  --field event_type='delegate-spark' \
  --raw-field client_payload="$SIGNED_PAYLOAD"

echo "✅ Dispatched signed request with correlation_id: $(echo $PAYLOAD | jq -r .correlation_id)"
```

### Verification Flow

1. Workflow receives `repository_dispatch` event
2. Extracts `client_payload`
3. Removes `signature` field, canonicalizes remaining JSON
4. Calculates HMAC-SHA256 using `secrets.RELAY_HMAC_SECRET`
5. Compares calculated signature with provided signature (constant-time comparison)
6. If valid: logs provenance and echoes JSON result
7. If invalid: fails workflow with error message

## Integration Testing

### Post-Merge Checklist

After this PR is merged and secrets are configured:

1. **Verify Secret Configuration**
   ```bash
   # Check that RELAY_HMAC_SECRET is set (will show as masked)
   gh api repos/teano-uTTu-9788/AiCan_2.0/actions/secrets
   ```

2. **Test Signature Verification**
   - Use example dispatch command above with a test payload
   - Verify workflow runs successfully
   - Check workflow logs for "✅ Signature verified" message

3. **Mark Dependent PRs Ready**
   - PR #173: [Description]
   - PR #175: [Description]
   - PR #177: [Description]
   - Merge in sequential order after approval

4. **End-to-End Spark Delegation Test**
   - Dispatch a real code_refactor task
   - Verify Spark agent receives task via orchestrator
   - Confirm branch creation and PR generation
   - Review and merge Spark-generated PR

## Troubleshooting

### Signature Verification Fails

**Symptom:** Workflow fails with "Invalid signature" error

**Resolution:**
1. Verify `RELAY_HMAC_SECRET` matches between orchestrator and repo
2. Ensure canonical JSON is sorted (keys alphabetically)
3. Check that signature field is excluded from HMAC calculation
4. Verify base64 encoding (no extra whitespace/newlines)

### Workflow Not Triggering

**Symptom:** `gh api` call succeeds but no workflow run appears

**Resolution:**
1. Verify event_type is exactly `delegate-spark`
2. Check workflow file is in `.github/workflows/` (repository root, not subdir)
3. Ensure workflow is on default branch (main)
4. Review Actions permissions in repo settings

### Spark Agent Not Authorized

**Symptom:** Task delegated but Spark returns permission error

**Resolution:**
1. Verify GitHub App is installed on `enterprises/aican` org
2. Check App has required permissions (Contents: Write, Pull Requests: Write)
3. Confirm target branch matches `devlab/*` or `spark/*` pattern
4. Verify user has Spark seat assigned in enterprise org

## References

- [GitHub Spark Documentation](https://github.com/features/spark)
- [GitHub Actions Security Best Practices](https://docs.github.com/en/actions/security-guides/security-hardening-for-github-actions)
- [Repository Dispatch API](https://docs.github.com/en/rest/repos/repos#create-a-repository-dispatch-event)
- [AiDP SOP v13](/DevAge/SOP_v13.md)

## Support

For issues related to:
- **Spark integration:** Contact GitHub Spark support
- **Enterprise org setup:** Contact enterprises/aican org admins
- **This workflow:** Open issue in teano-uTTu-9788/AiCan_2.0
