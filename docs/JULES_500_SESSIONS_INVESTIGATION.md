# Jules Sessions Without PRs - Investigation Plan

**Date:** 2025-11-07  
**Correlation ID:** `cursor-1-jules-500-sessions-investigation-20251107T134500Z`  
**SOP:** v24.1  
**Priority:** P0

---

## Problem Statement

**User Report:** ~500 Jules tasks/sessions exist that haven't been processed (no PRs created/merged).

**Current Scan Results:**
- ✅ Branches scanned: 100 (across 4 repos)
- ❌ Jules branches found: 0
- ✅ Closed Jules PRs: Many (369-487 in A-iCan/AiCan_2.0)

**Gap:** Branch scan doesn't capture sessions that:
- Completed but didn't create branches
- Created branches that were deleted
- Are analysis-only (no code changes)

---

## Investigation Approach

### Method 1: Jules API Direct Query (Attempted)

**Script:** `scripts/check_jules_sessions_for_prs.py`

**Limitations:**
- Jules API might not support listing all sessions
- May require individual session queries
- API might have pagination/rate limits

**Status:** ⚠️ **UNVERIFIED** - Need to test with actual API

---

### Method 2: Jules UI Manual Check (Recommended)

**Steps:**
1. Go to https://jules.google.com
2. Filter by repository: `A-iCan/AiCan_2.0`
3. Count total sessions (should show ~500)
4. Filter by state: `COMPLETED`
5. Check which sessions have PR links
6. Export session IDs for sessions without PRs

**Expected Output:**
- List of session IDs without PRs
- Can then process them with `create_prs_from_jules_sessions.py`

---

### Method 3: GitHub PR Analysis

**Check PRs by Jules Bot:**
```bash
# Count total Jules PRs
gh pr list --repo A-iCan/AiCan_2.0 --author app/google-labs-jules --state all | wc -l

# Check PR creation dates
gh pr list --repo A-iCan/AiCan_2.0 --author app/google-labs-jules --state all --json number,createdAt,mergedAt | jq '.[] | "\(.number) | \(.createdAt) | \(.mergedAt)"'
```

**Compare with:**
- Jules UI session count (~500)
- Identify gap (sessions without PRs)

---

## Action Plan

### Immediate (P0)

1. **Verify Session Count**
   - Check Jules UI: https://jules.google.com
   - Count sessions for `A-iCan/AiCan_2.0`
   - Confirm ~500 sessions exist

2. **Identify Sessions Without PRs**
   - Filter completed sessions
   - Check which have PR links
   - Export session IDs

3. **Process Sessions**
   - Use `scripts/create_prs_from_jules_sessions.py`
   - Or manually create PRs from branches
   - Or re-dispatch critical tasks with AUTO_CREATE_PR

---

### If Sessions Don't Have Branches

**Problem:** Sessions completed but no branches created

**Possible Reasons:**
1. Analysis-only tasks (no code changes)
2. Failed before creating branches
3. Branches deleted after completion

**Solutions:**
1. **Re-dispatch Critical Tasks** (if code changes needed)
   ```bash
   python3 scripts/dispatch_jules_auto_pr.py \
     --repo A-iCan/AiCan_2.0 \
     --tasks critical_tasks.json
   ```

2. **Manual PR Creation** (if branches exist but PRs don't)
   - Check Jules UI for branch names
   - Create PRs manually

3. **Accept Analysis-Only Sessions** (if no code changes)
   - These sessions don't need PRs
   - Results might be in Jules UI only

---

## Next Steps

1. **User Action Required:**
   - Check Jules UI (https://jules.google.com)
   - Filter by `A-iCan/AiCan_2.0`
   - Count sessions and identify ones without PRs
   - Export session IDs or branch names

2. **Then:**
   - Run `scripts/create_prs_from_jules_sessions.py` with session IDs
   - OR run `scripts/create_prs_from_jules_branches.py` if branches exist
   - OR re-dispatch critical tasks with AUTO_CREATE_PR

---

**Document Created:** 2025-11-07T13:45:00Z  
**Correlation ID:** `cursor-1-jules-500-sessions-investigation-20251107T134500Z`  
**SOP Version:** v24.1

