# Agent Coordination Patterns

**Version:** 1.0 (SOP v25.2 compliant)
**Based on:** Oct 2025 async session coordination analysis
**Framework:** 3-tier bus architecture (message_bus, monitoring_bus, telemetry_bus)

---

## Core Coordination Patterns

### Pattern 1: Agent Handoff

**When to use:** Passing work from one agent to another

**Structure:**
```json
{
  "from": "CC",
  "to": "CU2",
  "priority": "P1",
  "type": "COORDINATION",
  "correlation_id": "task-handoff-001",
  "ts": "2025-11-15T08:00:00Z",
  "stream": "coordination",
  "payload": {
    "action": "HANDOFF",
    "task_id": "feature-implementation-x",
    "context": "Brief context of what was done",
    "deliverables": ["file1.py", "file2.md"],
    "next_actions": ["Test feature", "Document API"],
    "blockers": []
  }
}
```

**Evidence Required:**
- Deliverables must exist and be functional
- Context must include what WAS done, not what SHOULD be done
- Blockers must be specific, with attempted solutions

**Example (Good):**
```
Context: "Implemented H58 Code Review Agent. Agent passes 27 tests. Ready for integration testing."
Deliverables: ["aican/agents/code_review_agent_h58.py", "tests/validate_h58_agent.py"]
Next Actions: ["Run integration tests with real PRs", "Collect 50 samples for validation"]
Blockers: []
```

**Example (Bad):**
```
Context: "Worked on agent stuff"  # ❌ Vague
Deliverables: ["agent.py"]  # ❌ Non-specific
Next Actions: ["Make it better"]  # ❌ Not actionable
```

---

### Pattern 2: Status Update

**When to use:** Periodic progress reports (every 2-4 hours for active work)

**Structure:**
```json
{
  "from": "CU",
  "to": "ALL",
  "priority": "P2",
  "type": "STATUS",
  "correlation_id": "status-update-001",
  "ts": "2025-11-15T10:00:00Z",
  "stream": "coordination",
  "payload": {
    "status": "IN_PROGRESS",
    "current_task": "Testing Chrome extension integration",
    "progress_pct": 65,
    "eta": "2025-11-15T12:00:00Z",
    "issues": [],
    "evidence": {
      "tests_passed": "12/18",
      "coverage_pct": 75
    }
  }
}
```

**Anti-Hallucination Rule:**
- `progress_pct` must be based on actual completion, not estimates
- `evidence` field is MANDATORY for claims
- Never report "100%" unless ALL tasks complete

**Calculation Example:**
```
Total tasks: 18
Completed: 12
In progress: 3
Blocked: 2
Not started: 1

Progress: 12/18 = 66.7% (round down to 65%)
```

---

### Pattern 3: Escalation

**When to use:** Blocked on P0/P1 task, need help

**Structure:**
```json
{
  "from": "CG",
  "to": "Tu",
  "priority": "P0",
  "type": "COORDINATION",
  "correlation_id": "escalation-001",
  "ts": "2025-11-15T08:30:00Z",
  "stream": "coordination",
  "payload": {
    "action": "ESCALATE",
    "task_id": "fix-critical-bug",
    "blocker_description": "API key missing from environment",
    "attempted_solutions": [
      "Checked .env file - not present",
      "Checked environment variables - not set",
      "Searched codebase for key location - no results"
    ],
    "impact": "Blocks all API-dependent features",
    "urgency": "Production is down",
    "request": "Provide API key or clarify where to find it"
  }
}
```

**Required Fields:**
- `attempted_solutions`: Must list ≥ 2 attempts
- `impact`: Specific scope of blocker
- `request`: Clear, actionable ask

**Anti-Pattern (Wrong):**
```
"request": "Fix it"  # ❌ Not specific
"attempted_solutions": ["Tried to fix"]  # ❌ Not detailed
```

---

### Pattern 4: Completion Report

**When to use:** Task fully complete and verified

**Structure:**
```json
{
  "from": "CC",
  "to": "ALL",
  "priority": "P1",
  "type": "STATUS",
  "correlation_id": "completion-001",
  "ts": "2025-11-15T14:00:00Z",
  "stream": "coordination",
  "payload": {
    "status": "COMPLETE",
    "task_id": "implement-feature-x",
    "summary": "Feature X implemented and tested",
    "deliverables": ["file1.py", "file2.md", "tests/test_feature.py"],
    "validation": {
      "tests_passed": "27/27",
      "coverage_pct": 92,
      "manual_verification": "Ran end-to-end test with real data - success"
    },
    "metrics": {
      "duration_hours": 4.5,
      "lines_of_code": 450,
      "files_changed": 3
    }
  }
}
```

