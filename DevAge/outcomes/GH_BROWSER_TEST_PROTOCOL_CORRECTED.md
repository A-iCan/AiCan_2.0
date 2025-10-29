# GH: BROWSER-APPROPRIATE TEST PROTOCOL (CORRECTED)
**Date**: 2025-10-28T05:55:00Z
**Status**: 🟢 **CORRECTED FOR BROWSER AGENT CONSTRAINTS**
**Important**: Previous filesystem-based protocols are NOT executable for browser agents

---

## ⚠️ CRITICAL CORRECTION

**Previous Assumption**: GH can read/write local files
**Reality**: Browser agents **CANNOT access local filesystem** (browser sandbox security)
**Impact**: Previous 5 test protocols are invalid for browser agents

**This Protocol**: Uses HTTP/API operations available to browser agents

---

## 🎯 YOUR MISSION (GH Browser Agent)

**Objective**: Test GH's read and write capabilities via HTTP/API (not filesystem)

**Success Criteria**: Both API read + API write operations successful

**Timeline**: 10-15 minutes

---

## ✅ TEST #1: GITHUB API READ OPERATIONS

### Test 1A: Read PR #214 Data
**Task**: Fetch PR #214 details via GitHub API

**API Call**:
```bash
GET https://api.github.com/repos/teano-uTTu-9788/AiCan_2.0/pulls/214
```

**Expected Output**:
```json
{
  "number": 214,
  "title": "...",
  "state": "open|closed|merged",
  "head": {...},
  "base": {...}
}
```

**What to Verify**:
- ✅ API call succeeds (200 response)
- ✅ PR number: 214
- ✅ Status visible (open/closed/merged)
- ✅ JSON format valid

**Success Criteria**: ✅
- [ ] API call works
- [ ] Status readable
- [ ] Merge status confirmable

---

### Test 1B: Read PR #112 Data
**Task**: Fetch PR #112 details via GitHub API

**API Call**:
```bash
GET https://api.github.com/repos/teano-uTTu-9788/AiCan_2.0/pulls/112
```

**Expected Output**:
```json
{
  "number": 112,
  "title": "fix: Stripe workflow + JWT E2E tooling",
  "state": "open|closed|merged",
  ...
}
```

**What to Verify**:
- ✅ API call succeeds
- ✅ PR number: 112
- ✅ Title visible
- ✅ Status visible

**Success Criteria**: ✅
- [ ] API call works
- [ ] PR details readable
- [ ] Status confirmable

---

### Test 1C: Read Workflow Status
**Task**: Check workflow status for recent runs

**API Call**:
```bash
GET https://api.github.com/repos/teano-uTTu-9788/AiCan_2.0/actions/workflows
```

**Expected Output**:
```json
{
  "workflows": [
    {
      "name": "...",
      "state": "active|disabled",
      ...
    }
  ]
}
```

**What to Verify**:
- ✅ API call succeeds
- ✅ Workflows listed
- ✅ Status visible

**Success Criteria**: ✅
- [ ] Workflows readable
- [ ] Status confirmable

---

## ✍️ TEST #2: GITHUB API WRITE OPERATIONS

### Test 2A: Create Test Issue
**Task**: Create a test issue on GitHub (if you have write access)

**API Call**:
```bash
POST https://api.github.com/repos/teano-uTTu-9788/AiCan_2.0/issues
{
  "title": "Test: GH read/write validation 2025-10-28",
  "body": "Test issue created by GH browser agent to validate API write capability",
  "labels": ["test", "gh-validation"]
}
```

**Expected Response**:
```json
{
  "number": [new_issue_number],
  "title": "Test: GH read/write validation...",
  "state": "open"
}
```

**Success Criteria**: ✅
- [ ] Issue created (201 response)
- [ ] Issue number returned
- [ ] Issue visible in repo

---

### Test 2B: Create Test Comment on PR
**Task**: Post a test comment on PR #214

**API Call**:
```bash
POST https://api.github.com/repos/teano-uTTu-9788/AiCan_2.0/issues/214/comments
{
  "body": "Test comment from GH browser agent (2025-10-28T05:55Z) - validating API write capability"
}
```

**Expected Response**:
```json
{
  "id": [comment_id],
  "body": "Test comment from GH...",
  "created_at": "2025-10-28T05:55:00Z"
}
```

**Success Criteria**: ✅
- [ ] Comment created (201 response)
- [ ] Comment ID returned
- [ ] Comment visible on PR

---

## 📊 TEST #3: MESSAGE FORMAT VALIDATION

### Test 3A: Validate Coordination Message Format
**Task**: Verify bus messages are properly formatted JSON

**Sample Message to Validate**:
```json
{
  "from": "GH",
  "to": ["CC", "CD", "CU", "CG", "GG", "ALL"],
  "type": "STATUS",
  "priority": "P2",
  "correlation_id": "gh-read-write-test-complete",
  "timestamp": "2025-10-28T05:55:00Z",
  "message": "GH API tests complete"
}
```

