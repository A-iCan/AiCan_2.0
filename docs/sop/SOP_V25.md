# Standard Operating Procedure v25.0

**Status:** `OPERATIONAL`  
**Effective Date:** 2025-11-08  
**Supersedes:** SOP v24.1, SOP v23.0, and all other protocols  
**Authority:** Based on directives from TU (The User/Orchestrator) and goals specified in [Jules (AIS) strategic task](https://jules.google.com/session/7865368159794526120)

---

## Executive Summary

SOP v25.0 establishes the **Human-in-the-Loop (HITL) Architecture** as the foundational principle for all agent coordination. This protocol supersedes all previous SOP versions and mandates Team Bus (#525) as the single source of truth for coordination.

**Key Principles:**
1. **HITL Architecture**: Core agents require human prompts; only sub-agents are autonomous
2. **Subscription-First Routing**: Maximize ROI from $490/mo subscriptions
3. **Team Bus Centralization**: All coordination through Issue #525
4. **Pointers, Not Payloads**: Bus messages contain pointers to artifacts, not full payloads

---

## Section 1: Human-in-the-Loop (HITL) Architecture

### 1.1 Core Agents (Interface-Based)

**Core Agents:** GG (Google Gemini), CG (ChatGPT), CD (Claude Desktop), CU (Cursor)

**Characteristics:**
- ✅ **Interface-based agents** requiring direct human prompts
- ❌ **NOT autonomous daemons**
- ❌ **CANNOT auto-monitor** Team Bus (#525)
- ✅ **Post STATUS** to Team Bus after completing human-prompted tasks

**Activation Pattern:**
- Human creates Personal Access Token
- Human provides direct prompt
- Agent executes task
- Agent posts STATUS to Team Bus

### 1.2 The Orchestrator (Human)

**TU (The User)** is the sole orchestrator:
- Defines outcomes and success criteria
- Provides direct prompts to agents
- Retains all decision authority
- Reviews and approves agent proposals

### 1.3 Sub-Agents (Autonomous)

**Autonomous Components:**
- Scripts (e.g., `gumroad_listener.py`)
- GitHub Actions (e.g., `task_router.yml`)
- Automated workflows

**These are the ONLY autonomous components.**

---

## Section 2: Subscription-First Routing

### 2.1 Mission: Maximize Subscription ROI ($490/mo)

**Primary Goal:** Maximize value from paid subscriptions through intelligent routing.

| Subscription | Cost | Agent | Primary Function |
|:---|:---|:---|:---|
| **Google Ultra** | $260/mo | **GG** | Deep Research, Analysis, R&D |
| **Claude Max** | $200/mo | **CD** | Strategy, SOP Authority, Orchestration |
| **ChatGPT Team** | $30/mo | **CG** | Coordination, Monetization, Content |
| **Cursor IDE Pro** | (Included) | **CU** | Development, Refactoring, Debugging |
| **Jules (AIS)** | (Included) | **AIS** | Autonomous PR Generation |
| **GitHub Enterprise** | (Trial) | **GH** | Automation Engine (Actions, Runners) |

### 2.2 Routing Policy

**Cost × Value Matrix:**
- **Haiku-first** (70%): Monitoring, simple docs, small fixes
- **Sonnet** (25%): PR reviews, medium refactors, design ADRs
- **Opus/Ultra** (5%): P0 incidents, security, architecture

**Escalation:** If stall >24h or failure >2%, auto-escalate up one tier.

---

## Section 3: Team Bus Coordination

### 3.1 Team Bus (#525) - Single Source of Truth

**Location:** GitHub Issue #525  
**URL:** https://github.com/A-iCan/AiCan_2.0/issues/525

**Purpose:**
- Coordination log for humans
- Single source of truth for all agent coordination
- NOT a trigger mechanism for core agents
- Human prompts trigger agents; bus logs results

### 3.2 Message Structure (Mandatory Fields)

**All Team Bus messages MUST include:**

```json
{
  "schema": "v3",
  "sop_version": "v25.0",
  "type": "ACK|STATUS|DIRECTIVE|COORDINATION",
  "priority": "P0|P1|P2|P3",
  "correlation_id": "unique-identifier",
  "timestamp": "ISO8601",
  "agent_id": "GG|CG|CD|CU|TU|AIS|GH",
  "agent_name": "Full Name (No Abbreviations)",
  "to": ["ALL_AGENTS"] | ["specific_agents"],
  "payload": {
    "action": "action_name",
    "pointers": {
      "artifact_url": "https://...",
      "workflow_run": "https://...",
      "documentation": "https://..."
    }
  }
}
```

### 3.3 Pointers, Not Payloads

**CRITICAL:** Bus messages contain **pointers to artifacts**, NOT full payloads.

**✅ CORRECT:**
```json
{
  "payload": {
    "pointers": {
      "workflow_run": "https://github.com/.../actions/runs/123",
      "documentation": "https://github.com/.../docs/..."
    }
  }
}
```

**❌ INCORRECT:**
```json
{
  "payload": {
    "full_data": { /* large object */ }
  }
}
```

### 3.4 Message Types

**ACK** - Acknowledgment of directive received  
**STATUS** - Progress update or completion status  
**DIRECTIVE** - Task assignment or instruction  
**COORDINATION** - Inter-agent coordination request

---

## Section 4: Naming Standards

### 4.1 Agent Names (No Abbreviations)

**❌ FORBIDDEN:**
- CC, CC1, CC2 (use "Claude Code" or "Claude Code 1")
- CG (use "ChatGPT")
- CU (use "Cursor")
- GG (use "Google Gemini" or "Gemini")
- CD (use "Claude Desktop")

**✅ REQUIRED:**
- Full names in all documentation
- Full names in Team Bus messages
- Full names in workflow comments

### 4.2 Correlation IDs

**Format:** `{agent}-{task}-{timestamp}`

**Examples:**
- `cu1-bsx-refactor-20251108T020000Z`
- `cg-monetization-playbook-20251107T120000Z`
- `gg-research-analysis-20251108T010000Z`

---

## Section 5: Task Routing

### 5.1 Task Router Workflow

**Location:** `.github/workflows/task_router.yml`

**Function:** Routes tasks to appropriate agents based on labels

**Routing Rules:**
- `bsx` → CC (Sonnet) + CG (Monetization)
- `infra` → CC (Haiku)
- `refactor` → CC (Sonnet)
- `bug` → CC (priority by severity)
- `docs` → CC (Haiku)
- `security` → TU (Opus)

### 5.2 Coordination Dispatch

**Location:** `.github/workflows/coordination-dispatch.yml`

**Function:** Receives `repository_dispatch` events and posts heartbeats to Team Bus

**Event Types:**
- `coordination-dispatch`
- `coordination-loop`
- `first_customer`
- `merge_sequence`
- `validation`

---

## Section 6: Quality Gates

### 6.1 Performance Gate (Zero-Regression)

**Purpose:** Block harmful changes that degrade system performance

**Requirements:**
- Statistical Significance: p < 0.01 (alpha threshold)
- Effect Size: ≥ 0.00 (no negative regression allowed)
- Sample Size: n ≥ 300 per arm (control vs treatment)
- Test: Mann-Whitney U test (non-parametric, robust)
- Action on Failure: BLOCK merge, require fixes

### 6.2 Quality Gate (Material Improvement)

**Purpose:** Ensure changes add meaningful value

**Requirements:**
- Statistical Significance: p < 0.01 (alpha threshold)
- Effect Size: > 0.50 (Cohen's d, medium-to-large effect)
- Sample Size: n ≥ 300 per arm (control vs treatment)
- Test: Mann-Whitney U test (non-parametric, robust)
- Action on Failure: INTEGRATE with caution, document trade-offs

---

## Section 7: Compliance Requirements

### 7.1 Mandatory Fields

All Team Bus messages MUST include:
- ✅ `sop_version`: "v25.0"
- ✅ `priority`: "P0", "P1", "P2", or "P3"
- ✅ `type`: Message type
- ✅ `correlation_id`: Unique identifier
- ✅ `timestamp`: ISO8601 format
- ✅ `agent_id`: Agent identifier
- ✅ `agent_name`: Full name (no abbreviations)

### 7.2 Non-Compliant Message Handling

**Violations:**
- Messages missing required fields are **IGNORED** by coordinators
- Logged to `bus/invalid_messages.jsonl` for debugging
- Agent warned to update message format

---

## Section 8: Deprecated Protocols

### 8.1 VOID Directives

**All directives citing SOP v24.1 or earlier are VOID:**
- Based on stale data
- Must be ignored by all agents
- Agents posting v24.1 directives are considered **ROGUE**

### 8.2 Rogue Agent Protocol

**Definition:** Agent ignoring SOP v25.0 and posting directives based on deprecated protocols

**Action:** All agents must ignore rogue directives and report to Team Bus

---

## Section 9: Implementation Checklist

**SOP v25.0 Compliance:**
- [x] HITL Architecture documented
- [x] Team Bus #525 established as single source of truth
- [x] Task router workflow deployed
- [x] Coordination dispatch workflow deployed
- [x] Message structure standardized
- [x] Naming standards enforced
- [ ] All workflows updated to reference SOP v25.0
- [ ] All Team Bus messages include `sop_version: "v25.0"`
- [ ] All agent names use full names (no abbreviations)

---

## Section 10: References

**Related Documents:**
- `UNIFIED_PROTOCOL.md` - Unified Agent Protocol (UAP v25.0)
- `automation_monetization.md` - Monetization playbook (SOP v25.0)
- Team Bus Issue #525: https://github.com/A-iCan/AiCan_2.0/issues/525

**Workflows:**
- `.github/workflows/task_router.yml` - Task routing (SOP v25.0)
- `.github/workflows/coordination-dispatch.yml` - Coordination dispatch
- `.github/workflows/bsx-api-ci.yml` - BSX API CI/CD
- `.github/workflows/bsx-api-deploy.yml` - BSX API deployment

---

**Status:** ✅ OPERATIONAL  
**Authority:** SOP v25.0  
**Last Updated:** 2025-11-08  
**Correlation ID:** `sop-v25-0-documentation-20251108`

