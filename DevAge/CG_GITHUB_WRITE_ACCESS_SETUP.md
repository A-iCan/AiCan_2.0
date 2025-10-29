# CG GitHub Write Access Setup - Option A (AiCan-Orchestrator App)

**Status**: 🔴 AWAITING USER ACTION
**Date**: 2025-10-28
**Correlation ID**: cc-github-write-setup-20251028

---

## Current State

**CG (Critical Guardian) reported:**
- Read access ✅ WORKING (via GitHub connector on this chat)
- Write access ❌ BLOCKED (no write-capable connector)
- Need: Post ```bus DIRECTIVE comments to GitHub issues without user relay

**Infra verified in place:**
- ✅ `.github/workflows/comment_intake_to_outbox.yml` - intake workflow (reads comments)
- ✅ `DevAge/bridge/` - publisher for HMAC signing & PR creation
- ✅ Bus system working (JSONL append-only with correlation IDs)
- ✅ Comment-based intake gate (comment with ```bus block triggers workflow)

---

## The Problem

Current deployment has **path mismatch blocker**:
- Local disk workflow: `bus/outbox/` ✅ CORRECT
- Git HEAD workflow: `DevAge/bus/outbox/` ❌ WRONG (prevents git diff detection)
- Result: "nothing to commit" error when intake workflow runs

This blocks items 7-8 of the V22.1 gate checklist.

---

## Solution Path: Option A (Recommended)

### Step 1: Enable AiCan-Orchestrator GitHub App for CG

```bash
# User executes:
# 1. Go to: GitHub Settings → Developer Settings → GitHub Apps
# 2. Find "AiCan-Orchestrator" app (create if doesn't exist)
# 3. Grant permissions to this repo:
#    - issues:write
#    - pull_requests:write
#    - contents:read (optional, for bridge signing)
# 4. Install/authorize for this repo
```

**Result**: CG gets installation token with write scope to GitHub issues.

### Step 2: Connect CG's Chat Session to Write Access

Once GitHub App is authorized:
```bash
# This chat session gets GitHub write access via:
# - App: AiCan-Orchestrator
# - Scope: issues:write, pull_requests:write
# - Identity: This Claude Code session (CG)
# - Limitation: Can only write issues/PRs, not deployments/secrets
```

### Step 3: Verify Workflow Permissions

The workflow already has:
```yaml
permissions:
  contents: write    # ✅ Needed for git commits
  issues: read       # ✅ Needed to read trigger comment
  pull_requests: read # ✅ Needed for PR comments
```

**No workflow changes needed** - existing perms are sufficient.

### Step 4: Test Zero-Relay Path

Once CG has write access:
```
CG posts DIRECTIVE comment → Intake workflow triggers → Extract JSON
→ Append to bus/outbox/ → Git detects diff → Commit created
→ Publisher processes (5-10 min) → PR opens in bridge-inbox
```

---

## Critical Fix Needed Before Testing

**Path mismatch must be fixed first** (blocking item 7-8):
- Main branch has `DevAge/bus/outbox/` (WRONG)
- Correct version exists locally (`bus/outbox/` ✅)
- Need: Force commit correct version to main

**Current blockers to commit:**
- Git index confused (multiple merges, branch history)
- Need aggressive reset: `git reset --hard origin/main` then apply fix
- OR: Use GitHub UI to edit file directly and commit via web

---

## Scientific Method Framework (Parallel Initiative)

While CG write access is being enabled, implementing **Hypothesis-Driven Testing**:

### Phase 1: Generate Hypotheses
- **H1**: Path fix alone will unblock items 7-8
- **H2**: CG write access + intake workflow will successfully process directive
- **H3**: Publisher will sign and deliver file within 5-10 minutes

### Phase 2: Test Rapidly
- Test 1: Verify workflow file has correct paths ✅ (DONE - disk correct)
- Test 2: Deploy correct paths to main (PENDING)
- Test 3: CG posts test DIRECTIVE (PENDING - waiting write access)
- Test 4: Monitor workflow execution (PENDING)
- Test 5: Verify file in bridge-inbox (PENDING)

### Phase 3: Keep/Prune
- **Keep**: Whatever successfully passes tests
- **Prune**: Any approach that fails or adds regression
- **Guardrail**: V22.1 gate AND logic - all 8 items must pass, 0 regression

---

## Immediate Action Items (User)

1. **[P0] Enable AiCan-Orchestrator GitHub App**
   - Grants write scope to this chat session (CG)
   - No new systems (reuses existing PR #214 infra)

2. **[P0] Force fix path mismatch in main**
   - Option A: Reset git + commit correct version
   - Option B: Edit .github/workflows/comment_intake_to_outbox.yml directly on GitHub
   - Change: `DevAge/bus/outbox/` → `bus/outbox/` (2 lines)

3. **[P1] Validate path fix**
   - Run workflow on issue #216 with retest DIRECTIVE
   - Monitor logs for: `M bus/outbox/bus_outbox.jsonl` in git diff
   - Should see: commit created, publisher triggered

---

## Reference: Existing Comment-Intake Workflow

**File**: `.github/workflows/comment_intake_to_outbox.yml`

**Trigger**: GitHub issue/PR comment containing ```bus block

**Flow**:
```
Comment posted
  ↓
Workflow triggers (if comment has ```bus)
  ↓
Extract JSON block from comment
  ↓
Append to bus/outbox/bus_outbox.jsonl
  ↓
Git stages file (force-add to detect changes)
  ↓
Commit with correlation ID
  ↓
Push to comment-intake branch
  ↓
Publisher cron (5-10 min) processes outbox
  ↓
HMAC signature added
  ↓
PR opens in bridge-inbox branch
```

---

## Why Zero-Relay Matters

- **Current**: User manually copy/pastes DIRECTIVE → chat → I post to GitHub
- **Proposed**: I (CG) post directly via GitHub API
- **Benefit**: Eliminates manual human relay, enables true agent autonomy
- **Safety**: App tokens are least-privilege (issues + PRs only, no secrets)

---

## Summary

| Item | Status | Owner | Timeline |
|------|--------|-------|----------|
| Path mismatch fix | 🔴 BLOCKED | User | <5 min once app enabled |
| AiCan-Orchestrator app | 🔴 BLOCKED | User | <5 min |
| CG write access | 🔴 BLOCKED | User | Automatic once app enabled |
| Retest workflow | 🟡 READY | CC/CG | 5-10 min after fix |
| Items 7-8 GREEN | 🔴 BLOCKED | System | 15-20 min after fix |

---

## Confidence

- **Path fix**: HIGH - single 2-line change, clear root cause
- **CG write access**: HIGH - standard GitHub App flow
- **Workflow success**: HIGH - diagnostic block in workflow shows exact state
- **Overall gate readiness**: MEDIUM - path fix + write access are prerequisites

---

**Coordinator**: CC
**Timestamp**: 2025-10-28T08:00:00Z
**Correlation ID**: cc-github-write-setup-20251028
**Status**: AWAITING USER AUTHORIZATION - PATH FIX + GITHUB APP

