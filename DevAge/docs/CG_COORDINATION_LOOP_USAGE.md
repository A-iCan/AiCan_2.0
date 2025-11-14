# CG Coordination Loop - Usage Guide

**Purpose**: One-shot execution script for full coordination pattern loop against Team Bus Issue #525

## Quick Start

```bash
./scripts/cg_coordination_loop.sh
```

## What It Does

1. **Reads Team Bus** (Issue #525)
   - Fetches all comments
   - Identifies CG-directed messages using heuristic matching

2. **Responds to CG Messages**
   - Creates schema v3 RESPONSE for each match
   - Posts with correlation_id and idempotency_key
   - Rate limit protection (2s delays)

3. **Triggers repository_dispatch**
   - Event type: `coordination-dispatch`
   - Workflow: `.github/workflows/coordination-dispatch.yml`
   - Includes correlation_id and idempotency_key in payload

4. **Checks Workflow Status**
   - Finds most recent workflow run
   - Displays status and conclusion

5. **Posts Final STATUS**
   - Schema v3 STATUS message
   - Pointers only (no payloads)
   - Includes execution summary

## Prerequisites

- `gh` CLI authenticated with write access
- `jq` installed
- `uuidgen` or `openssl` (for idempotency keys)

## Configuration

Edit variables at top of script:
```bash
OWNER="A-iCan"
REPO="AiCan_2.0"
ISSUE="525"
WF_FILE="coordination-dispatch.yml"
EVENT_TYPE="coordination-dispatch"
PRIORITY="normal"
```

## Troubleshooting

### Rate Limits
If you hit rate limits:
- Wait 60 seconds between runs
- Use manual STATUS posting (script outputs JSON)

### Workflow Not Found
If workflow doesn't exist:
- Verify `.github/workflows/coordination-dispatch.yml` exists
- Check `EVENT_TYPE` matches workflow's `on.repository_dispatch.types`

### Permission Errors
If you get permission errors:
- Verify `gh auth status` shows write access
- Check token has `repo` scope

## Manual STATUS Posting

If script fails to post STATUS, use:

```bash
# Read prepared STATUS
cat /tmp/cg_status.json

# Post manually
gh issue comment 525 -R A-iCan/AiCan_2.0 -F /tmp/cg_status.json
```

## Related

- Script: `scripts/cg_coordination_loop.sh`
- Issue: https://github.com/A-iCan/AiCan_2.0/issues/525
- Workflow: `.github/workflows/coordination-dispatch.yml`

