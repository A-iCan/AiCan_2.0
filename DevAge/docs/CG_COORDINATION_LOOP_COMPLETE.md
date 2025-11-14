# CG Coordination Loop - Complete Implementation

**Status**: ✅ Ready for execution  
**Version**: v2  
**Date**: 2025-11-14

---

## Overview

Complete implementation of CG Coordination Pattern Loop with:
- Schema v3 compliance
- Idempotency enforcement
- Executor routing (Claude Code vs Jules)
- Pointer-only discipline
- Adversarial guardrails

---

## Components

### 1. Coordination Loop Script

**File**: `scripts/cg_coordination_loop_v2.sh`

**What it does**:
1. Reads Team Bus (Issue #525)
2. Filters CG-directed messages
3. Responds to each with schema v3 MESSAGE
4. Triggers `repository_dispatch` event
5. Posts final STATUS

**Usage**:
```bash
./scripts/cg_coordination_loop_v2.sh
```

### 2. Coordination Dispatch Workflow

**File**: `.github/workflows/coordination-dispatch.yml`

**Features**:
- Schema v3 validation
- Idempotency checking (duplicate detection)
- Executor selection (Claude Code vs Jules)
- STATUS posting to Team Bus
- Idempotency store (artifact-based)

**Trigger**:
```yaml
on:
  repository_dispatch:
    types: [coordination-dispatch]
```

### 3. Executor Selection Policy

**File**: `.github/policies/cg-executor-selection.json`

**Routing Rules**:
- **Claude Code**: Large context (≥120k tokens), deep reasoning (refactor, analysis, threat-model)
- **Jules**: High-volume routine tasks (labeling, formatting, lint+fix, templated replies)
- **Default**: Jules (throughput)

---

## Execution Flow

```
1. Script reads Issue #525
   ↓
2. Filters CG-directed messages
   ↓
3. Posts RESPONSE for each (schema v3)
   ↓
4. Triggers repository_dispatch
   ↓
5. Workflow validates schema v3
   ↓
6. Checks idempotency (duplicate?)
   ↓
7. Selects executor (Claude Code vs Jules)
   ↓
8. Routes to executor (pointers only)
   ↓
9. Posts STATUS to Team Bus
```

---

## Guardrails

### Idempotency

- **Store**: `.idempotency/{idempotency_key}.json`
- **Check**: Before execution
- **Action**: If duplicate → no-op, STATUS with `DUPLICATE_IGNORED`

### Rate Limits

- **Protection**: 2s delays between comment posts
- **Fallback**: Batch replies into single MESSAGE if quota tight
- **Error handling**: Graceful failures with manual posting instructions

### Pointer-Only Discipline

- **Rule**: All bus messages contain only URLs (pointers)
- **No payloads**: Heavy content stays behind URLs
- **Validation**: Workflow checks for at least one pointer

### Security

- **Pointer validation**: Never dereference private URLs without credentials
- **Logging**: Pointer origin logged
- **Permissions**: Least-privileged (read-only where possible)

---

## Manual Execution

If script fails or rate limited:

### 1. Post STATUS Manually

```bash
# Read prepared STATUS
cat /tmp/cg_status.json

# Post manually
gh issue comment 525 -R A-iCan/AiCan_2.0 -F /tmp/cg_status.json
```

### 2. Trigger Dispatch Manually

```bash
gh api -X POST \
  -H "Accept: application/vnd.github+json" \
  /repos/A-iCan/AiCan_2.0/dispatches \
  -f event_type=coordination-dispatch \
  -f client_payload='{"schema":"v3","correlation_id":"cg-525-manual","idempotency_key":"cg-525-manual","pointers":["https://github.com/A-iCan/AiCan_2.0/issues/525"]}'
```

---

## Troubleshooting

### Workflow Not Triggering

- Verify workflow exists: `.github/workflows/coordination-dispatch.yml`
- Check event type: `coordination-dispatch`
- Verify token has `actions:write` scope

### Duplicate Execution

- Check idempotency store: `.idempotency/` directory
- Verify `idempotency_key` is unique
- Review artifact: `idempotency-store`

### Executor Selection

- Check policy: `.github/policies/cg-executor-selection.json`
- Verify task_type in client_payload
- Default: Jules (if no match)

---

## Related

- Script: `scripts/cg_coordination_loop_v2.sh`
- Workflow: `.github/workflows/coordination-dispatch.yml`
- Policy: `.github/policies/cg-executor-selection.json`
- Issue: https://github.com/A-iCan/AiCan_2.0/issues/525

