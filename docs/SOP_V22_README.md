# SOP v22: Project Veritas - Final Governance Implementation

This directory contains the complete implementation of **SOP v22: The Unified AgentOps Protocol**, the final, authoritative governance framework for the AiCan DSM (Distributed State Machine) system.

## 🎯 What is SOP v22?

SOP v22 synthesizes all validated learnings from operational history into a single, unified, and non-negotiable framework for autonomous agent operations. It establishes a "Scientific Notebook" brought to life—an evidence-first system where every action is auditable, every decision is traceable, and every claim is backed by data.

**Core Principle:** *True autonomy is not the absence of human oversight, but the presence of verifiable, immutable proof.*

## 📚 Documentation Structure

### Core Protocol Documents

1. **[SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md](./SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md)** (576 lines)
   - The complete, authoritative protocol specification
   - Defines the two-tiered architecture (Core Agents + Subagents)
   - Specifies the five-phase workflow (Intent → Orchestration → Execution → Validation → Reporting)
   - Establishes F²S² principles (Fast, Safe, Simple, Scalable)
   - Mandates KASD → H0M → KIO decision framework
   - Required reading for all agents

2. **[SOP_V22_COMPATIBILITY_MAP.md](./SOP_V22_COMPATIBILITY_MAP.md)** (318 lines)
   - Maps SOP v22 to prior protocols (v14, v18, v17.2, v17.3.1)
   - Identifies preserved, superseded, and formalized practices
   - Provides migration timeline and compatibility matrix
   - Answers "Can I still use...?" questions

3. **[SOP_V22_P0_INITIATIVES.md](./SOP_V22_P0_INITIATIVES.md)** (311 lines)
   - Tracks the two parallel P0 initiatives:
     - Track 1: Master Orchestrator Activation (LangGraph + Student Pack)
     - Track 2: Google Search Tool Remediation (Fix FailedParseError)
   - Defines success criteria, phases, and metrics
   - Establishes coordination protocol and quality gates

4. **[SOP_V22_ACTIVATION_GUIDE.md](./SOP_V22_ACTIVATION_GUIDE.md)** (187 lines)
   - Step-by-step guide to activate and use SOP v22
   - Testing procedures and troubleshooting
   - Migration timeline (4 weeks)
   - Quick reference for common tasks

## 🚀 Quick Start

### 1. Verify Infrastructure

```bash
bash scripts/activate-sop-v22.sh
```

This verifies all SOP v22 components are in place.

### 2. Read the Protocol

Start with the [Activation Guide](./SOP_V22_ACTIVATION_GUIDE.md), then read the [full protocol](./SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md).

### 3. Create P0 Tracking Issue

Use the GitHub issue template:
- Go to Issues → New Issue
- Select "SOP v22 P0 Initiative Tracking"
- Fill in the details (template is pre-populated)
- Create issue

Alternatively, copy the content from [SOP_V22_P0_INITIATIVES.md](./SOP_V22_P0_INITIATIVES.md) manually.

### 4. Post Coordination Message

```bash
bash scripts/post-sop-v22-activation.sh
```

This posts a formal coordination message to the bus announcing SOP v22 activation.

### 5. Begin Migration

