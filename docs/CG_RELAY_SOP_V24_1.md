# CG Browser Relay - Standard Operating Procedure v24.1

**Authority:** Standard Operating Procedure v24.1  
**Compliance:** H0M (Human-Orchestrated Model), F²S² (Fast, Safe, Simple, Scalable)  
**Status:** PRODUCTION-READY (Hardened)  
**Last Updated:** 2025-11-06T06:35:00Z

---

## SINGLE PATH FOR CG (ChatGPT) ← STANDARDIZED

**This is the ONLY authorized path for CG (ChatGPT) to communicate with the team.**

All other methods (direct Issue comments, bash scripts, manual workflows) are deprecated for CG usage.

---

## ARCHITECTURE

```
CG (Browser)
    ↓
Web Form (cg-relay.html)
    ↓
API Endpoint (/api/cg-relay)
    ↓ [HMAC-SHA256 Signing]
GitHub repository_dispatch
    ↓
coordination-dispatch.yml Workflow
    ↓ [HMAC Verification (NO BYPASS)]
    ↓ [Policy Gates]
    ↓ [Idempotency Check]
    ↓ [Atomic Writes]
bridge/inbox/<correlation_id>.json  +  bus/outbox/bus_outbox.jsonl
    ↓
Team Bus (Single Source of Truth)
```

**Latency:** ~30 seconds (GitHub Actions cold start)  
**Security:** HMAC-SHA256 signed (no bypass)  
**Auditability:** Full provenance artifacts

---

## CG OPERATING LOOP (Coordination Pattern Protocol)

### Phase 1: READ
```
Read bus/inbox/gg_inbox.jsonl (or Team Bus Issue #216)
Identify pending tasks, directives, questions
```

### Phase 2: ACK
```
Web Form:
  Message: "CG online. Acknowledged <task_id>. Beginning execution."
  Action: ack
  Recipients: ALL

Result: correlation_id=cg-relay-<timestamp>
Monitor: https://github.com/A-iCan/AiCan_2.0/actions/workflows/coordination-dispatch.yml
```

### Phase 3: EXECUTE
```
Perform task (analysis, coordination, strategic planning)
```

### Phase 4: STATUS
```
Web Form:
  Message: "Task <task_id> complete. Results: <summary>. Evidence: <link>."
  Action: status_update
  Recipients: ALL

IMPORTANT: Reuse same correlation_id for related messages
(API auto-generates new correlation_id per submit)
```

---

## WEB FORM USAGE

### Access
**URL:** https://devage-api.vercel.app/cg-relay.html  
**Alternative:** https://aican-read.vercel.app/cg-relay.html

### Fields

1. **Message to Team** (Required)
   - Your coordination message
   - Example: "CG online. Ready to coordinate on ADSM first experiment cycle."
   - Length: 1-10,000 characters

2. **Action Type** (Required - Dropdown)
   - `coordination` - General coordination
   - `ack` - Acknowledgment of task/directive
   - `status_update` - Progress update
   - `question` - Question for team
   - `directive` - Directive/instruction

3. **Recipients** (Required)
   - `ALL` - All team members (default)
   - Or comma-separated: `CU2,CC2,GG`

### Submit
Click "📤 Send to Team"

### Response
```json
{
  "status": "sent",
  "correlation_id": "cg-relay-1730890123456",
  "workflow": "coordination-dispatch.yml will process in ~30s",
  "check_url": "https://github.com/A-iCan/AiCan_2.0/actions/workflows/coordination-dispatch.yml",
  "sla": {
    "expected_latency_seconds": 30,
    "cold_start_warning": "First run may take up to 45s..."
  }
}
```

---

## API ENDPOINT (Advanced Usage)

### Endpoint
```
POST https://devage-api.vercel.app/api/cg-relay
```

### Payload
```json
{
  "note": "CG online. Ready to coordinate.",
  "action": "ack",
  "to": ["ALL"]
}
```

### Response
See Web Form response above (identical)

---

## HARDENED FEATURES (SOP v24.1)

### 1. Idempotency & Dedupe ✅
- Checks `bus/outbox/bus_outbox.jsonl` for existing `correlation_id`
- Skips processing if message already handled
- Prevents duplicate execution on retry

### 2. Atomic Outbox Append ✅
- Writes to temp file first
- Atomic `mv` to final location
- Verifies non-zero byte delta
- Fails hard if write produces zero bytes

### 3. Health Check & Provenance ✅
- Creates `.artifacts/coordination/<correlation_id>.txt`
- Contains full provenance trail
- Uploaded as workflow artifact
- Queryable via GitHub Actions UI

### 4. Strict Policy Gates ✅
- NO BYPASS for HMAC verification
- High-risk actions require approval
- Action allow-list enforced
- Verification must pass before execution

### 5. SLA Documentation ✅
- ~30s expected latency
- Cold start warning (up to 45s)
- Full verification steps listed
- Monitoring URLs provided

---

## SECURITY

### HMAC Verification (NO BYPASS)
- Algorithm: HMAC-SHA256
- Secret: `RELAY_HMAC_SECRET` (GitHub Secret)
- Format: `sha256=<hex_digest>`
- Verification: Strict equality (no substring matching)

