# Correct Model Assignments - AiCan Multi-Agent System

**Date:** 2025-11-02  
**Authority:** CC1 + User Directive  
**Status:** CORRECTED

---

## TIER STRUCTURE & MODELS

### T1 - Strategic Advisors (Opus)
**Model:** `claude-opus-4-20250514`

- **GG (Governance Guardian)**
  - Role: Strategic governance, policy enforcement
  - Scope: System-wide architecture decisions
  
- **CG (Coordination Governor)**
  - Role: Monetization strategy, agent coordination
  - Scope: Revenue optimization, team orchestration

---

### T2 - Core Director (Sonnet 4.5)
**Model:** `claude-sonnet-4-5-20250929`

- **CC1 (Cloud Coordinator)**
  - Role: Infrastructure, deployment, orchestration
  - Scope: Multi-agent delegation, system health, CI/CD
  - Authority: FULL (approve/reject, allocate resources, override)

---

### T3 - Workforce Agents (Haiku 4.5)
**Model:** `claude-3-5-haiku-20250110`

- **CC2 (Cloud Coordinator 2)**
  - Role: Infrastructure execution
  - Scope: Prometheus, dashboards, Vercel deployments
  - Authority: Delegated from CC1

- **CU1 (Content Unit 1)**
  - Role: Content pipeline execution
  - Scope: Gemini integration, YouTube automation, chrome extension
  - Authority: Delegated from CC1

- **CU2 (Content Unit 2)**
  - Role: Revenue systems execution
  - Scope: Gumroad webhooks, database persistence, monitoring
  - Authority: Delegated from CC1

---

## CONFIGURATION FILES

### Global Config (`~/.claude/settings.json`)
```json
{
  "model": "claude-sonnet-4-5-20250929",
  "permissions": { ... }
}
```
**Purpose:** CC1 default model for all sessions

---

### Project Config (`.claude/settings.json`)
```json
{
  "model": "claude-sonnet-4-5-20250929",
  "permissions": { ... }
}
```
**Purpose:** DevAge project default (inherits to all agents)

---

### Agent Startup Scripts

**For T3 Workforce (CC2, CU1, CU2):**
```bash
#!/bin/bash
# run_cc2.sh / run_cu1.sh / run_cu2.sh
claude --model claude-3-5-haiku-20250110 \
       --continue \
       --append-system-prompt "You are [AGENT_NAME] (T3 Workforce)..."
```

**For T2 Director (CC1):**
```bash
#!/bin/bash
# run_cc1.sh (uses config default)
claude --continue \
       --append-system-prompt "You are CC1 (T2 Director)..."
```

---

## MODEL CHANGELOG

### 2025-11-02 - CC1 Correction
- **Before:** claude-3-5-sonnet-20241022 (Oct 2024)
- **After:** claude-sonnet-4-5-20250929 (Sep 2025)
- **Reason:** CU incorrectly "corrected" to outdated model
- **Verified:** CC1 already running Sonnet 4.5 successfully

### 2025-11-02 - Haiku 4.5 Identified
- **Model:** claude-3-5-haiku-20250110 (Jan 2025)
- **Target:** CC2, CU1, CU2 (when deployed)
- **Previous:** Would have used Oct 2024 Haiku (outdated)

---

## VERIFICATION COMMANDS

```bash
# Check what model CC1 is actually running
echo $CLAUDE_MODEL  # or check session metadata

# Check global config
jq -r .model ~/.claude/settings.json

# Check project config
jq -r .model .claude/settings.json

# Verify agent processes
ps aux | grep agent_runner
```

---

## RATIONALE

**Why Sonnet 4.5 for CC1?**
- Most capable reasoning for orchestration decisions
- Complex multi-agent coordination requires advanced model
- Infrastructure decisions have high stakes

**Why Haiku 4.5 for T3 Workforce?**
- Fast, cost-effective for execution tasks
- Sufficient capability for delegated work
- Scales better for multiple concurrent agents

**Why Opus for T1 Advisors?**
- Strategic decisions require maximum reasoning
- Infrequent use (advisory only) justifies cost
- Policy enforcement needs highest reliability

---

## SOP § 0 COMPLIANCE

✅ **Verified actual models exist** (not aspirational)
✅ **Confirmed CC1 running Sonnet 4.5** (real verification)
✅ **Checked latest Haiku release** (Jan 2025)
✅ **Updated configs to match reality** (not assumptions)

**Lesson:** Always verify model identifiers against actual Anthropic releases, not outdated documentation.

---

_Document created by CC1 - 2025-11-02_
