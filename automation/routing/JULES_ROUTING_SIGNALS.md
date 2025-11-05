# Jules Routing Signals - Event-Driven Automation

**Version**: 1.0 (Standard Operating Procedure v24.1)  
**Purpose**: Define deterministic routing signals for automatic Jules dispatch  
**Authority**: Delegation Framework, Event-Driven Architecture  
**Correlation**: cursor-2-routing-signals-1762314900

---

## Executive Summary

This document defines the precise signals that trigger automatic Jules dispatch for repository-touching code work, aligned with the Delegation Framework three-lane model:

1. **Cloud Agents** → Research, drafts, read-only analysis
2. **Jules (Gemini Application Programming Interface)** → Repository-touching code work (Pull Requests only)
3. **GitHub Automation** → Zero-trust execution, statistical gates

**Key Principle**: Event-driven dispatch (no polling), capacity-checked, Pull Request-only delivery.

---

## Routing Signal 1: GitHub Issue Label

### Label Definition

**Label Name**: `jules`

**Description**: "Triggers automatic dispatch to Jules (Google Gemini Application Programming Interface code execution) for repository-touching code work. All changes delivered as Pull Requests for human review."

**Color**: `#0E8A16` (green - automation)

**Creation Command**:
```bash
gh label create jules \
  --description "Triggers automatic dispatch to Jules for code work (PR-only delivery)" \
  --color "0E8A16" \
  -R teano-uTTu-9788/AiCan_2.0
```

---

### When to Apply Label

**Apply `jules` label when Issue requests**:

✅ **Test Generation**:
- Missing coverage scaffolding
- Edge case test creation
- Integration test expansion

✅ **Refactoring**:
- Type annotations
- Dead code removal
- Logging normalization

✅ **Bug Resolution**:
- Reproduction harnesses
- Minimal failing tests
- Candidate fixes

✅ **Mechanical Migrations**:
- File moves
- Interface renames
- Repetitive edits

---

### When NOT to Apply Label

**Do NOT apply `jules` label for**:

❌ **Research Tasks** → Use cloud agents (ChatGPT, Claude, Gemini, Copilot)  
❌ **Strategic Planning** → Human-led with cloud agent support  
❌ **Issue Triage** → Cloud agents  
❌ **Read-Only Analysis** → Cloud agents  
❌ **Urgent Hot-Fixes** → Human developer directly

---

## Routing Signal 2: GitHub Issue Mention

### Mention Trigger

**Mention**: `@aican-orchestrator`

**Purpose**: Explicitly request orchestrator evaluation for routing decision

**Usage Example**:
```markdown
## Issue Description
We need comprehensive test coverage for subscription_router.py

@aican-orchestrator Generate missing test coverage for subscription_router.py
```

---

### Orchestrator Decision Logic

When `@aican-orchestrator` is mentioned, orchestrator:

1. **Parses Issue body** for task description
2. **Evaluates complexity** using `GeminiSubagent.should_use_jules()` logic
3. **Checks Jules capacity** (must have remaining daily quota)
4. **Dispatches to Jules** if:
   - Task is repository-touching ✅
   - Task is mechanical/refactor/test/bugfix ✅
   - Capacity available (< 300 tasks used today) ✅
   - Has clear acceptance criteria ✅

---

## Combined Signal: Label + Mention (Highest Priority)

**When both `jules` label AND `@aican-orchestrator` mention are present**:

1. **Immediate routing** (bypasses evaluation queue)
2. **High priority** within Jules dispatch queue
3. **Explicit coordination** expected (team acknowledges automation intent)

**Example**:
```markdown
## Issue #123: Generate Comprehensive Test Suite

@aican-orchestrator Please generate comprehensive test coverage for `lib/blackjack.ts`, 
focusing on all Hard, Soft, and Pair hand combinations per Basic Strategy S17.

**Acceptance Criteria**:
- All getBestAction() code paths covered
- Edge cases for Illustrious 18 deviations
- Surrender logic verification

Labels: jules, testing, high-priority
```

---

## Capacity Management

### Daily Limit Enforcement

**Maximum**: 300 tasks per day (Jules capacity)

**Check Before Dispatch**:
```python
# From JulesClient.check_capacity()
if jules_client.get_usage_today() >= 300:
    # Halt dispatch, add to queue for tomorrow
    # OR escalate to human with capacity warning
    pass
```