Follow the [4-week migration timeline](./SOP_V22_ACTIVATION_GUIDE.md#migration-timeline).

## 🛠️ Available Scripts

### Verification & Activation

- **`scripts/activate-sop-v22.sh`** - Verify all SOP v22 infrastructure is in place
- **`scripts/test-sop-v22-conformance.sh`** - Test conformance checks locally
- **`scripts/sopv22_repo_guard.sh`** - Enforce workflow whitelist

### Bus Integration

- **`scripts/post-sop-v22-activation.sh`** - Post activation coordination message to bus

### Workflows

- **`.github/workflows/sop-v22-conformance.yml`** - Automatic conformance checks on PRs
- **`.github/workflows/sopv22-repo-guard.yml`** - Workflow guardrails enforcement

### Issue Templates

- **`.github/ISSUE_TEMPLATE/sop_v22_p0_initiatives.yml`** - Template for P0 initiatives tracking

## 📋 Key Concepts

### Two-Tiered Architecture

- **Tier 1: Core Agents** (GG, CG, CC, CU, CD) - User interface, no execution
- **Tier 2: Subagents** (Tu, Master Orchestrator, etc.) - Autonomous execution, no user interaction

### Five-Phase Workflow

1. **User Intent** - Core Agent translates user goal to directive
2. **Autonomous Orchestration** - Master Orchestrator decomposes and assigns tasks
3. **Verifiable Execution** - Subagents execute with VAR logging
4. **Automated Validation** - GitHub Actions run status checks
5. **Synthesis & Reporting** - Results synthesized with AGENT_META

### Decision Framework

- **KASD** - Know → Assess → Strategize → Delegate
- **H0M** - Hypothesis → Outcome → Measurement (statistical validation)
- **KIO** - Keep (≥0.70) / Integrate (0.40-0.69) / Omit (<0.40)

### Quality Gates

- **P0: Security** - Zero tolerance (no secrets, zero exploits)
- **P1: Performance** - Statistical validation (p < 0.05, effect size ≥ 20%)
- **P2: Quality** - Zero fabrication (hallucination ratio ≤ 5%)

## 🎯 P0 Initiatives

### Track 1: Master Orchestrator Activation

**Objective:** Deploy persistent Master Orchestrator using LangGraph

**Key Features:**
- Stateful multi-agent logic (LangGraph)
- Thinking/Non-Thinking dynamic routing
- Budget tracking (Student Pack Cloud Credits)
- RTR and VAR logging
- Integration with observability platform (Sentry)

**Timeline:** Week 2 of migration

### Track 2: Google Search Tool Remediation

**Objective:** Fix FailedParseError permanently

**Phases:**
1. Root Cause Analysis
2. Fix Design
3. Implementation
4. Testing
5. Verification & Documentation

**Timeline:** Week 1 of migration

## 🔍 Quality Metrics

### Track 1: Master Orchestrator
- Uptime: ≥ 99.9%
- Orchestration Latency: P95 ≤ 360ms
- Task Success Rate: ≥ 95%
- Budget Efficiency: ≥ 70% Non-Thinking usage
- Coverage: 100% RTR and VAR logging

### Track 2: Google Search Tool
- Error Rate: 0% FailedParseError
- Search Success Rate: ≥ 99%
- Response Time: P95 ≤ 2s
- VAR Logging: 100% of searches
- Regression Rate: 0%

## 📊 AGENT_META Format

All agent-generated PRs must include:

```html
<!--AGENT_META
{
  "sop": "v22.0",
  "correlation_id": "unique-uuid",
  "agent_id": "CC|CU|GH|...",
  "orchestrator_mission_id": "mission-uuid",
  "kio_score": 0.85,
  "h0m_gates": {
    "p0_security": "pass",
    "p1_performance": "pass",
    "p2_quality": "pass"
  },
  "provenance": {
    "bus_messages": ["DevAge/bus/message_bus.jsonl:12345"],
    "var_records": ["DevAge/bus/var_bus.jsonl:789"]
  }
}
-->
```

## 🚨 Important Notes

### What's Required

✅ All new PRs must include `sop: v22.0` declaration  
✅ Agent PRs must include AGENT_META block  
✅ All execution must go through Master Orchestrator  
✅ All actions must generate VARs (Verifiable Action Records)  
✅ Security gates (P0) have zero tolerance  

### What's Optional

⚠️ Use `sop-v22-exempt` label for:
- Emergency hotfixes
- Documentation-only changes
- Non-agent PRs

### What's Preserved

✅ SOP v14 Bus Schema (with `sop: v22.0` field added)  
✅ SOP v18 VAP/VARs (mandatory for subagents)  
✅ SOP v17.2 MergeProof and Canary Rollout  
✅ SOP v17.3.1 Dual-Lane Trusted Bridge  

## 🔗 Related Documents

### Prerequisites
- [SOP v14: Bus Communication Schema](../DevAge/SOP_v14_BUS_SCHEMA.md)
- [SOP v18: Verifiable Action Protocol](./SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md)
- [SOP v17.2: MergeProof](./MERGEPROOF_SOP_V17_2.md)
- [SOP v17.3.1: HMAC Verification](../DevAge/docs/HMAC_VERIFICATION_GUIDE.md)

### Infrastructure
- [GitHub App and Trusted Bridge](./GITHUB_APP_AND_TRUSTED_BRIDGE.md)
- [Agent Deployment Guide](./AGENT_DEPLOYMENT_GUIDE.md)

### Testing & Validation
- [Quality Contract](./QUALITY_CONTRACT.md)
- [Operational Runbook](./OPERATIONAL_RUNBOOK.md)

## 📞 Support

### For SOP v22 Questions
1. Check [FAQ in Compatibility Map](./SOP_V22_COMPATIBILITY_MAP.md#8-frequently-asked-questions)
2. Review [Activation Guide troubleshooting](./SOP_V22_ACTIVATION_GUIDE.md#troubleshooting)
3. Create issue with labels: `sop-v22`, `question`

### For Implementation Help
1. Review [P0 Initiatives document](./SOP_V22_P0_INITIATIVES.md)
2. Check phase checklists for your track
3. Post to coordination bus with `correlation_id: sop-v22-p0-activation`

## 🎓 Learning Path

1. **Day 1:** Read Activation Guide + Executive Summary of Protocol
2. **Day 2:** Read full Protocol (sections 1-6)
3. **Day 3:** Read full Protocol (sections 7-11) + Compatibility Map
4. **Day 4:** Study P0 Initiatives + Run verification scripts
5. **Week 1+:** Begin migration following timeline

## 📈 Success Criteria

SOP v22 is considered successfully activated when:

1. ✅ All documentation is in place and comprehensive
2. ✅ Conformance workflow is enabled as required status check
3. ✅ P0 tracking issue is created and monitored
4. ✅ Track 1 (Orchestrator) completes Phase 5
5. ✅ Track 2 (Google Search) completes Phase 5
6. ✅ First successful end-to-end orchestrated mission
7. ✅ Golden Signals dashboard is live
8. ✅ Quarterly governance review approves

---

**Version:** 22.0  
**Effective Date:** 2025-10-28  
**Maintained by:** AiCan DSM Governance Team  
**Status:** Active

---

*"True autonomy is not the absence of human oversight, but the presence of verifiable, immutable proof."* - SOP v22 Core Principle
