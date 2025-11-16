# CG Documentation Index
**Purpose:** Single source of truth for all CG (Claude Code) agent analysis, specifications, and roadmaps
**Date:** 2025-11-16
**Status:** Active - Ready for agent access and coordination

---

## 📚 CORE CG DOCUMENTS

### 1. **AGENT_ECOSYSTEM_AUDIT.md**
**What:** Complete inventory and tier-based classification of all agents in AiCan 2.0
**Size:** 326 LOC (11 KB)
**Key Content:**
- 44,646+ lines of code inventory
- 10 operational agents + 1 modular system
- Tier 1-4 classification with canonical locations
- Capabilities and dependencies documented
- Implementation gaps identified (social media, SMS, payments)
- Integration readiness verified

**Use by agents:**
- Reference canonical agent locations
- Understand existing capabilities before building new ones
- Identify integration opportunities
- Check what can be reused

**Commit:** `4b252031c8`
**Status:** ✅ AUTHORITATIVE REFERENCE

---

### 2. **ADVERSARIAL_ASSESSMENT_HONEST.md**
**What:** Rigorous adversarial analysis with keep/integrate/omit decisions
**Size:** 413 LOC (13 KB)
**Key Content:**
- Tested agents with REAL execution (not just imports)
- Honest NNP scoring: 0.48 (INTEGRATE category, not KEEP)
- Detailed gap analysis (infrastructure, testing, integration)
- Effort breakdown: 13-23 days to close gaps
- Truth vs. Claims analysis (TAA database missing, Scientific Notebook missing, etc.)
- Remediation roadmap

**Use by agents:**
- Understand what's ACTUALLY working vs. claimed
- Get honest assessment of readiness (40% ready, not "ready for launch")
- Identify infrastructure gaps to prioritize
- Make informed keep/integrate/omit decisions

**Commit:** `775ed879d3`
**Status:** ✅ TECHNICAL FOUNDATION

---

### 3. **SCIENCE_DRIVEN_ROADMAP.md**
**What:** Executable 5-phase plan to production-ready H61/H62/H63
**Size:** 541 LOC (17 KB)
**Key Content:**
- Phase 0: Foundation (1-2 days) - Create database, real CRM/Catalog
- Phase 1: TAA Infrastructure (2-3 days) - Build TAA agents
- Phase 2: Workflows (1-2 days) - H61/H62/H63 orchestration
- Phase 3: Testing (2-3 days) - Pytest suite, 80% coverage
- Phase 4: Hardening (0.5-1 day) - Monitoring, retries, security
- H0M framework applied to each phase
- KIO decision criteria defined
- Success metrics documented
- 9-12 day total timeline to production

**Use by agents:**
- Follow phase-by-phase execution plan
- Implement H0M + KIO decision framework
- Track success criteria
- Estimate effort accurately

**Commit:** `c62251639d`
**Status:** ✅ ACTIONABLE EXECUTION PLAN

---

### 4. **CG_AGENT_CONTRACT_V3.md**
**What:** CG agent specification for bus v3 protocol coordination
**Size:** 328 LOC (9.7 KB)
**Key Content:**
- Agent identity: `CG` (Research & Monetization Lead)
- Authority level: Analysis + Recommendation (not autonomous execution)
- Capabilities: Read files, analyze code, generate v3 messages
- Limitations: Cannot execute external APIs or trigger workflows
- Invocation patterns: Direct conversation or Issue #525 bus messages
- Output artifacts: Analysis reports, v3 bus messages, roadmaps, specifications
- Bus v3 message templates (exact JSON format)
- Example invocations and responses
- Constraints and honesty principles

**Use by agents:**
- Understand when/how to invoke CG
- Know what CG can/cannot do
- Follow v3 bus protocol for coordination
- Use CG for analysis, not execution

**Commit:** `56f365093a`
**Status:** ✅ COORDINATION SPECIFICATION

---

## 🔗 HOW AGENTS SHOULD USE THESE DOCUMENTS

### For CC (Claude Code):
1. Read **CG_AGENT_CONTRACT_V3.md** to understand your own constraints
2. Use **AGENT_ECOSYSTEM_AUDIT.md** as reference when analyzing new components
3. Apply frameworks from **ADVERSARIAL_ASSESSMENT_HONEST.md** (keep/integrate/omit)
4. Follow phases from **SCIENCE_DRIVEN_ROADMAP.md** for execution planning