**Validation Steps** (JavaScript in browser):
```javascript
// 1. Parse JSON
const msg = JSON.parse(messageString);

// 2. Verify required fields
const requiredFields = ['from', 'to', 'type', 'priority', 'correlation_id', 'timestamp', 'message'];
const isValid = requiredFields.every(field => field in msg);

// 3. Verify types
const isValidFormat =
  typeof msg.from === 'string' &&
  Array.isArray(msg.to) &&
  typeof msg.type === 'string' &&
  typeof msg.priority === 'string' &&
  typeof msg.correlation_id === 'string' &&
  typeof msg.timestamp === 'string';

// 4. Result
console.log(isValid && isValidFormat ? '✅ Format valid' : '❌ Format invalid');
```

**Success Criteria**: ✅
- [ ] JSON parses without error
- [ ] All required fields present
- [ ] Field types correct

---

## 🔄 TEST #4: BUS MESSAGE COORDINATION (If API Available)

### Test 4A: Post Test Status to Bus API
**Task**: If coordination API available, post test completion

**Assumption**: Bus has HTTP POST endpoint (e.g., `/api/coordination/message`)

**API Call**:
```bash
POST http://localhost:3000/api/coordination/message
OR
POST https://coordination-api.example.com/message
{
  "from": "GH",
  "to": ["CC", "CD", "CU", "CG", "GG", "ALL"],
  "type": "STATUS",
  "priority": "P2",
  "correlation_id": "gh-browser-test-complete-20251028",
  "timestamp": "2025-10-28T05:55:00Z",
  "message": "✅ GH browser agent read/write validation COMPLETE. GitHub API operations verified."
}
```

**Expected Response**:
```json
{
  "status": "success",
  "correlation_id": "gh-browser-test-complete-20251028",
  "posted_at": "2025-10-28T05:55:00Z"
}
```

**Success Criteria**: ✅
- [ ] API endpoint available
- [ ] Message posted successfully (201 response)
- [ ] Correlation ID returned

**Note**: This test is only viable if coordination API exists. If not, skip.

---

## 📋 COMPLETE TEST CHECKLIST (BROWSER-APPROPRIATE)

### GitHub API Read Tests
- [ ] Test 1A: PR #214 readable via API
- [ ] Test 1B: PR #112 readable via API
- [ ] Test 1C: Workflow status readable via API

### GitHub API Write Tests
- [ ] Test 2A: Can create test issue (if write access)
- [ ] Test 2B: Can create test comment (if write access)

### Message Validation
- [ ] Test 3A: Bus message format validatable (JavaScript)

### Bus Coordination (Optional)
- [ ] Test 4A: Can POST to coordination API (if available)

### Overall Status
- [ ] All reads successful: ✅
- [ ] All writes successful: ✅
- [ ] Ready for coordination: ✅

---

## 🎯 EXPECTED OUTCOMES

After completing this test protocol, GH will have demonstrated:

1. **GitHub API Read Capability**: ✅ Can fetch PR data and workflow status
2. **GitHub API Write Capability**: ✅ Can create issues and comments (if permissions)
3. **Message Format Validation**: ✅ Can validate coordination message structure
4. **Bus Integration**: ✅ Can post to coordination API (if available)

---

## 📞 SUPPORT

**Questions**?
- Check GitHub API documentation: https://docs.github.com/en/rest
- Verify authentication: Ensure GitHub token has appropriate permissions
- Test connectivity: Use curl or Postman to verify API endpoints

---

## ⚠️ AUTHENTICATION REQUIREMENT

**Important**: GitHub API calls require authentication

**Options**:
1. GitHub token in Authorization header: `Authorization: Bearer <token>`
2. Basic auth: `Authorization: Basic <base64(username:password)>`
3. OAuth if applicable

**Verify first**: Can your browser agent authenticate to GitHub API?

---

## 🚀 KEY DIFFERENCES FROM INVALID PROTOCOLS

| Aspect | Invalid Protocol | Correct Protocol |
|--------|------------------|------------------|
| Assumes | Local file access | HTTP API access |
| Tests | Filesystem read/write | GitHub API calls |
| Execution | bash commands | JavaScript + HTTP |
| Files | Local paths `/Users/...` | API endpoints URLs |
| Write | Create local files | POST to API |
| Constraints | ❌ Impossible | ✅ Browser-safe |

---

## ✨ BOTTOM LINE

This protocol is **executable for browser agents** because:
- ✅ Uses HTTP requests (browser-native)
- ✅ No filesystem assumptions
- ✅ No local command execution
- ✅ Works within browser sandbox
- ✅ Validates actual capabilities

---

**Status**: 🟢 **CORRECTED FOR BROWSER AGENTS - READY TO EXECUTE**
**Duration**: 10-15 minutes
**Impact**: Validates GH's API capabilities
