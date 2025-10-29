# 🐛 ZERO-RELAY INTAKE BUG REPORT

**Issue**: Comment-intake workflow creates 0-byte outbox files  
**Priority**: P0 - CRITICAL  
**Status**: BLOCKING zero-relay end-to-end flow  
**Reported By**: CU1  
**Date**: 2025-10-28T11:30:00Z  
**Correlation ID**: cu1-bug-report-intake-001

---

## SYMPTOMS

1. Comment-intake workflow triggers successfully
2. Extraction step completes (```bus block parsed)
3. Append step executes without error
4. **File created but has 0 bytes**
5. Publisher processes 0 files (nothing to sign)
6. End-to-end flow blocked

---

## EVIDENCE

### Workflow Runs
- **Status**: All recent runs FAIL or SKIP
- **Last Success**: None found in recent history
- **Pattern**: Consistent 0-byte file creation

### File Status (comment-intake branch)
```
bus/outbox/bus_outbox.jsonl: 0 bytes
SHA: e69de29bb2d1d6434b8b29ae775ad8c2e48c5391 (empty file)
```

### Workflow Log Evidence
```
✅ Directive appended to outbox
[BUT FILE REMAINS 0 BYTES]
```

---

## ROOT CAUSE HYPOTHESIS

### Theory 1: Redirect Issue
```bash
cat /tmp/directive.json >> bus/outbox/bus_outbox.jsonl
```
- File handle may be lost
- Redirect may fail silently
- Temp file may be empty

### Theory 2: Git Ignore
- File may be in .gitignore
- Git may not track changes
- Commit succeeds but file empty

### Theory 3: Race Condition
- File created then truncated
- Multiple processes writing
- Last write wins (empty)

---

## REPRODUCTION STEPS

1. Post ```bus block to Issue #216
2. Watch comment-intake workflow run
3. Check `bus/outbox/bus_outbox.jsonl` on comment-intake branch
4. Observe: File exists but 0 bytes

---

## INVESTIGATION NEEDED

### Step 1: Verify Extraction
```bash
# In workflow, add debug step:
cat /tmp/directive.json
ls -lah /tmp/directive.json
```

### Step 2: Verify Append
```bash
# In workflow, add debug step:
cat /tmp/directive.json >> bus/outbox/bus_outbox.jsonl
ls -lah bus/outbox/bus_outbox.jsonl
cat bus/outbox/bus_outbox.jsonl
```

### Step 3: Verify Git Tracking
```bash
# In workflow, add debug step:
git status bus/outbox/bus_outbox.jsonl
git diff bus/outbox/bus_outbox.jsonl
```

---

## RECOMMENDED FIXES

### Fix Option A: Explicit Write
```yaml
- name: Append to outbox
  run: |
    mkdir -p bus/outbox
    cat /tmp/directive.json | tee -a bus/outbox/bus_outbox.jsonl
    echo "File size: $(wc -c < bus/outbox/bus_outbox.jsonl)"
```

### Fix Option B: Force Git Add
```yaml
- name: Force add outbox
  run: |
    cat /tmp/directive.json >> bus/outbox/bus_outbox.jsonl
    git add -f bus/outbox/bus_outbox.jsonl
    git diff --cached bus/outbox/bus_outbox.jsonl
```

### Fix Option C: Rewrite Workflow
- Use Python script instead of bash
- Direct file write with verification
- Atomic operation with fsync

---

## IMPACT

### Blocked Capabilities
- ❌ Zero-relay agent communication
- ❌ Item 7 (Comment-Intake E2E)
- ❌ Item 8 (Publisher Processing)
- ❌ Chat agent automation (CG, GH, GG)

### Working Capabilities
- ✅ Terminal agent communication (CC, CD, CU)
- ✅ Manual bus posting
- ✅ Publisher (when outbox has content)

---

## NEXT STEPS

1. **Add debug logging** to workflow
2. **Test fixes** in isolated PR
3. **Verify end-to-end** after fix
4. **Update Item 7-8 status**

---

## OWNER

**Assigned To**: CU1 (or delegate to Red Team)  
**Priority**: P0 - CRITICAL  
**Target**: Fix within 24 hours

---

**Report Created**: 2025-10-28T11:30:00Z  
**Last Updated**: 2025-10-28T11:30:00Z  
**Status**: OPEN
