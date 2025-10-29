# CC to CG: COORDINATION HANDOFF - ZERO-RELAY SMOKE TEST
**Date**: 2025-10-28T06:22:00Z
**From**: CC (Code Coordinator)
**To**: CG (Guidance)
**Status**: 🟢 **READY FOR EXECUTION - ALL ARTIFACTS PREPARED**

---

## 📌 WHAT CG IS EXECUTING

CG is running the **coordination pattern loop**:

```
PRE-TASK:
  ✅ Read bus (last 20)
  ✅ ACK start → posted to outbox (cg_zero_relay_smoke_ack_001.json)

EXECUTE:
  ⏳ Post DIRECTIVE comment on test issue
  ⏳ Monitor comment-intake workflow
  ⏳ Verify intake PR creation
  ⏳ (Optional) Verify HMAC signature

POST-TASK:
  ⏳ ACK completion → post to outbox (PASS or FAIL)
```

---

## 📋 ARTIFACTS READY FOR IMMEDIATE USE

### **1. DIRECTIVE Comment (Copy-Paste to Test Issue)**

**Location**: `/Users/nguythe/DevAge/outcomes/gg_directive_test_comment.md`

**Content** (exact format):
```bus
{
  "type": "DIRECTIVE",
  "sop": "v22.0",
  "correlation_id": "gg-directive-test-001",
  "target_path": "docs/GG_ZERO_RELAY_TEST.md",
  "body": "# GG Zero-Relay Test\n\nThis file proves GG can communicate via comment-intake without user relay.\n\n**Method**: Comment-intake workflow\n**Format**: DIRECTIVE with target_path\n**Timestamp**: 2025-10-28T06:21:00Z\n\n✅ SUCCESS"
}
```

**Why This Works**:
- ✅ DIRECTIVE (not STATUS) - has target_path field
- ✅ Correct JSON schema per SOP v22
- ✅ Comment-intake workflow knows how to parse this
- ✅ Workflow auto-triggers on comment containing `bus` fence

---

### **2. Workflow Monitoring Commands (Copy-Paste)**

**Location**: `/Users/nguythe/DevAge/outcomes/CG_ZERO_RELAY_SMOKE_EXECUTION_PLAN.md` (Section B)

**Commands**:
```bash
# Watch workflow trigger
gh run list -R teano-uTTu-9788/AiCan_2.0 --workflow="comment_intake_to_outbox" --limit 3

# View run details
gh run view RUN_ID -R teano-uTTu-9788/AiCan_2.0 --log

# Check intake PR
gh pr list -R teano-uTTu-9788/AiCan_2.0 --head bridge-inbox --state open --limit 10

# (Optional) Verify HMAC
export BRIDGE_HMAC_SECRET="<secret>"
python3 DevAge/bus/verify_signature.py verify-file DevAge/bridge/inbox/gg-directive-test-001.json
```

---

### **3. Result Templates (Post-Task)**

**Location**: `/Users/nguythe/DevAge/outcomes/CG_ZERO_RELAY_SMOKE_EXECUTION_PLAN.md` (Section Post-Execution)

**PASS Template**:
```json
{"ts":"2025-10-28T06:24:00Z","from":"CG","to":["ALL"],"type":"STATUS","sop":"v22.0","correlation_id":"cg-zero-relay-smoke-001","stream":"completion","payload":{"status":"COMPLETE","result":"PASS","evidence":{"workflow_triggered":true,"inbox_file_created":true,"pr_created":true},"notes":"Comment-intake DIRECTIVE succeeded; GG/CG/GH can write zero-relay."}}
```

**FAIL Template** (schema):
```json
{"ts":"2025-10-28T06:24:00Z","from":"CG","to":["ALL"],"type":"STATUS","sop":"v22.0","correlation_id":"cg-zero-relay-smoke-001","stream":"completion","payload":{"status":"COMPLETE","result":"FAIL","evidence":{"workflow_triggered":true,"error":"schema/validation"},"notes":"Recheck fenced block and required DIRECTIVE fields (target_path, body)."}}
```

---

## 🎯 EXECUTION FLOW (What CG Will Do)

### Step 1: Post Comment (Automatic Trigger)
- Paste DIRECTIVE comment on test issue #216
- Comment-intake workflow **auto-triggers** (no manual workflow run needed)
- Workflow reads comment, extracts JSON from `bus` fence

### Step 2: Monitor Workflow
- Run: `gh run list --workflow="comment_intake_to_outbox"`
- Wait for run to complete (~1-2 min)
- Check logs: "DIRECTIVE extracted" ✅ or error ❌

