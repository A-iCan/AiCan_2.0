# Coordination Loop Automation (Issue #525 Only)

## Overview

**Full automation** using GitHub Actions with `GITHUB_TOKEN` (no local tokens). All coordination posts to **Issue #525 only**.

## Automated Workflows

### 1. Coordination Loop Auto (NEW)
**File:** `.github/workflows/coordination-loop-auto.yml`
- **Schedule:** Every 15 minutes (`*/15 * * * *`)
- **Triggers:** Schedule, manual dispatch, repository_dispatch
- **Actions:**
  1. Reads Team Bus #525 (comment count, latest comment)
  2. Posts ACK to #525
  3. Posts STATUS to #525
- **Uses:** `GITHUB_TOKEN` only (no local auth)

### 2. Coordination Dispatch Listener
**File:** `.github/workflows/coordination-dispatch.yml`
- **Triggers:** `repository_dispatch` with type `coordination-dispatch`
- **Actions:** Posts heartbeat to Team Bus #525
- **Uses:** `GITHUB_TOKEN` only

### 3. Auto Post Team Bus (CU1)
**File:** `.github/workflows/auto-post-bus.yml`
- **Schedule:** Hourly (`0 * * * *`)
- **Actions:** Posts ACK + STATUS to Team Bus #525
- **Uses:** `GITHUB_TOKEN` only

### 4. CU Auto-Merge on User Approval
**File:** `.github/workflows/cu-auto-merge-on-approval.yml`
- **Triggers:** PR review approval or `user-approved` label
- **Actions:** 
  - Detects PRs from Cursor Users (CU1, CU2, etc.)
  - Enables auto-merge when user approves
  - Posts status to Team Bus #525
- **Uses:** `GITHUB_TOKEN` only
- **Authority:** User approval (H0M protocol)

## Auto-Merge Policy

**Default:** All PRs have auto-merge enabled automatically when opened (non-draft PRs only).

**Workflows:**
- `enable-auto-merge.yml` - Enables auto-merge for all PRs
- `auto-merge-enabler.yml` - Backup enabler (all PRs default)
- `cu-auto-merge-on-approval.yml` - CU-specific workflow (redundant now, kept for compatibility)

**Behavior:**
- Auto-merge enabled immediately when PR is opened
- Merge method: Squash and merge
- Merges automatically when all required checks pass
- No manual intervention needed

**Safety:**
- Only merges when all required checks pass
- Respects branch protection rules
- Can be disabled by removing `auto-merge-enabled` label

## How It Works

1. **Scheduled Execution:** `coordination-loop-auto.yml` runs every 15 minutes
2. **External Triggers:** Browser/Cursor can call `/api/cg-relay` → triggers `repository_dispatch` → `coordination-dispatch.yml` posts to #525
3. **All Posts Go to #525:** Every workflow explicitly posts to Issue #525 only

## Reliability Features

✅ **No Local Tokens:** All workflows use `GITHUB_TOKEN` (auto-provided by GitHub Actions)
✅ **No Auth Dependencies:** No `gh auth login` required in workflows
✅ **Scheduled Automation:** Runs automatically every 15 minutes
✅ **Manual Triggers:** Can be triggered via workflow_dispatch or repository_dispatch
✅ **Single Source of Truth:** Issue #525 only

## Testing

```bash
# Manual trigger
gh workflow run coordination-loop-auto.yml -R A-iCan/AiCan_2.0

# Check runs
gh run list -R A-iCan/AiCan_2.0 --workflow coordination-loop-auto.yml --limit 5

# Verify posts to #525
gh issue view 525 -R A-iCan/AiCan_2.0 --json comments | jq '.comments[-3:] | .[] | {author: .author.login, createdAt: .createdAt}'
```

## Next Steps

1. Commit these workflows to main branch
2. Workflows will start running automatically on schedule
3. Monitor Team Bus #525 for automated posts
4. All coordination happens in GitHub Actions (no Cursor dependencies)