**Validation Requirements:**
- All deliverables must exist
- Tests must have run (not just "should pass")
- Manual verification with real data required

---

### Pattern 5: Coordination Loop (Multi-Agent Workflow)

**Scenario:** CC needs CU to test, then CG to deploy

**Message Sequence:**

**Step 1: CC → CU (Handoff)**
```json
{
  "from": "CC",
  "to": "CU",
  "payload": {
    "action": "HANDOFF",
    "task": "Test feature X",
    "context": "Feature implemented, ready for testing",
    "deliverables": ["feature_x.py"]
  }
}
```

**Step 2: CU → CC (Acknowledgment)**
```json
{
  "from": "CU",
  "to": "CC",
  "payload": {
    "action": "ACK",
    "correlation_id": "cc-to-cu-001",
    "status": "RECEIVED",
    "eta": "2025-11-15T16:00:00Z"
  }
}
```

**Step 3: CU → CC + CG (Results)**
```json
{
  "from": "CU",
  "to": ["CC", "CG"],
  "payload": {
    "action": "COMPLETION",
    "task": "Test feature X",
    "result": "PASS",
    "evidence": {
      "tests_run": 15,
      "tests_passed": 15,
      "issues_found": 0
    },
    "next_step": "Ready for deployment"
  }
}
```

**Step 4: CG → ALL (Deployment)**
```json
{
  "from": "CG",
  "to": "ALL",
  "payload": {
    "action": "DEPLOY",
    "feature": "Feature X",
    "environment": "production",
    "status": "SUCCESS",
    "verification": "Health check passed, monitoring active"
  }
}
```

**Total Duration:** 4 messages, clear handoffs, evidence at each step

---

## Timing & Cadence

### Status Update Frequency

| Priority | Update Frequency | Escalation Time |
|----------|------------------|-----------------|
| P0       | Every 30 min     | 5 min if blocked |
| P1       | Every 2 hours    | 30 min if blocked |
| P2       | Every 4 hours    | 4 hours if blocked |
| P3       | Daily            | 24 hours if blocked |

### Response Time Expectations

| Message Type | Expected Response Time |
|--------------|------------------------|
| ESCALATION (P0) | 5 minutes |
| HANDOFF (P1) | 30 minutes |
| STATUS REQUEST | 1 hour |
| INFORMATION REQUEST | 4 hours |

---

## Anti-Patterns (What NOT to Do)

### ❌ Anti-Pattern 1: Silent Failures

**Wrong:**
```json
{
  "status": "COMPLETE",
  "tests_passed": "27/27"
}
```
But actually tests never ran, just assumed they'd pass.

**Right:**
```json
{
  "status": "COMPLETE",
  "tests_passed": "27/27",
  "evidence": {
    "test_log": "tests/output.log",
    "timestamp": "2025-11-15T14:00:00Z",
    "command": "pytest tests/ -v"
  }
}
```

---

### ❌ Anti-Pattern 2: Vague Blockers

**Wrong:**
```
"blockers": ["Something broken"]
```

**Right:**
```
"blockers": [{
  "description": "API rate limit exceeded (429 error)",
  "first_seen": "2025-11-15T10:00:00Z",
  "frequency": "Every 10 requests",
  "attempted_solutions": [
    "Added backoff/retry logic - still failing",
    "Checked rate limit docs - we're within limits",
    "Contacted API support - awaiting response"
  ],
  "request": "Need API key with higher rate limit or alternative endpoint"
}]
```

---

### ❌ Anti-Pattern 3: Premature Completion

**Wrong:**
```json
{
  "status": "COMPLETE",
  "summary": "Feature deployed"
}
```
But feature deployed with bugs, not actually working.

**Right:**
```json
{
  "status": "DEPLOYED_PENDING_VALIDATION",
  "summary": "Feature deployed to production, monitoring for 24h",
  "validation_plan": {
    "metrics_to_watch": ["error_rate", "latency_p95", "user_adoption"],
    "success_criteria": {
      "error_rate": "< 1%",
      "latency_p95": "< 5s",
      "user_adoption": "> 10 users in 24h"
    },
    "completion_eta": "2025-11-16T14:00:00Z"
  }
}
```

