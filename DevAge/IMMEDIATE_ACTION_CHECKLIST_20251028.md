# Immediate Action Checklist - 2025-10-28

**Status**: 🔴 REQUIRES USER EXECUTION
**Est. Time**: 15 minutes (both actions)
**Blocker**: Items 7-8 of V22.1 gate

---

## Action 1: Enable GitHub App (5 minutes)

### Prerequisites
- GitHub account with owner/admin access to this repo
- No installation needed

### Steps

1. **Open GitHub App Settings**
   ```
   URL: https://github.com/settings/apps
   ```

2. **Find or Create "AiCan-Orchestrator" App**
   - If exists: Click to view settings
   - If not exists: Click "New GitHub App"

3. **Configure Permissions**
   ```
   Required:
   ✓ issues:write         (so CG can post DIRECTIVE comments)
   ✓ pull_requests:write  (for publisher to create intake PR)

   NOT needed (leave unchecked):
   ✗ secrets (unnecessary)
   ✗ actions (unnecessary)
   ✗ admin (unnecessary)
   ```

4. **Install for This Repo**
   - Repository access: Select `teano-uTTu-9788/AiCan_2.0`
   - Authorize
   - Done ✅

### Verification
```bash
# Verify CG can now post to GitHub
# This will happen automatically when CG posts a comment
```

**Time**: 5 minutes
**Difficulty**: Easy

---

## Action 2: Fix Path Mismatch (5 minutes)

### Current State
```
Local disk:     bus/outbox/         ✅ CORRECT
Git HEAD:       DevAge/bus/outbox/  ❌ WRONG
GitHub origin:  DevAge/bus/outbox/  ❌ WRONG
```

### Option A: Terminal (Recommended for safety)

```bash
cd /Users/nguythe/DevAge

# 1. Reset to clean state from GitHub
git reset --hard origin/main

# 2. Copy correct version (disk has it)
cp /tmp/workflow_correct.yml .github/workflows/comment_intake_to_outbox.yml

# 3. Stage and commit
git add .github/workflows/comment_intake_to_outbox.yml
git commit -m "fix(intake): correct path - bus/outbox not DevAge/bus/outbox (corr: cc-path-fix-20251028)"

# 4. Push to main
git push origin main

# 5. Verify GitHub has it (wait 30 sec)
sleep 30
git show origin/main:.github/workflows/comment_intake_to_outbox.yml | grep -c "mkdir -p bus/outbox"
# Expected output: 1 (meaning correct path is there)
```

**Time**: 5 minutes
**Difficulty**: Medium (requires terminal)

### Option B: GitHub Web UI (Simplest, no terminal)

1. **Open Workflow File on GitHub**
   ```
   URL: https://github.com/teano-uTTu-9788/AiCan_2.0/blob/main/.github/workflows/comment_intake_to_outbox.yml
   ```

2. **Click Pencil (Edit) Icon**
   - Top right of file

3. **Find and Replace**
   - Find: `DevAge/bus/outbox`
   - Replace with: `bus/outbox`
   - **Do this 2 times** (line 76 mkdir and line 78 cat >>)

4. **Scroll Down & Commit**
   - Commit message: `fix(intake): correct path - bus/outbox not DevAge/bus/outbox`
   - Branch: `main` (direct commit to main)
   - Click "Commit changes"

5. **Done ✅**

**Time**: 2 minutes
**Difficulty**: Easy (web UI only)

### Verification (After Either Option)

```bash
# Check GitHub now has correct paths
git fetch origin main
git show origin/main:.github/workflows/comment_intake_to_outbox.yml | grep "mkdir -p"
# Expected: mkdir -p bus/outbox (NOT DevAge/bus/outbox)
```

---

## Testing (After Both Actions Done)

### Test 1: Verify Paths
```bash
git show origin/main:.github/workflows/comment_intake_to_outbox.yml | grep -E "mkdir -p|cat .* >>" | head -4
# Expected output:
# mkdir -p bus/outbox
# cat /tmp/directive.json >> bus/outbox/bus_outbox.jsonl
```

### Test 2: CG Posts DIRECTIVE (Requires GitHub App Active)
```
Go to issue #216 on GitHub
Post comment with:
```bus
{
  "type": "DIRECTIVE",
  "correlation_id": "test-cg-write-access",
  "target_path": "DevAge/bridge/inbox/test-cg-write-access.json",
  "body": "Test: CG write access working",
  "from": "CG",
  "to": ["CU", "CC"],
  "ts": "2025-10-28T08:30:00Z",
  "status": "TEST"
}
```
Wait 2-3 minutes for workflow to trigger
```

