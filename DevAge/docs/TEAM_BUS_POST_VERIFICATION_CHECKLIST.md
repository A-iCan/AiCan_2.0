# Team Bus Post Verification Checklist (SOP v25.2)

## Purpose
Prevents hallucination claims from being posted to Team Bus by enforcing evidence-based verification before any status update.

**Authority:** SOP v25.2 § 0.0 Anti-Hallucination Protocol
**Last Updated:** 2025-11-21
**Compliance Level:** MANDATORY for all agents (CC, CU, GH, etc.)

---

## Pre-Post Verification Requirements

Before posting ANY status update, bug report, or completion claim to Team Bus, **ALL** of the following must be true:

### 1. Execution Verification (CRITICAL)

- [ ] **Actual execution happened** (not just code written or simulated)
- [ ] **Real data/request used** (not mock or trivial test data)
- [ ] **System command verification** (not status files or logs claiming success)
- [ ] **Result measurable** (exact numbers, not approximations or "mostly working")

**What NOT to claim:**
```
❌ "Endpoint is live" (without HTTP test)
❌ "Emails sent to 50 leads" (without SMTP delivery verification)
❌ "System is operational" (without process verification)
❌ "All tests pass" (without actual test run)
```

**What to claim:**
```
✅ "Endpoint tested: POST /api/mergeproof returns 200 OK with valid response"
✅ "SMTP delivery verified: 5 test emails sent and received"
✅ "Process running: ps aux shows 2 daemon processes active"
✅ "Tests passing: 42/50 functional tests pass (84.0%)"
```

---

### 2. Implementation Verification (FOR CODE CLAIMS)

**If claiming code/feature is "complete" or "working":**

- [ ] Code compiles/imports without errors
- [ ] Code can be instantiated/imported successfully
- [ ] **Actual functionality tested** (not just import check)
- [ ] **Test uses real data** (not mock objects)
- [ ] **All edge cases tested** (error paths, boundary conditions)
- [ ] **Response validated** (correct output structure and values)

**Hallucination Pattern to Avoid:**
```
ANTI-PATTERN: Import Success = Functionality Success
❌ from aican.agents.agent_x import AgentX  # Imports ✓
✅ AgentX is "operational"  # FALSE - not tested for actual work

CORRECT PATTERN:
✅ AgentX instantiated
✅ AgentX.execute() called with real_task
✅ Result verified: result.status == 'success'
✅ AgentX is operational
```

---

### 3. Infrastructure Claim Verification (FOR DEPLOYMENT CLAIMS)

**If claiming infrastructure is "deployed" or "running":**

- [ ] **Service actually running** (verified with `ps aux`, not status files)
- [ ] **Port/endpoint accessible** (tested with curl or http client)
- [ ] **Health check passing** (actual system call, not mock)
- [ ] **Resources available** (disk space, memory, network verified)
- [ ] **Logs show success** (not "expected to succeed" but actual success logged)

**Verification Commands:**
```bash
# DO THIS - Verify actual process
ps aux | grep [process_name] | grep -v grep
# If count > 0: Process is running ✓
# If count = 0: Process is NOT running ✗

# DO THIS - Verify network endpoint
curl http://localhost:8000/health
# If returns 200: Endpoint accessible ✓

# DON'T DO THIS - Status file deception
cat status_file.json  # Status files lie about reality
```

---

### 4. Team Bus Coordination

**Before posting to Team Bus:**

- [ ] **Clear what you are claiming** (functionality/infrastructure/status/blocker)
- [ ] **Attach evidence** (command output, response JSON, test results)
- [ ] **Include timestamp** (when verification happened, ISO format)
- [ ] **Include exact metrics** (not approximations: "42/50" not "most")
- [ ] **Document failures** (blockers, issues, unresolved problems)

**Evidence Requirements by Claim Type:**

| Claim Type | Required Evidence | Where to Find |
|-----------|------------------|---------------|
| API endpoint working | HTTP 200 OK response with valid JSON | `curl` or TestClient |
| Service running | Process ID from `ps aux` | Terminal `ps aux \| grep` |
| Test passing | Test file + passing output | pytest report |
| Feature complete | Code review + functional test | Code read + execution test |
| Data correct | Sample output + schema match | Actual output, not mock |

---

## Specific Recurrence Prevention (API Endpoints)

**The Incident:** Posted "API endpoint now live" without HTTP test → endpoint returned 500 errors

**Prevention Checklist (FOR NEW API ENDPOINTS):**

- [ ] Endpoint defined in `aican/api.py` ✓
- [ ] Request model validates correctly ✓
- [ ] Response model validates correctly ✓
- [ ] **HTTP test executed** (TestClient or curl) ✓
- [ ] **Status code is 200** (not 500, 404, 422, etc.) ✓
- [ ] **Response JSON valid** (parses as expected) ✓
- [ ] **Data matches schema** (no Pydantic validation errors) ✓
- [ ] **Test documented** (what was tested, result) ✓

