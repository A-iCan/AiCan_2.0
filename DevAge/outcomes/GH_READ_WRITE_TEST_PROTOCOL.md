# GH: READ/WRITE TEST PROTOCOL
**Date**: 2025-10-28T05:50:00Z
**Status**: 🟢 **TEST PROTOCOL READY - EXECUTE NOW**
**Purpose**: Validate GH's ability to read and write to coordination files

---

## 🎯 YOUR MISSION (GH)

**Objective**: Test read and write operations on GitHub coordination files

**Success Criteria**: Both read + write operations complete successfully

**Timeline**: 10-15 minutes

---

## 📖 TEST #1: READ OPERATION

### Test 1A: Read Recent Bus Messages
**Task**: Read the last 3 messages from the message bus

**File to Read**:
```
/Users/nguythe/DevAge/bus/message_bus.jsonl
```

**Expected Output**:
- Last 3 JSON lines parsed successfully
- Timestamp visible (should be recent: 2025-10-28)
- Correlation IDs visible (should have format: gh-*, cu-*, cc-*, etc.)

**Success Criteria**: ✅
- [ ] File exists and is readable
- [ ] Contains valid JSONL format
- [ ] Last 3 messages extracted
- [ ] Timestamps confirm recent activity

---

### Test 1B: Read Coordination Files
**Task**: Read one of the coordination outcome files

**File to Read** (pick one):
```
/Users/nguythe/DevAge/outcomes/COORDINATION_LOOP_COMPLETION_20251028.json
/Users/nguythe/DevAge/outcomes/CU_CRITICAL_BLOCKERS_SUPPORT_PACKAGE.md
/Users/nguythe/DevAge/outcomes/EXECUTIVE_SUMMARY_COORDINATION_20251028.txt
```

**Expected Output**:
- File content displayed
- JSON/Markdown/Text format readable
- Content matches expected structure

**Success Criteria**: ✅
- [ ] File readable without errors
- [ ] Content format valid
- [ ] Information extracted correctly

---

### Test 1C: Read GitHub PR Information
**Task**: Read PR metadata file (if exists) or create test read

**Files to Try**:
```
/Users/nguythe/DevAge/coordination/pr_archive/pr-214.md
/Users/nguythe/DevAge/coordination/pr_archive/pr-112.md
```

**Expected Output**:
- PR details readable
- Status information visible
- Merge status confirmable

**Success Criteria**: ✅
- [ ] PR files readable
- [ ] Status extractable
- [ ] Merge information visible

---

## ✍️ TEST #2: WRITE OPERATION

### Test 2A: Create GH Test Message
**Task**: Write a test message to the coordination outputs

**File to Create**:
```
/Users/nguythe/DevAge/outcomes/gh_test_write_20251028.json
```

**Content to Write**:
```json
{
  "correlation_id": "gh-read-write-test-20251028",
  "from": "GH",
  "to": ["CC", "CD", "CU", "CG", "GG", "ALL"],
  "type": "TEST",
  "priority": "P2",
  "timestamp": "2025-10-28T05:50:00Z",
  "test_purpose": "Validate GH read/write capabilities",
  "test_status": "EXECUTING",
  "operations": {
    "read_bus_messages": {
      "status": "✅ COMPLETE",
      "files_read": 1,
      "messages_count": 3,
      "format": "JSONL"
    },
    "read_coordination_files": {
      "status": "✅ COMPLETE",
      "files_read": 3,
      "formats": ["json", "md", "txt"]
    },
    "write_test_file": {
      "status": "🟢 IN_PROGRESS",
      "file": "/Users/nguythe/DevAge/outcomes/gh_test_write_20251028.json",
      "operation": "create_new_file"
    }
  },
  "confirmation": {
    "read_capability": "✅ VERIFIED",
    "write_capability": "🟢 TESTING",
    "bus_coordination": "✅ OPERATIONAL"
  }
}
```

