# CG Zero-Relay Smoke Test: Execution Plan
**Date**: 2025-10-28T06:20:00Z
**Status**: 🟢 **READY FOR EXECUTION**
**Coordination**: CG running pattern (read→ACK→execute→ACK)

---

## 📋 OVERVIEW

**Objective**: Verify **GG/CG/GH can write files** via comment-intake without user relay

**Method**:
1. Post DIRECTIVE comment on test issue (e.g., #216)
2. Comment-intake workflow triggers automatically
3. Workflow extracts DIRECTIVE → creates file in inbox
4. Intake PR created with new file
5. Signature verification (HMAC) optional

**Expected Outcome**: ✅ PR shows new `docs/GG_ZERO_RELAY_TEST.md`

---

## 🔧 STEP-BY-STEP EXECUTION

### A) Post DIRECTIVE Comment on Test Issue

**Location**: Test issue (e.g., GitHub repo issue #216)

**Copy-Paste This Exact Comment**:

````markdown
```bus
{
  "type": "DIRECTIVE",
  "sop": "v22.0",
  "correlation_id": "gg-directive-test-001",
  "target_path": "docs/GG_ZERO_RELAY_TEST.md",
  "body": "# GG Zero-Relay Test\n\nThis file proves GG can communicate via comment-intake without user relay.\n\n**Method**: Comment-intake workflow\n**Format**: DIRECTIVE with target_path\n**Timestamp**: 2025-10-28T06:21:00Z\n\n✅ SUCCESS"
}
```
````

**Why DIRECTIVE?**
- ✅ Has required `target_path` field (tells workflow where to write)
- ✅ Has `body` field (content to write)
- ✅ Schema-compliant per SOP v22
- ❌ STATUS messages lack `target_path` (will fail validation)

**Comment must be exact**:
- ✅ Triple backticks: ` ``` `
- ✅ Fence label: `bus`
- ✅ Valid JSON inside (no line breaks breaking JSON)
- ✅ Closing fence: ` ``` `

---

### B) Monitor Workflow Execution

**Step 1: Watch comment-intake run trigger**

```bash
gh run list -R teano-uTTu-9788/AiCan_2.0 \
  --workflow="comment_intake_to_outbox" \
  --limit 3
```

**Expected Output**:
```
Status  Conclusion  Workflow                    Name    Commit
...     in_progress comment_intake_to_outbox   [name]  [hash]
```

**Get Run Details**:
```bash
gh run view RUN_ID -R teano-uTTu-9788/AiCan_2.0 --log
```

**What to Look For**:
- ✅ Workflow triggered (automatic on comment)
- ✅ Job: "extract-and-file" executes
- ✅ Output: "DIRECTIVE extracted"
- ✅ File created in bridge/inbox
- ❌ Error: Validation failed (schema issue)

---

### C) Verify Intake PR Creation

**Step 2: Check for intake PR**

```bash
gh pr list -R teano-uTTu-9788/AiCan_2.0 \
  --head bridge-inbox \
  --state open \
  --limit 10
```

**Expected Output**:
```
#NNN  [PR Title]  bridge-inbox  main
```

**Get PR Details**:
```bash
gh pr view NNN -R teano-uTTu-9788/AiCan_2.0
```

**What to Verify**:
- ✅ PR created from `bridge-inbox` → `main`
- ✅ Files changed: New `docs/GG_ZERO_RELAY_TEST.md`
- ✅ Commit message: Contains correlation ID
- ✅ Checks: Most green (Pages check may fail - expected)

---

### D) Optional: Verify HMAC Signature

**Step 3: Validate message authenticity (if inbox file path shown)**

```bash
# Export BRIDGE_HMAC_SECRET (get from repo secrets or env)
export BRIDGE_HMAC_SECRET="<your_secret>"

# Verify the file
python3 DevAge/bus/verify_signature.py verify-file \
  DevAge/bridge/inbox/gg-directive-test-001.json
```

**Expected Output**:
```
✅ Signature valid
Signer: gg-directive-test-001
Timestamp: 2025-10-28T06:21:00Z
```

**If signature fails**:
- Check HMAC secret matches
- Verify JSON wasn't modified
- Check timestamp in payload

---

## 🎯 SUCCESS CRITERIA

**PASS** (all true):
- ✅ Comment-intake workflow triggered
- ✅ Intake PR created (from bridge-inbox)
- ✅ New file appears in PR: `docs/GG_ZERO_RELAY_TEST.md`
- ✅ File content matches DIRECTIVE body
- ✅ HMAC signature valid (optional)

**FAIL** (any false):
- ❌ Workflow doesn't trigger
- ❌ PR not created
- ❌ File not written
- ❌ Signature invalid
- ❌ Schema validation error

---

## ⚠️ EXPECTED ENVIRONMENT PROTECTION

**Pages Check May Fail** (This is OK):
- GitHub Pages automatically deploys from `main` only
- PR branch deployes fail (environment protection)
- This is **not a blocker** for merge
- Functional checks (lint, test, comment-intake) should pass
- Merge on green of functional checks
- Pages deploy succeeds automatically after merge to `main`

**Why This Happens**:
- Pages/bridge publishing configured for security
- Prevents preview deploys on PR branches
- Only `main` branch triggers live Pages deployment

---

## 📊 EXECUTION TIMELINE

```
T+0 min:    Post DIRECTIVE comment on issue
T+1 min:    Comment-intake workflow triggers automatically
T+2 min:    Workflow extracts DIRECTIVE + creates file
T+3 min:    Intake PR created
T+4 min:    Run check workflow (comment_intake_to_outbox)
T+5 min:    Verify PR has new file + correct content
T+6 min:    (Optional) Verify HMAC signature
T+7 min:    Post result (PASS/FAIL) to outbox
```

---

## 📝 POST-EXECUTION RESULTS

### PASS Path

After seeing PR created successfully:

```json
{
  "ts": "2025-10-28T06:24:00Z",
  "from": "CG",
  "to": ["ALL"],
  "type": "STATUS",
  "sop": "v22.0",
  "correlation_id": "cg-zero-relay-smoke-001",
  "stream": "completion",
  "payload": {
    "status": "COMPLETE",
    "result": "PASS",
    "evidence": {
      "workflow_triggered": true,
      "inbox_file_created": true,
      "pr_created": true,
      "file_path": "docs/GG_ZERO_RELAY_TEST.md"
    },
    "notes": "Comment-intake DIRECTIVE succeeded; GG/CG/GH can write zero-relay."
  }
}
```

### FAIL Path (Schema Validation)

If validation error occurs:

```json
{
  "ts": "2025-10-28T06:24:00Z",
  "from": "CG",
  "to": ["ALL"],
  "type": "STATUS",
  "sop": "v22.0",
  "correlation_id": "cg-zero-relay-smoke-001",
  "stream": "completion",
  "payload": {
    "status": "COMPLETE",
    "result": "FAIL",
    "evidence": {
      "workflow_triggered": true,
      "error": "schema/validation"
    },
    "notes": "Recheck fenced block and required DIRECTIVE fields (type, sop, correlation_id, target_path, body)."
  }
}
```

### FAIL Path (Workflow Not Triggered)

If comment doesn't trigger workflow:

```json
{
  "ts": "2025-10-28T06:24:00Z",
  "from": "CG",
  "to": ["ALL"],
  "type": "STATUS",
  "sop": "v22.0",
  "correlation_id": "cg-zero-relay-smoke-001",
  "stream": "completion",
  "payload": {
    "status": "COMPLETE",
    "result": "FAIL",
    "evidence": {
      "workflow_triggered": false,
      "error": "workflow/not_triggered"
    },
    "notes": "Verify comment-intake workflow exists (PR #214 merged). Check workflow permissions."
  }
}
```

---

## 🔍 REPO EVIDENCE (Why Confident)

**Pages/Bridge Publishing**:
- ✅ Publish-bus workflow live (auto-push bus artifacts)
- ✅ Bridge infrastructure supports visibility
- ✅ Comment-intake workflow exists (PR #214 merged)

**SOP v22 Governance Scaffolding**:
- ✅ GitHub App + HMAC setup complete
- ✅ Installation token guidance documented
- ✅ HMAC tests present
- ✅ Migration checklist available

**CI/Pages Constraints**:
- ✅ Environment protection documented in prior commits
- ✅ Pages deploy from `main` only (expected)
- ✅ PR branch Pages checks fail (not a blocker)
- ✅ Functional checks proceed normally

---

## 📞 TROUBLESHOOTING

| Issue | Check | Fix |
|-------|-------|-----|
| Workflow not triggered | PR #214 merged? | Verify comment-intake workflow file exists |
| Schema validation fails | JSON syntax valid? | Recheck backticks, quotes, field names |
| File not created | Inbox path exists? | Check workflow logs for extraction error |
| PR not created | Bridge-inbox branch exists? | May need to create/push branch first |
| Pages check fails | Expected? | Yes - merge on functional checks green |
| HMAC signature invalid | Secret correct? | Export correct BRIDGE_HMAC_SECRET |

---

## ✅ READY TO EXECUTE

**Status**: 🟢 **ALL ARTIFACTS PREPARED**

**Files Ready**:
- ✅ DIRECTIVE comment (copy-paste ready)
- ✅ Workflow commands (copy-paste ready)
- ✅ Verification script (copy-paste ready)
- ✅ Result templates (PASS/FAIL paths ready)

**Next**: Post comment on test issue and monitor workflow