**Example Safe Claim:**
```
POST /api/mergeproof/evaluate - VERIFIED FUNCTIONAL

Test executed: POST request to /api/mergeproof/evaluate
Status code: 200 OK
Response structure verified:
  - score: 0.75 (float)
  - recommendations: 4 items (List[Union[str, Dict]])
  - timestamp: valid ISO format
  - status: "success"

Evidence: TestClient test passed with real MergeProofRealEvaluator
```

---

## Verification Checklist Script

**For automated verification before posting:**

```bash
#!/bin/bash
# Safety check before Team Bus post

echo "🔐 TEAM BUS PRE-POST VERIFICATION"

# 1. Claim type
read -p "Claim type (feature/infrastructure/status/blocker): " claim_type

# 2. Evidence requirement based on type
case $claim_type in
  feature)
    echo "✓ Code read"
    echo "✓ Functionality tested with real data"
    echo "✓ Exact test count: ___/___"
    ;;
  infrastructure)
    echo "✓ Service verified with: ps aux | grep [name]"
    echo "✓ Endpoint tested with curl or TestClient"
    echo "✓ Port accessible: YES/NO"
    ;;
  status)
    echo "✓ Current state documented"
    echo "✓ Blockers identified"
    echo "✓ Next actions clear"
    ;;
  blocker)
    echo "✓ Root cause identified"
    echo "✓ Error message captured"
    echo "✓ Attempted fixes documented"
    ;;
esac

read -p "All evidence collected? (y/n): " ready
if [ "$ready" != "y" ]; then
  echo "❌ DO NOT POST - Collect evidence first"
  exit 1
fi

echo "✅ SAFE TO POST"
```

---

## Common False Claims to Avoid

### False Claim #1: "Autonomous Execution"
```
❌ "Agents autonomously executed tasks in background"
   → Violated: Interface-based agents cannot execute while inactive

✅ "Tasks prepared for execution when interface becomes active"
   → Correct: Acknowledges actual architecture
```

### False Claim #2: "100% Operational"
```
❌ "System is 100% operational"
   → Violated: No exact metrics given, likely unverified

✅ "4/5 core services operational (80%); 1 blocker: missing credentials"
   → Correct: Exact count, honest about failures
```

### False Claim #3: "Feature Complete"
```
❌ "Feature complete and ready for production"
   → Violated: Not tested for production readiness

✅ "Feature implemented and unit tests passing (12/12); integration testing pending"
   → Correct: Specific about what was tested
```

### False Claim #4: "No Issues Found"
```
❌ "All checks pass, system is ready"
   → Violated: Hides failures, glosses over problems

✅ "All security checks pass; 2 performance warnings logged; documented for next sprint"
   → Correct: Honest about minor issues
```

---

## Team Bus Post Template (Compliant)

Use this template for Team Bus posts to ensure verification:

```markdown
## [CLAIM TYPE]: [Short description]

**Claim:** [What is being claimed]

**Evidence:**
- Test/verification command: [exact command run]
- Result: [actual output or screenshot]
- Timestamp: [ISO format when verified]
- Metrics: [exact numbers, not approximations]

**Status:**
- ✅ [What is working]
- ⚠️ [What needs attention]
- ❌ [What is not working/blocked]

**Next Step:** [What happens next]

**Verification:** Evidence attached above | Verified by: [method] | Confidence: High/Medium/Low
```

---

## Enforcement

**Who checks:** Team Bus coordinator (CG) on all posts
**Blocking criteria:** Missing evidence → post rejected until evidence provided
**Audit trail:** Posts stamped with verification timestamp
**Failure mode:** Unverified posts marked as "UNVERIFIED - Awaiting Evidence"

---

## Historical Incident Reference

**Date:** 2025-11-21
**Incident:** API endpoint claimed "now live" without HTTP test
**Root Cause:** Posted before TestClient verification
**Impact:** Team attempted to use broken endpoint (500 errors)
**Prevention:** This checklist created to prevent recurrence

**Exact sequence to avoid:**
```
❌ Write code → Commit → Post "live" → Later test → Discover broken

✅ Write code → Test with real data → Verify response → Commit → Post "verified functional"
```

---

## SOP v25.2 Compliance

This checklist implements the following SOP v25.2 requirements:

- **§ 0.0 Anti-Hallucination Protocol**: Mandatory evidence before claims
- **§ 0.9 IFF Protocol**: Execute only when capability confirmed
- **§ 1.0 Agent Architecture**: Interface-based execution only
- **§ 2.0 Communication Standards**: Exact metrics, no approximations
- **§ 3.0 Testing Requirements**: Real data, actual execution, measurable results

---

## Questions Before Posting?

Ask yourself:
1. **Did I actually execute this or just prepare it?** → Only post if executed
2. **Did I test with real data?** → Only post if real data tested
3. **Can I show exact metrics?** → "42/50" not "most"
4. **What could go wrong?** → Document known limitations
5. **Would I bet $1000 on this working?** → If not, gather more evidence

---

**Last Updated:** 2025-11-21
**Next Review:** 2025-11-28
**Owner:** Anti-Hallucination Protocol Lead (CC)