### For TU (Team User / Human):
1. Start with **AGENT_ECOSYSTEM_AUDIT.md** to understand what exists
2. Read **ADVERSARIAL_ASSESSMENT_HONEST.md** for honest status (40% ready, not ready for launch)
3. Follow **SCIENCE_DRIVEN_ROADMAP.md** for Phase 0 foundation work
4. Use **CG_AGENT_CONTRACT_V3.md** to coordinate CG via Issue #525

### For CU, GH, GG (Other Agents):
1. Reference **AGENT_ECOSYSTEM_AUDIT.md** to find existing agents
2. Check **CG_AGENT_CONTRACT_V3.md** to invoke CG analysis
3. Use **SCIENCE_DRIVEN_ROADMAP.md** for timeline/effort estimates
4. Follow **ADVERSARIAL_ASSESSMENT_HONEST.md** framework for keep/integrate/omit decisions

---

## 📋 QUICK REFERENCE

| Question | Document | Section |
|----------|----------|---------|
| What agents exist? | AGENT_ECOSYSTEM_AUDIT.md | CANONICAL AGENT IMPLEMENTATIONS |
| How ready is H61? | ADVERSARIAL_ASSESSMENT_HONEST.md | EXECUTIVE SUMMARY |
| What should we do next? | SCIENCE_DRIVEN_ROADMAP.md | PHASE 0: FOUNDATION FIX |
| How do we invoke CG? | CG_AGENT_CONTRACT_V3.md | INVOCATION PATTERNS |
| What's the honest NNP score? | ADVERSARIAL_ASSESSMENT_HONEST.md | ADVERSARIAL NNP SCORING |
| How many days to production? | SCIENCE_DRIVEN_ROADMAP.md | TIMELINE |
| Which agents should we keep? | ADVERSARIAL_ASSESSMENT_HONEST.md | SECTION 6: KEEP/INTEGRATE/OMIT |
| What are the success criteria? | SCIENCE_DRIVEN_ROADMAP.md | PHASE SUCCESS CRITERIA |

---

## 🔄 BUS v3 MESSAGE TEMPLATE

All CG communication follows this schema (from `/aican/orchestrator/bus_schema_v3.py`):

```json
{
  "schema": "v3",
  "type": "STATUS | DIRECTIVE | COORDINATION | ASSESSMENT",
  "priority": "P0 | P1 | P2 | P3",
  "actor": "CG",
  "target": ["TU", "CC", "ALL"],
  "correlation_id": "generated-uuid",
  "idempotency_key": "generated-uuid",
  "timestamp": "ISO 8601",
  "pointers": {
    "document_name": "https://github.com/.../blob/main/DOCUMENT.md",
    "analysis": "https://github.com/.../blob/main/ANALYSIS.md"
  },
  "notes": "Human-readable summary"
}
```

---

## 🎯 STATUS

| Document | Committed | Pushed | In Repo | Accessible |
|----------|-----------|--------|---------|------------|
| AGENT_ECOSYSTEM_AUDIT.md | ✅ 4b252031c8 | ✅ | ✅ | ✅ |
| ADVERSARIAL_ASSESSMENT_HONEST.md | ✅ 775ed879d3 | ✅ | ✅ | ✅ |
| SCIENCE_DRIVEN_ROADMAP.md | ✅ c62251639d | ✅ | ✅ | ✅ |
| CG_AGENT_CONTRACT_V3.md | ✅ 56f365093a | ✅ | ✅ | ✅ |
| **This Index** | ✅ (current) | ⏳ (next push) | ✅ | ✅ |

---

## 🚀 NEXT STEPS

1. **For immediate execution:** Follow **SCIENCE_DRIVEN_ROADMAP.md** Phase 0
2. **For coordination:** Reference **CG_AGENT_CONTRACT_V3.md** and Issue #525
3. **For decision-making:** Apply **ADVERSARIAL_ASSESSMENT_HONEST.md** framework
4. **For reference:** Use **AGENT_ECOSYSTEM_AUDIT.md** as canonical agent inventory

---

**Last Updated:** 2025-11-16
**Framework:** AiCan Dev Scientific Method (SOP v24.1/v25.1)
**Compliance:** H0M + KIO decision framework, anti-hallucination protocol
**Maintained by:** CG (Claude Code) Agent