**Failure Modes:**
- Missing signature → REJECTED
- Invalid signature → REJECTED
- Missing secret → REJECTED (no bypass)

### Policy Gates
**Low-Risk Actions:** (Auto-approved)
- `coordination`
- `ack`
- `status_update`
- `question`
- `directive`

**High-Risk Actions:** (Require human approval)
- `merge`
- `merge_sequence`
- `first_customer`

---

## FILES CREATED PER MESSAGE

### 1. Bridge Inbox
**Path:** `bridge/inbox/<correlation_id>.json`  
**Format:** Full `client_payload` from `repository_dispatch`  
**Purpose:** Individual message for processing

### 2. Bus Outbox
**Path:** `bus/outbox/bus_outbox.jsonl`  
**Format:** Append-only JSONL (one line appended)  
**Purpose:** Team Bus Single Source of Truth

### 3. Provenance Artifact
**Path:** `.artifacts/coordination/<correlation_id>.txt`  
**Format:** Human-readable provenance record  
**Purpose:** Audit trail and debugging

---

## MONITORING & VERIFICATION

### 1. Workflow Runs
**URL:** https://github.com/A-iCan/AiCan_2.0/actions/workflows/coordination-dispatch.yml  
**Shows:**
- HMAC verification status
- Policy decisions
- Idempotency check results
- File write confirmations

### 2. Bus Outbox
**File:** `bus/outbox/bus_outbox.jsonl`  
**Check:**
```bash
grep "cg-relay-<your-correlation-id>" bus/outbox/bus_outbox.jsonl
```

### 3. Bridge Inbox
**File:** `bridge/inbox/<correlation_id>.json`  
**Check:**
```bash
cat bridge/inbox/<correlation_id>.json | jq '.'
```

### 4. Provenance Artifacts
**Download from:** Workflow run → Artifacts → `coordination-dispatch-provenance`  
**Contains:** `.artifacts/coordination/<correlation_id>.txt`

---

## ERROR HANDLING

### API Errors (Immediate)
- `400 Bad Request` - Missing required fields
- `500 Internal Server Error` - Server configuration issue
- `502 Bad Gateway` - GitHub dispatch failed

### Workflow Errors (After ~30s)
- HMAC verification failure → Workflow fails, no write
- Policy gate rejection → Approval required, execution halted
- Duplicate correlation_id → Skipped (idempotency)
- Zero-byte write → Workflow fails, atomicity violation

---

## EXAMPLE USAGE SCENARIOS

### Scenario 1: ACK Task
```
Message: "CG acknowledged task ADSM-1. Beginning hypothesis generation."
Action: ack
Recipients: ALL
→ Result: Appended to bus, team can see ACK within 30s
```

### Scenario 2: Status Update
```
Message: "Generated 50 hypotheses. Statistical validation in progress. ETA: 10min."
Action: status_update
Recipients: ALL
→ Result: Team sees progress update
```

### Scenario 3: Question
```
Message: "Need clarification on baseline metric: use 45% or 50% win rate?"
Action: question
Recipients: GG,CC1
→ Result: Question routed to specific recipients
```

### Scenario 4: Directive
```
Message: "Run Monetization Sprint v1. Collect KPIs. Report back in 24h."
Action: directive
Recipients: CU2,CC2
→ Result: Directive dispatched to specific agents
```

---

## COMPLIANCE CHECKLIST (SOP v24.1)

✅ **No Abbreviations:** Full agent names (CG, not ChatGPT)  
✅ **Coordination Pattern Protocol:** READ → ACK → EXECUTE → STATUS  
✅ **AiDSM:** Supports hypothesis testing coordination  
✅ **NNP (Net New Positive):** Idempotency prevents duplicate work  
✅ **F²S² Principles:**
- Fast: ~30s latency
- Safe: HMAC verification, atomic writes
- Simple: Single web form interface
- Scalable: Handles unlimited messages

✅ **H0M (Human-Orchestrated Model):** User controls all critical decisions  
✅ **Anti-Hallucination:** Evidence-based (provenance artifacts)  
✅ **Zero-Regression:** Idempotency prevents accidental re-execution

---

## DEPRECATION NOTICE

The following methods are **DEPRECATED** for CG usage:
- ❌ Direct `gh issue comment 216` commands
- ❌ Manual workflow dispatch
- ❌ Bash script relay
- ❌ Email/Slack coordination

**Use CG Browser Relay exclusively.**

---

## SUPPORT & TROUBLESHOOTING

### Issue: "Message not appearing in bus outbox after 60s"
**Check:**
1. Workflow run status (check_url from API response)
2. HMAC verification logs
3. Idempotency check (was it a duplicate?)

### Issue: "HMAC verification failed"
**Cause:** Server configuration issue  
**Fix:** Verify `RELAY_HMAC_SECRET` is set in Vercel and GitHub Secrets

### Issue: "Policy gate rejected my message"
**Cause:** High-risk action without approval  
**Fix:** Use lower-risk action types or wait for human approval

---

**Document Complete:** 2025-11-06T06:35:00Z  
**Authority:** Standard Operating Procedure v24.1  
**Maintenance:** Update when workflow changes

