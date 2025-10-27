# Orchestrator Delegate Workflow

## Overview

The orchestrator-delegate workflow provides centralized coordination for production deployments and PR processing. It receives authenticated requests via `repository_dispatch` events and delegates tasks to specialized workflows.

## Setup

### Required Secrets

Add the following secret to your repository:

- **RELAY_HMAC_SECRET**: A secure random key used to verify HMAC signatures on incoming requests.

To generate a secure HMAC secret:

```bash
openssl rand -hex 32
```

Add this to GitHub repository secrets:
1. Navigate to Settings → Secrets and variables → Actions
2. Click "New repository secret"
3. Name: `RELAY_HMAC_SECRET`
4. Value: (paste the generated key)

## Triggering the Orchestrator

Use the GitHub API to send a `repository_dispatch` event:

```bash
# Example: Trigger orchestration
gh api repos/teano-uTTu-9788/AiCan_2.0/dispatches \
  --method POST \
  --field event_type=orchestrate-production \
  --raw-field client_payload='{
    "pr_number": "123",
    "correlation_id": "prod-deploy-20251027-001",
    "urr_path": "DevAge/coordination/UNIFIED_READINESS_REPORT.md",
    "signature": "COMPUTED_HMAC_SHA256_SIGNATURE"
  }'
```

### Computing the HMAC Signature

The signature is computed over the canonical payload (all fields except `signature`):

```bash
# Example using jq and openssl
CANONICAL_PAYLOAD='{"pr_number":"123","correlation_id":"prod-deploy-20251027-001","urr_path":"DevAge/coordination/UNIFIED_READINESS_REPORT.md"}'
SIGNATURE=$(echo -n "$CANONICAL_PAYLOAD" | openssl dgst -sha256 -hmac "$RELAY_HMAC_SECRET" | awk '{print $2}')
echo "Signature: $SIGNATURE"
```

Then include this signature in the full payload.

## Workflow Behavior

The orchestrator performs the following steps:

1. **Signature Verification**: Validates HMAC-SHA256 signature using constant-time comparison
2. **Convert PR** (conditional): If `pr_number` is present, dispatches `convert-pr.yml` workflow
3. **Automation Merge**: Triggers `automation-merge` repository dispatch event
4. **URR Gate**: Dispatches `urr-gate.yml` workflow with the specified URR path
5. **Audit Trail**: Aggregates step results and uploads as workflow artifact

## Response Tracking

Each orchestration step creates a summary JSON file:
- `/tmp/orch_convert_pr.json`
- `/tmp/orch_automation_merge.json`
- `/tmp/orch_urr_gate.json`

These are aggregated into `/tmp/orch_all.json` and uploaded as an artifact for audit purposes.

## Integration with Agents

Update your agent configurations (CU, CC) with:
- **SOP v17.6**: Latest standard operating procedures
- **HMAC Guide**: Signature computation and verification procedures
- **Registry Access**: Reference to `agents/registry.json` for agent coordination

## Referenced Workflows

The orchestrator delegates to:
- `.github/workflows/convert-pr.yml` - PR conversion workflow
- `.github/workflows/urr-gate.yml` - Unified Readiness Report gate
- `automation-merge` repository dispatch - Automated merge process

Ensure these workflows exist and are properly configured to accept dispatches.

## Error Handling

- Non-2xx HTTP status codes from any step will fail the orchestration job
- HMAC verification failures immediately terminate the workflow
- All results are logged and preserved in the audit artifact

## Security Notes

- Never commit `RELAY_HMAC_SECRET` to the repository
- Use environment-specific secrets for different deployment stages
- Rotate HMAC secrets periodically (every 90 days recommended)
- Monitor workflow run logs for unauthorized access attempts
