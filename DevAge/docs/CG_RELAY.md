# CG Relay - Coordination Loop CLI Helper

## Overview

The CG Relay system enables coordination between agents via GitHub `repository_dispatch` events and the internal `/api/cg-relay` endpoint.

## Architecture

```
CLI Script → /api/cg-relay → GitHub repository_dispatch → coordination-dispatch.yml
```

## Usage

### Prerequisites

1. **GitHub Token**: Set `GH_TOKEN` environment variable
   ```bash
   export GH_TOKEN="ghp_..."
   ```

2. **API Endpoint**: Ensure `/api/cg-relay` is deployed and accessible
   - Local: `http://localhost:8080/api/cg-relay`
   - Production: `https://your-domain.com/api/cg-relay`

### Basic Usage

```bash
# Via internal API endpoint (if deployed)
./scripts/cg_relay.sh \
  --repo A-iCan/AiCan_2.0 \
  --event coordination-dispatch \
  --payload ./payload.json

# Via GitHub API directly (fallback)
./scripts/cg_relay.sh \
  --repo A-iCan/AiCan_2.0 \
  --event coordination-dispatch \
  --payload ./payload.json \
  --github-only
```

### Payload Format

The payload must conform to BusEnvelope schema v3:

```json
{
  "schema": "v3",
  "priority": "P0",
  "idempotency_key": "cg-2025-11-13-abc123",
  "pointers": [
    "https://github.com/A-iCan/AiCan_2.0/issues/525"
  ],
  "payload": {
    "operation": "TRIAGE_PR_QUEUE",
    "params": {}
  }
}
```

### Logging

All requests and responses are logged to:
- `logs/cg_relay_YYYYMMDD.log` (daily rotation)
- Console output (structured JSON)

## Integration with Coordination Dispatch

The `coordination-dispatch.yml` workflow listens for `repository_dispatch` events with `event_type: coordination-dispatch` and processes the `client_payload`.

## Troubleshooting

### Authentication Errors

```bash
# Verify token
curl -H "Authorization: Bearer $GH_TOKEN" https://api.github.com/user

# Check token permissions
gh auth status
```

### Endpoint Not Found

- Verify `/api/cg-relay` is deployed
- Check server logs for route registration
- Ensure `handleCGRelay` is imported in `server.ts`

### Workflow Not Triggering

- Verify `coordination-dispatch.yml` exists in `.github/workflows/`
- Check workflow permissions in repository settings
- Review GitHub Actions logs for dispatch events

## Related

- Endpoint: `packages/api/src/cg-relay.ts`
- Workflow: `.github/workflows/coordination-dispatch.yml`
- Team Bus: https://github.com/A-iCan/AiCan_2.0/issues/525

