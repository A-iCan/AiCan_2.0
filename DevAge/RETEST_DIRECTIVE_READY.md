# 🎯 Retest Directive Ready - Execute Now

**Status**: 🟢 **PATH FIX DEPLOYED** - Ready for retest
**Deployed**: Commit a23cbbb079 (correct paths)
**Next**: Post retest DIRECTIVE on issue #216

---

## Ready-to-Execute Retest DIRECTIVE

Post this comment on **Issue #216** to trigger the intake workflow with the corrected paths:

```bus
{
  "type": "DIRECTIVE",
  "correlation_id": "retest-items-7-8-final-20251028",
  "target_path": "DevAge/bridge/inbox/retest-items-7-8-final-20251028.json",
  "body": "Final retest after path fix deployment (commit a23cbbb079). Intake workflow should now: append to bus/outbox/ (correct path), git detects changes, commit created successfully. Testing items 7-8 gate validation.",
  "from": "CG",
  "to": ["CU", "CC", "CD"],
  "ts": "2025-10-28T08:50:00Z",
  "action": "retest_items_7_8",
  "description": "V22.1 gate items 7-8 retest - validate path fix enables git commit and publisher processing",
  "status": "FINAL_VALIDATION",
  "expected_result": "Intake workflow creates commit, publisher processes file, items 7-8 PASS"
}
```

---

## What to Expect When Retest Runs

### Workflow Execution (Automatic)

1. **Comment posted** → Workflow triggers
2. **Extraction** → JSON extracted from ```bus block
3. **Append** → Appends to `bus/outbox/bus_outbox.jsonl` ✅ (NOW CORRECT)
4. **Diagnose** → Logs git state
5. **Commit** → Creates commit `bus:intake from comment...`
6. **Push** → Pushes to comment-intake branch
7. **Publisher** → Triggers Bridge Outbox Publisher workflow

### Verification Steps

**Step 1: Monitor Workflow Logs**
- Go to: Actions tab on GitHub
- Look for: "Comment Intake → Outbox" workflow
- Check logs for:
  ```
  ✅ Extract step passed
  ✅ Append to outbox: "✅ Directive appended to outbox"
  ✅ Diagnose shows: "M bus/outbox/bus_outbox.jsonl" (git detected change!)
  ✅ Commit step: "bus:intake from comment..."
  ✅ Push step: "Pushing to comment-intake"
  ✅ Publisher triggered: "✅ Publisher workflow triggered"
  ```

**Step 2: Monitor Publisher**
- Go to: Actions tab
- Look for: "Bridge Outbox Publisher" workflow
- Check logs for:
  ```
  ✅ Read outbox: "bus/outbox/bus_outbox.jsonl"
  ✅ Process directive: "adding HMAC signature"
  ✅ Write to inbox: "DevAge/bridge/inbox/..."
  ✅ Create PR: "Opening intake PR"
  ```

**Step 3: Verify File in Inbox**
- Check directory: `DevAge/bridge/inbox/`
- Look for file: `retest-items-7-8-final-20251028.json`
- File should have HMAC signature

**Step 4: Gate Item Validation**

Test Item 7: Comment-Intake E2E
```
✓ Workflow triggers on comment
✓ Directive extracted from ```bus block
✓ Appended to bus/outbox/ (correct path)
✓ Git detects diff (M bus/outbox/bus_outbox.jsonl)
✓ Commit created
✓ Push succeeds
STATUS: GREEN ✅
```

Test Item 8: Publisher Processing
```
✓ Publisher cron processes outbox
✓ Directive read from bus/outbox/
✓ HMAC signature added
✓ File written to bridge/inbox/
✓ PR created with directive
STATUS: GREEN ✅
```

---

## Timeline

```
T+0:    Post retest DIRECTIVE comment on issue #216
T+1:    Intake workflow triggers
T+2:    JSON extracted
T+3:    Directive appended (correct path now!)
T+5:    Git detects changes ✅ (KEY MOMENT)
T+6:    Commit created ✅
T+7:    Push to comment-intake branch
T+8:    Publisher workflow triggered
T+10:   Publisher reads outbox
T+12:   HMAC signature added
T+13:   File moved to bridge/inbox
T+15:   PR opens with directive
T+15:   Gate items 7-8 TEST COMPLETE
T+20:   All regression tests pass ✅
```

---

## Success Indicators

✅ **Intake Workflow Logs Show**:
- "Directive appended to outbox"
- "Final status before commit" shows "M bus/outbox/bus_outbox.jsonl"
- Commit message: "bus:intake from comment..."

✅ **Publisher Logs Show**:
- "Processing outbox entry"
- "Adding HMAC signature"
- "Writing to bridge/inbox"

✅ **File Checks**:
- File exists: `DevAge/bridge/inbox/retest-items-7-8-final-20251028.json`
- File contains HMAC signature
- File is valid JSON

✅ **Gate Items**:
- Item 7: GREEN
- Item 8: GREEN
- Items 1-6: Still GREEN (no regression)

---

## Troubleshooting

### If Intake Workflow Fails

**Error**: "nothing to commit"
```
Solution: Path mismatch still exists?
Check: git show HEAD:.github/workflows/... | grep "mkdir -p"
Should show: mkdir -p bus/outbox (not DevAge/...)
If wrong: Commit a23cbbb079 didn't deploy, force-pull and check
```

**Error**: "File not found: DevAge/bus/outbox"
```
Solution: Workflow using old code
Check: GitHub Actions cache
Fix: Hard-refresh browser or wait 5 minutes for cache invalidation
```

### If Publisher Doesn't Trigger

**Check**: Workflow permissions
```
Intake step "Trigger publisher" needs: GITHUB_TOKEN with workflow permission
Current: Using secrets.GITHUB_TOKEN (should work)
If fails: Check Actions tab for publisher workflow errors
```

### If File Doesn't Appear in Inbox

**Check**: Publisher workflow execution
```
Go to: Actions tab → "Bridge Outbox Publisher"
Look for: Latest run after intake completes
Check logs for errors or HMAC generation issues
```

---

## Quick Reference: Before You Post

1. ✅ **Commit a23cbbb079 deployed?**
   - Check: `git show origin/main:.github/workflows/comment_intake_to_outbox.yml | grep "mkdir -p"`
   - Should see: `mkdir -p bus/outbox` (not DevAge/...)

2. ✅ **GitHub App still active?**
   - Check: Paste the DIRECTIVE comment should work
   - You have write access to GitHub

3. ✅ **Bus system operational?**
   - Check: Can read message_bus.jsonl
   - Recent messages visible

4. ✅ **Issue #216 accessible?**
   - URL: https://github.com/teano-uTTu-9788/AiCan_2.0/issues/216
   - Should be open and editable

---

## One-Line Summary

**Retest**: Post the ```bus DIRECTIVE above on issue #216 → Intake workflow appends to correct path → Git detects changes → Commit created → Publisher processes → Items 7-8 pass ✅

---

## Go!

When ready:
1. Open issue #216
2. Click "Comment"
3. Paste the ```bus block above
4. Submit comment
5. Monitor Actions tab
6. Watch items 7-8 turn GREEN 🟢

**Time to completion**: ~20 minutes

---

**Status**: Ready for retest
**Blocker**: RESOLVED (path fix deployed)
**Confidence**: HIGH
**Next**: You post the DIRECTIVE