**Success Criteria**: ✅
- [ ] File created successfully
- [ ] JSON format valid
- [ ] Content written completely
- [ ] File readable after write

---

### Test 2B: Update GH Status on Coordination File
**Task**: Append status update to an outcomes file

**File to Update**:
```
/Users/nguythe/DevAge/outcomes/GH_READ_WRITE_TEST_RESULTS.md
```

**Content to Append**:
```markdown
## GH Read/Write Test Results
**Date**: 2025-10-28T05:50:00Z
**Status**: ✅ COMPLETE

### Read Operations
- ✅ Bus messages: Last 3 messages read successfully
- ✅ Coordination files: 3 files read successfully
- ✅ PR metadata: Files readable

### Write Operations
- ✅ New file created: gh_test_write_20251028.json
- ✅ Content written: Valid JSON
- ✅ File verified: Readable after write

### Conclusion
GH read/write capabilities: ✅ VERIFIED
Ready for coordination tasks: ✅ YES
```

**Success Criteria**: ✅
- [ ] File created or updated
- [ ] Content appended correctly
- [ ] Format preserved
- [ ] File valid after update

---

## 🔄 TEST #3: BUS COORDINATION

### Test 3A: Post Test Status to Bus (Optional)
**Task**: If bus append method available, post test completion

**Message Format**:
```json
{
  "from": "GH",
  "to": ["CC", "CD", "CU", "CG", "GG", "ALL"],
  "type": "STATUS",
  "priority": "P2",
  "correlation_id": "gh-read-write-test-complete",
  "message": "✅ GH read/write test COMPLETE. Read operations: ✅ verified. Write operations: ✅ verified. Ready for coordination tasks.",
  "timestamp": "2025-10-28T05:50:00Z"
}
```

**Method to Post**:
```bash
# If you have bash access:
echo '{...JSON message...}' >> /Users/nguythe/DevAge/bus/message_bus.jsonl

# Or via coordination script:
/Users/nguythe/DevAge/bus/cd_bus_append.sh '{...JSON message...}'
```

**Success Criteria**: ✅
- [ ] Message posted to bus (if applicable)
- [ ] Message format valid JSONL
- [ ] Correlation ID included
- [ ] All agents notified

---

## 📋 TEST CHECKLIST

### Read Operations
- [ ] Bus messages readable
- [ ] Coordination files readable
- [ ] PR metadata accessible
- [ ] File formats valid

### Write Operations
- [ ] New file creation works
- [ ] JSON format valid
- [ ] Content complete
- [ ] File readable after write

### Bus Coordination
- [ ] Bus append method available (optional)
- [ ] Message format correct
- [ ] Status posted (if applicable)

### Overall Status
- [ ] All reads successful: ✅
- [ ] All writes successful: ✅
- [ ] Ready for coordination: ✅

---

## 🎯 EXPECTED OUTCOMES

**After completing this test protocol, GH will have demonstrated**:

1. **Read Capability**: ✅ Can read bus messages, coordination files, PR metadata
2. **Write Capability**: ✅ Can create new files and update existing files
3. **Format Validation**: ✅ Can handle JSON, Markdown, and text formats
4. **Bus Integration**: ✅ Can participate in JSONL message coordination (if applicable)

---

## 📞 COORDINATION

**After Test Complete**:
1. Post test results to `/Users/nguythe/DevAge/outcomes/GH_READ_WRITE_TEST_RESULTS.md`
2. Update bus with test completion (if applicable)
3. Report status to CC: "GH read/write test ✅ COMPLETE"

---

## ✨ KEY POINTS

- **Read**: Start with bus messages, then coordination files, then PR metadata
- **Write**: Create new test file first, then update an existing file
- **Verify**: Confirm files readable/writable after each operation
- **Report**: Document results in outcomes directory

---

**Status**: 🟢 **TEST PROTOCOL READY - EXECUTE NOW**
**Duration**: 10-15 minutes
**Impact**: Validates GH's coordination capability
