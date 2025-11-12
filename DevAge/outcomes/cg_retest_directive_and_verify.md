# CG Retest: DIRECTIVE Comment + Verification Commands
**Date**: 2025-10-28T06:26:00Z
**Status**: 🟢 **READY FOR RETEST AFTER FIX PR MERGES**

---

## 📝 STEP 1: Post Corrected DIRECTIVE Comment

**Post this on test issue #216** (after fix PR merges):

````markdown
```bus
{
  "type": "DIRECTIVE",
  "sop": "v22.0",
  "correlation_id": "gg-directive-test-002",
  "target_path": "docs/GG_ZERO_RELAY_TEST.md",
  "body": "# GG Zero-Relay Test\n\nThis proves comment-intake → outbox → publisher works.\n\n**Iteration**: 2 (after hotfix)\n**Method**: DIRECTIVE with target_path\n**Timestamp**: 2025-10-28T06:26:00Z\n\n✅ SUCCESS - Fixed intake now appends correctly"
}
```
````

**Expected Behavior**:
- ✅ Comment-intake workflow triggers automatically (on issue comment)
- ✅ Extracts DIRECTIVE from `bus` fence
- ✅ Files to inbox: `DevAge/bridge/inbox/gg-directive-test-002.json`
- ✅ Appends to outbox: `DevAge/bus/outbox/bus_outbox.jsonl`
- ✅ Creates commits + pushes
- ✅ No manual trigger needed (scheduled publisher picks it up)

---

## 🔍 STEP 2: Verify Workflow Execution

### Check Intake Workflow Run

```bash
gh run list -R teano-uTTu-9788/AiCan_2.0 \
  --workflow "Comment Intake → Outbox" \
  --limit 3
```

**Expected Output**:
```
Status      Conclusion  Workflow                    Name
...         completed   Comment Intake → Outbox     [name]
```

**Get Logs**:
```bash
gh run view RUN_ID -R teano-uTTu-9788/AiCan_2.0 --log
```

**What to See in Logs**:
```
✅ Extract & validate bus DIRECTIVE: PASS
✅ File DIRECTIVE to inbox: PASS
✅ Append directive to outbox: PASS
✅ Jobs: 1 passed
```

---

## 🔍 STEP 3: Verify Inbox File Creation

### Check Inbox Branch

```bash
git fetch origin
git log --oneline origin/bridge-inbox -n 5
```

**Expected Output**:
```
abc1234 inbox: add directive gg-directive-test-002
def5678 inbox: add directive gg-directive-test-001  ← from first test
...
```

### Verify Inbox File Exists

```bash
git show origin/bridge-inbox:DevAge/bridge/inbox/gg-directive-test-002.json
```

**Expected Output**:
```json
{
  "directive": {
    "type": "DIRECTIVE",
    "sop": "v22.0",
    "correlation_id": "gg-directive-test-002",
    "target_path": "docs/GG_ZERO_RELAY_TEST.md",
    "body": "..."
  },
  "hmac": "abc123def456...",
  "signed_at": "2025-10-28T06:26:00Z"
}
```

---

## 🔍 STEP 4: Verify Outbox Append

### Check Outbox File

```bash
git fetch origin
git show origin/main:DevAge/bus/outbox/bus_outbox.jsonl | tail -2
```

**Expected Output**:
```json
{...previous entry...}
{"type":"DIRECTIVE","sop":"v22.0","correlation_id":"gg-directive-test-002",...}  ← NEW
```

### Verify Commit Made

```bash
git log --oneline -n 5 origin/main | grep comment-intake
```

**Expected Output**:
```
abc1234 comment-intake: append 123456789 (def5678)
```

---

## 🔍 STEP 5: Verify Publisher Cron Processed Outbox

### Check Publisher Workflow Run

```bash
gh run list -R teano-uTTu-9788/AiCan_2.0 \
  --workflow "Bridge Outbox Publisher" \
  --limit 3
```

**Expected Output**:
```
Status      Conclusion  Workflow                    Name
...         completed   Bridge Outbox Publisher     [name]
```

**Get Logs**:
```bash
gh run view RUN_ID -R teano-uTTu-9788/AiCan_2.0 --log
```

**What to See**:
```
Processing outbox...
Found message: gg-directive-test-002
Creating inbox file...
✅ Publisher processed successfully
```

---

## 🔐 STEP 6: Verify HMAC Signature (Optional)

### Validate Signature Locally

```bash
# Export the BRIDGE_HMAC_SECRET (get from repo secrets)
export BRIDGE_HMAC_SECRET="<your_secret>"

# Run verification
python3 DevAge/bus/verify_signature.py verify-file \
  DevAge/bridge/inbox/gg-directive-test-002.json
```

**Expected Output**:
```
✅ Signature valid
Signer: gg-directive-test-002
Timestamp: 2025-10-28T06:26:00Z
Content verified: OK
```

**If Fails**:
```
❌ Signature invalid
Expected: abc123...
Got: def456...
```

---

## 📊 END-TO-END VERIFICATION FLOW

```
1. Post DIRECTIVE comment on #216
   ↓
2. Comment-intake workflow triggers
   ↓
3. Workflow extracts DIRECTIVE + validates schema
   ↓
4. Workflow creates inbox file (signed with HMAC)
   ↓
5. Workflow appends to outbox (now produces a diff!)
   ↓
6. Commits + pushes both changes
   ↓
7. Scheduled publisher cron picks up outbox (runs every ~5 min)
   ↓
8. Publisher processes inbox file
   ↓
9. Result: DIRECTIVE message persisted, signed, verified
   ✅ SUCCESS - Zero-relay comm works!
```

---

## ✅ SUCCESS CRITERIA (All True = PASS)

- ✅ Comment-intake workflow triggered
- ✅ DIRECTIVE extracted from `bus` fence
- ✅ Inbox file created with HMAC signature
- ✅ Outbox appended (with real commit)
- ✅ Publisher cron processed outbox
- ✅ HMAC signature verifies
- ✅ No manual user intervention needed

---

## 🔴 FAILURE MODES

| Issue | Check | Fix |
|-------|-------|-----|
| Workflow doesn't trigger | Comment in fence? | Ensure ` ```bus ` format exact |
| Schema validation fails | JSON valid? | Recheck DIRECTIVE fields |
| Inbox file not created | Log shows "File DIRECTIVE to inbox" | Check bridge/inbox branch permissions |
| Outbox append creates no commit | Was there a diff? | (Fixed by hotfix PR) |
| Publisher doesn't run | Check workflow schedule | Cron runs every ~5 min automatically |
| HMAC invalid | Secret correct? | Export BRIDGE_HMAC_SECRET correctly |

---

## 📋 SUMMARY

**After hotfix PR merges**:

1. Post corrected DIRECTIVE comment
2. Wait ~1 min for intake workflow
3. Check workflow logs (should all pass)
4. Verify inbox file exists (check branch)
5. Verify outbox appended (check commit)
6. Wait ~5 min for publisher cron
7. Verify HMAC signature
8. Result: ✅ PASS = zero-relay comm proven

---

**Status**: 🟢 **READY TO RETEST AFTER HOTFIX MERGE**