**Monitoring**:
- Track usage via `usage-monitor.yml` workflow (scheduled)
- Alert at 250 tasks (83 percent capacity)
- Hard stop at 300 tasks

---

## Message Templates (Standard Operating Procedure v24.1 Compliant)

### Template 1: Acknowledgment (When Jules Dispatched)

**Trigger**: Orchestrator dispatches task to Jules

**Bus Message**:
```json
{
  "from": "Orchestrator",
  "to": ["Issue-Author", "Cursor"],
  "priority": "P2",
  "sop": "v24.1",
  "type": "COORDINATION_ACKNOWLEDGMENT",
  "correlation_id": "jules-dispatch-{issue_number}-{timestamp}",
  "verification": {
    "mvg_timestamp": "2025-11-05T04:00:00Z",
    "freshness_seconds": 5
  },
  "body": {
    "issue_number": 123,
    "action": "dispatched_to_jules",
    "jules_session_id": "session-abc123",
    "capacity_used": 45,
    "capacity_remaining": 255,
    "estimated_completion": "2025-11-05T05:00:00Z",
    "pr_expected": true
  }
}
```

---

### Template 2: Status Update (When Jules Completes)

**Trigger**: Jules session completes (Pull Request opened)

**Bus Message**:
```json
{
  "from": "Orchestrator",
  "to": ["Issue-Author", "Cursor", "Human-Reviewer"],
  "priority": "P2",
  "sop": "v24.1",
  "type": "STATUS_UPDATE",
  "correlation_id": "jules-complete-{issue_number}-{timestamp}",
  "verification": {
    "mvg_timestamp": "2025-11-05T05:00:00Z",
    "freshness_seconds": 10
  },
  "body": {
    "issue_number": 123,
    "jules_session_id": "session-abc123",
    "status": "complete",
    "pr_number": 385,
    "pr_url": "https://github.com/teano-uTTu-9788/AiCan_2.0/pull/385",
    "files_changed": 3,
    "lines_added": 150,
    "tests_added": 42,
    "review_required": true
  }
}
```

---

### Template 3: Capacity Warning (When Near Limit)

**Trigger**: Jules usage exceeds 250 tasks (83 percent)

**Bus Message**:
```json
{
  "from": "Orchestrator",
  "to": ["ALL"],
  "priority": "P1",
  "sop": "v24.1",
  "type": "CAPACITY_WARNING",
  "correlation_id": "jules-capacity-warning-{timestamp}",
  "verification": {
    "mvg_timestamp": "2025-11-05T04:00:00Z",
    "freshness_seconds": 60
  },
  "body": {
    "service": "jules",
    "usage_today": 250,
    "capacity_limit": 300,
    "usage_percent": 83.3,
    "remaining": 50,
    "action_required": "Prioritize critical tasks only until reset at midnight UTC"
  }
}
```

---

## Enforcement Workflow

### Issue-Label-Triggered Dispatch

**Workflow**: `.github/workflows/jules-auto-dispatch.yml`

**Trigger**: Issue labeled with `jules`

**Actions**:
1. Parse Issue body for task description
2. Check Jules capacity (halt if >= 300)
3. Validate acceptance criteria present
4. Build structured prompt (Known, Assessed, Strategized, Delegated framework)
5. Dispatch to Jules via Gemini Application Programming Interface
6. Post acknowledgment to bus
7. Monitor Pull Request creation
8. Post completion status to bus

**Guardrails**:
- Human review required (no auto-merge on Jules Pull Requests)
- Statistical gates must pass
- Bus message schema enforced

---

## Stop Point (Avoid Capacity Saturation)

**Monitor for 1 Week**:
- Jules usage trend (expect gradual increase)
- Pull Request review capacity (can human keep up?)
- Quality of Jules output (how many Pull Requests require rework?)

**Adjust If**:
- Usage consistently > 80 percent → Add human triage before dispatch
- Pull Request review backlog > 50 → Slow dispatch rate
- Pull Request quality < 70 percent → Improve prompt templates

---

**Authority**: Delegation Framework (docs/DELEGATION_FRAMEWORK.md)  
**Implementation**: JulesClient (aican/agents/jules_integration.py), GeminiSubagent (aican/agents/gemini_subagent.py)  
**Compliance**: Standard Operating Procedure v24.1 (Zero Abbreviations, Coordination Pattern Protocol, Event-Driven)

