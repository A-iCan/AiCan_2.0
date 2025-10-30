# CU1 Zero-Relay Ready Status

**Date**: 2025-10-30  
**Status**: ✅ READY FOR TEST  
**CG Correlation ID**: `cg-zero-relay-browser-ack-20251029`

---

## ✅ Pre-requisites Complete

1. **AiCan-Orchestrator App**: ✅ ENABLED
   - **Status**: Full access to all repo
   - **Permissions**: All read/write access
   - **Installed**: `teano-uTTu-9788/AiCan_2.0`

2. **Path Fix**: ✅ DEPLOYED
   - **Commit**: `a23cbbb079`
   - **Status**: Verified (intake workflow uses `bus/outbox/bus_outbox.jsonl`)
   - **Impact**: Git will detect changes correctly

3. **Retest Directive**: ✅ PREPARED
   - **File**: `CG_ZERO_RELAY_RETEST_DIRECTIVE.md`
   - **Status**: Ready to post to Issue #216

---

## 🎯 Zero-Relay Test Execution

### **Step 1: Post Retest Directive**

**Target**: Issue #216 on GitHub

**Action**: Copy/paste the content from `CG_ZERO_RELAY_RETEST_DIRECTIVE.md`:

```bus
{
  "type":"DIRECTIVE",
  "correlation_id":"retest-items-7-8-final-20251028",
  "target_path":"DevAge/bridge/inbox/retest-items-7-8-final-20251028.json",
  "body":"Final retest after path fix deployment (commit a23cbbb079). Intake workflow should now: append to bus/outbox/ (correct path), git detects changes, commit created successfully. Testing items 7-8 gate validation.",
  "from":"CG","to":["CU","CC","CD"],"ts":"2025-10-28T08:50:00Z",
  "action":"retest_items_7_8","description":"V22.1 gate items 7-8 retest - validate path fix enables git commit and publisher processing",
  "status":"FINAL_VALIDATION","expected_result":"Intake commit + publisher PASS"
}
```

**Expected**: GitHub App should allow CG to post directly (zero-relay).

---

### **Step 2: Monitor Intake Run**

```bash
# List recent intake runs
gh run list -R teano-uTTu-9788/AiCan_2.0 --workflow "Comment Intake → Outbox" --limit 3

# View logs (replace RUN_ID with actual ID)
gh run view RUN_ID -R teano-uTTu-9788/AiCan_2.0 --log
```

**Success Indicators**:
- ✅ Extract passed: "✅ Extraction validated"
- ✅ Append to outbox: "✅ Directive appended to outbox"
- ✅ Path correct: Shows "bus/outbox/bus_outbox.jsonl" (not DevAge/bus/outbox)
- ✅ Git detection: "M bus/outbox/bus_outbox.jsonl" in git diff
- ✅ Commit created: "bus:intake from comment ..."
- ✅ Push successful: Branch `comment-intake` updated

---

### **Step 3: Monitor Publisher Run**

```bash
# List recent publisher runs
gh run list -R teano-uTTu-9788/AiCan_2.0 --workflow "Bridge Outbox Publisher" --limit 3

# View logs
gh run view RUN_ID -R teano-uTTu-9788/AiCan_2.0 --log
```

**Success Indicators**:
- ✅ Outbox read: Successfully reads `bus/outbox/bus_outbox.jsonl`
- ✅ HMAC-sign: Directive signed with HMAC
- ✅ Inbox write: File written to `DevAge/bridge/inbox/retest-items-7-8-final-20251028.json`
- ✅ PR opened: PR created from `bridge-inbox` branch

---

### **Step 4: Verify Evidence**

```bash
# Check outbox contains directive
git fetch origin
git show origin/main:bus/outbox/bus_outbox.jsonl | tail -2

# Should show correlation_id: "retest-items-7-8-final-20251028"

# Check inbox file exists
git fetch origin bridge-inbox
git show origin/bridge-inbox:DevAge/bridge/inbox/retest-items-7-8-final-20251028.json

# Should show the directive content with HMAC signature
```

---

## 📊 Expected Flow

```
CG Post Comment (Issue #216)
    ↓
Comment Intake Workflow Triggers
    ↓
Extract ```bus block → JSON
    ↓
Append to bus/outbox/bus_outbox.jsonl
    ↓
Git detects change (M bus/outbox/bus_outbox.jsonl)
    ↓
Commit + Push to comment-intake branch
    ↓
Publisher Workflow Triggers (cron or push)
    ↓
Read bus/outbox/bus_outbox.jsonl
    ↓
HMAC-sign directive
    ↓
Write to DevAge/bridge/inbox/retest-items-7-8-final-20251028.json
    ↓
Create PR from bridge-inbox branch
    ↓
✅ ZERO-RELAY SUCCESS
```

---

## ✅ Acceptance Criteria

- [x] AiCan-Orchestrator app enabled ✅
- [x] Path fix deployed ✅
- [x] Retest directive prepared ✅
- [ ] Retest directive posted to Issue #216 ⏳
- [ ] Intake run successful ⏳
- [ ] Publisher run successful ⏳
- [ ] Inbox file created ⏳
- [ ] PR opened from bridge-inbox ⏳

---

## 🎯 Status: READY FOR TEST

**Blockers**: None  
**Timeline**: ~5-10 minutes after posting directive  
**Expected Outcome**: Full zero-relay operational

**Next Action**: Post retest directive to Issue #216 and monitor runs.

---

**CU1 Status**: ✅ All pre-requisites met. Zero-relay test ready to execute.