---

## Quality Gates

### Before Sending HANDOFF Message

- [ ] All deliverables exist and are functional
- [ ] Tests pass (actual execution, not assumption)
- [ ] Documentation updated
- [ ] No known blockers for next agent

### Before Sending COMPLETE Message

- [ ] All acceptance criteria met
- [ ] Tests pass (with evidence: logs, timestamps)
- [ ] Manual verification with real data performed
- [ ] Metrics collected (coverage, performance, etc.)

### Before Sending ESCALATION Message

- [ ] ≥ 2 solutions attempted and documented
- [ ] Impact and urgency clearly stated
- [ ] Specific, actionable request included
- [ ] Relevant logs/errors attached

---

## Coordination Best Practices

### 1. Always Include Correlation IDs

**Why:** Enables tracing workflows across agents

**Format:** `[agent]-[task-type]-[sequence]`

**Examples:**
- `cc-feature-impl-001`
- `cu-testing-042`
- `cg-deployment-010`

---

### 2. Use Evidence-Based Claims

**Wrong:** "Tests pass" (no proof)

**Right:**
```json
"evidence": {
  "command": "pytest tests/ -v",
  "output": "27 passed in 3.5s",
  "timestamp": "2025-11-15T14:00:00Z",
  "coverage": "92%"
}
```

---

### 3. Maintain Audit Trail

Every coordination message should be:
- Timestamped (ISO 8601)
- Correlated to originating task
- Stored in appropriate bus (coordination/monitoring/telemetry)
- Searchable for post-mortem analysis

---

### 4. Fail Fast, Escalate Early

**Don't:** Spend 4 hours stuck on a blocker before asking for help

**Do:** Attempt 2-3 solutions (30-60 min), then escalate

**Escalation Threshold:**
- P0: 5 minutes of being stuck
- P1: 30 minutes of being stuck
- P2: 2 hours of being stuck

---

## Integration with SOP v25.2

**This guide implements:**
- § IV Communication Protocol (3-tier bus architecture)
- § IV Message Schema (JSON structure)
- § IV Escalation Rules (P0-P3 timing)
- § II KASD Framework (coordination = DELEGATE phase)

**Compliance:** 100% aligned with SOP v25.2 standards

---

## Real-World Examples (Oct 2025 Sessions)

### Example 1: Successful Handoff (CU → CC)

**Context:** CU completed extension testing, handing back to CC

```json
{
  "from": "CU",
  "to": "CC",
  "type": "COORDINATION",
  "payload": {
    "action": "HANDOFF",
    "task": "Chrome extension validation",
    "result": "70% functional (images/audio work, text extraction has limitations)",
    "deliverables": [
      "EXTENSION_VERIFICATION_CHECKLIST_20251029.md",
      "CU2_HONEST_ASSESSMENT_20251029.md"
    ],
    "issues_found": [
      "Text extraction returns same content for all pages (Gemini architecture limitation)"
    ],
    "recommendations": [
      "Document limitation in user guide",
      "Investigate Gemini API as alternative"
    ]
  }
}
```

**Why this is good:**
- ✅ Honest assessment (70%, not "100% working")
- ✅ Specific issues documented
- ✅ Evidence-based deliverables
- ✅ Actionable recommendations

---

### Example 2: Effective Escalation (CG → Tu)

**Context:** CG blocked on API key for deployment

```json
{
  "from": "CG",
  "to": "Tu",
  "priority": "P0",
  "type": "COORDINATION",
  "payload": {
    "action": "ESCALATE",
    "blocker": "Missing Google AI API key for H58 deployment",
    "attempted_solutions": [
      "Checked .env file - GOOGLE_AI_API_KEY not set",
      "Checked environment variables on server - not found",
      "Reviewed H58 docs - mentions key needed but not location",
      "Searched vault/secrets management - no entry found"
    ],
    "impact": "Blocks H58 experiment validation (50 samples needed)",
    "urgency": "Blocking next phase of ADSM cycle",
    "request": "Provide GOOGLE_AI_API_KEY or point to secret storage location"
  }
}
```

**Why this is good:**
- ✅ Specific blocker (not "something broken")
- ✅ 4 attempted solutions documented
- ✅ Clear impact and urgency
- ✅ Actionable request (specific key needed)

---

**Last Updated:** 2025-11-15
**Authority:** SOP v25.2 § IV Communication Protocol
**Maintenance:** Review quarterly based on coordination pattern evolution