### Test 3: Monitor Workflow
```
Go to: Actions tab on GitHub repo
Look for: "Comment Intake → Outbox" workflow
Latest run should show:
✅ Extract step passed
✅ Append step passed
✅ Diagnose step shows: M bus/outbox/bus_outbox.jsonl
✅ Commit step created
✅ Publisher triggered
```

### Test 4: Verify Items 7-8
Run gate checklist:
```
Item 7: Comment-Intake E2E
  ├─ Workflow runs ✅
  ├─ Git detects diff ✅
  ├─ Commit created ✅
  └─ Publisher triggered ✅

Item 8: Publisher Processing
  ├─ Outbox read ✅
  ├─ HMAC signature added ✅
  ├─ File in bridge-inbox ✅
  └─ PR opened ✅
```

---

## Quick Reference: Why This Matters

| Aspect | Current | After Fix |
|--------|---------|-----------|
| Path in workflow | `DevAge/bus/outbox` ❌ | `bus/outbox` ✅ |
| Git detects changes | NO ❌ | YES ✅ |
| Workflow can commit | NO ❌ | YES ✅ |
| Items 7-8 status | RED ❌ | GREEN ✅ |
| CG write access | NO ❌ | YES ✅ |
| Zero-relay working | NO ❌ | YES ✅ |

---

## Troubleshooting

### If Terminal Option Fails

**Error**: `git push origin main` rejected
```bash
# Try with force (if you're sure changes are correct)
git push -f origin main
```

**Error**: "commit failed" after git add
```bash
# Check status
git status
# If file shows as modified, try:
git add -f .github/workflows/comment_intake_to_outbox.yml
git commit -m "..."
```

### If Web UI Not Working

**Issue**: Can't find edit button
```
Solution: Ensure you're on the main branch
URL should be: /blob/main/.github/workflows/...
NOT: /blob/[some-other-branch]/...
```

**Issue**: Commit button disabled
```
Solution: GitHub might be showing you're in a fork
Click "Propose changes" → create PR instead
Or: Switch to your account's main repo
```

### If Workflow Still Fails After Fix

**Check**:
1. Is GitHub App installed? (verify at Settings → Apps)
2. Does main branch have `bus/outbox`? (verify with git show)
3. Did workflow pull from main? (check timestamp in logs)

**Escalate**: Post to bus with:
```json
{
  "type": "DEBUG_REQUEST",
  "correlation_id": "path-fix-failed-debug",
  "body": "Workflow still failing after path fix deployed",
  "evidence": {
    "git_show": "git show origin/main:.github/workflows/... | grep mkdir",
    "workflow_logs": "[paste latest workflow run logs]"
  }
}
```

---

## Success Criteria

All checkboxes must be ✅:

```
Before:
☐ GitHub App enabled
☐ Path mismatch fixed
☐ Changes deployed to main

Testing:
☐ git show main shows bus/outbox (not DevAge/...)
☐ CG can post DIRECTIVE comment (no error)
☐ Intake workflow runs
☐ Workflow logs show: git add bus/outbox/bus_outbox.jsonl
☐ Commit created: bus:intake from comment...

Gate Items:
☐ Item 7 (Comment-Intake E2E) is GREEN
☐ Item 8 (Publisher Processing) is GREEN
☐ Items 1-6 still GREEN (no regression)

Final:
☐ All 8 gate items GREEN ✅
☐ Zero-relay working (CG can post without user)
☐ Path fix complete
```

---

## Summary

| Action | Time | Difficulty | Owner | Status |
|--------|------|-----------|-------|--------|
| Enable GitHub App | 5 min | Easy | User | 🔴 TODO |
| Fix Path (Terminal) | 5 min | Medium | User | 🔴 TODO |
| Fix Path (Web UI) | 2 min | Easy | User | 🔴 TODO |
| Test CG Write | 5 min | Easy | CG | ⏳ Blocked |
| Run Gate Items | 15 min | Medium | CC | ⏳ Blocked |
| **TOTAL** | **15 min** | **Easy-Med** | **User** | **🔴 START HERE** |

---

## Next Steps After Actions Complete

1. **CG posts retest DIRECTIVE** (20 min)
   - Comment on issue #216 with ```bus block
   - Monitor workflow execution
   - Verify commit created

2. **Run gate validation** (15 min)
   - Execute all 8 gate items
   - Check for regressions
   - Items 7-8 should be GREEN

3. **Unlock remaining items** (parallel)
   - Items 1-6 continue validation
   - Gate 7-8 enables critical path

4. **Report to bus** (5 min)
   - Post completion to message_bus.jsonl
   - Celebrate zero-relay success! 🎉

---

**Correlation ID**: cc-immediate-action-checklist-20251028
**Status**: 🔴 REQUIRES USER ACTION
**Estimated Impact**: Unblocks items 7-8 of V22.1 gate (enables full automation)