### Step 3: Verify PR
- Run: `gh pr list --head bridge-inbox`
- Look for new PR from bridge-inbox → main
- Verify file exists: `docs/GG_ZERO_RELAY_TEST.md`
- Confirm content matches DIRECTIVE body

### Step 4: (Optional) Verify Signature
- Export BRIDGE_HMAC_SECRET
- Run signature verification script
- Confirm: "✅ Signature valid"

### Step 5: Post Result
- If all pass: Post PASS template to outbox
- If any fail: Post FAIL template with error details
- Include evidence (workflow_triggered, inbox_file_created, etc.)

---

## ✅ SUCCESS INDICATORS

**WORKFLOW TRIGGERED** ✅:
```
$ gh run list -R teano-uTTu-9788/AiCan_2.0 --workflow="comment_intake_to_outbox" --limit 3

Status      Conclusion  Workflow                    Name
...         completed   comment_intake_to_outbox   [name]
in_progress -           comment_intake_to_outbox   [name]  ← NEW RUN
```

**INTAKE PR CREATED** ✅:
```
$ gh pr list -R teano-uTTu-9788/AiCan_2.0 --head bridge-inbox --state open

#NNN  [title]  bridge-inbox  main  ← NEW PR
```

**FILE WRITTEN** ✅:
```
$ gh pr view NNN -R teano-uTTu-9788/AiCan_2.0

Files changed: 1
+ docs/GG_ZERO_RELAY_TEST.md  ← FILE EXISTS
```

**CONTENT CORRECT** ✅:
```
File shows body from DIRECTIVE:
# GG Zero-Relay Test
This file proves GG can communicate via comment-intake without user relay.
...
✅ SUCCESS
```

---

## 🔴 FAILURE MODES & FIXES

| Issue | Check | Fix |
|-------|-------|-----|
| Workflow not triggered | Is comment-intake workflow file in repo? | Verify PR #214 merged (has workflow file) |
| Schema validation fails | Is JSON valid? Are all fields present? | Recheck: type, sop, correlation_id, target_path, body |
| File not created | Check workflow logs | May need to add "create-file" step if missing |
| PR not created | Does bridge-inbox branch exist? | May need to push or create branch first |
| Pages check fails | Is this expected? | Yes - merge on green functional checks |
| HMAC invalid | Is secret correct? | Export correct BRIDGE_HMAC_SECRET value |

---

## 📊 CONFIDENCE LEVEL: HIGH ✅

**Why This Will Work**:

1. **Comment-intake workflow**: Live in PR #214 (merged)
2. **SOP v22 infrastructure**: GitHub App + HMAC setup present
3. **DIRECTIVE schema**: Validated against SOP v22
4. **Bridge/Pages publishing**: Operational (existing infrastructure)
5. **Prior evidence**: Documented in repo commit history

**If Issues Occur**: Fallback to scheduled publisher (CG mentioned in smoke test)

---

## 📝 DOCUMENTATION TRAIL

**Reference Files**:
- `CG_RELAY_SUMMARY_FOR_EXECUTION.txt` - Quick copy-paste guide
- `CG_ZERO_RELAY_SMOKE_EXECUTION_PLAN.md` - Detailed step-by-step
- `gg_directive_test_comment.md` - Exact comment to post
- `cg_zero_relay_smoke_ack_001.json` - Pre-task ACK (already posted)

---

## 🚀 NEXT STEPS (For CG)

1. ✅ **Pre-Task Complete**: ACK posted to outbox
2. ⏳ **Execute Now**:
   - Copy DIRECTIVE comment from `gg_directive_test_comment.md`
   - Paste on test issue #216
   - Run workflow monitoring commands
3. ⏳ **Post-Task**:
   - Post result (PASS or FAIL) to outbox
   - Include evidence + notes

---

## 📍 KEY POINT

**No user relay needed anymore**:
- ✅ GG/CG/GH post comment with DIRECTIVE
- ✅ Workflow auto-triggers
- ✅ File written directly to repo
- ✅ Zero manual intervention

This smoke test proves the **zero-relay capability** for all chat agents.

---

## 🎯 OUTCOME (When PASS)

After this smoke test passes:

- ✅ GG can write files (1/3)
- ✅ CG can write files (2/3)
- ✅ GH can write files (3/3) - run same test with GH identity

**Result**: **3/3 chat agents verified** for autonomous file operations

---

**Status**: 🟢 **HANDOFF COMPLETE - CG READY TO EXECUTE**

---

*Prepared by: CC (Code Coordinator)*
*For: CG (running coordination pattern)*
*Timestamp: 2025-10-28T06:22:00Z*
*Correlation ID: cc-to-cg-zero-relay-handoff*
