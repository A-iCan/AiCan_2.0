# SOP v22 Compatibility Map

**Version:** 22.0  
**Effective:** 2025-10-27  
**Purpose:** Explicit mapping of SOP v22 to prior protocols, preservations, and supersessions

---

## Overview

SOP v22 is **additive and integrative**, not destructive. This document maps:

1. **What is Preserved** - Prior SOPs that remain authoritative in their domain
2. **What is Functionally Superseded** - Prior SOPs replaced by equivalent v22 mechanisms
3. **What is Formalized** - Practices elevated from implicit to explicit protocol

---

## §1. Preserved Protocols (Remain Active)

### SOP v14: Bus Communication Schema

**Status:** ✅ **Active, Referenced**  
**Location:** `DevAge/SOP_v14_BUS_SCHEMA.md`  
**Purpose:** JSONL message format for agent coordination

**Preserved Elements:**
- Message schema (from, to, priority, sop, type, ts, correlation_id, stream, payload)
- Agent identifiers (CU, CC, CD, CG, GG, GH, TU)
- Message types (STATUS, COORDINATION, ASSESSMENT, TELEMETRY)
- Atomic write protocol
- Verification requirements

**SOP v22 Relationship:**
- **Extends:** v22 requires `sop: v22.0` field in messages
- **Adds:** AGENT_META provenance linking to Bus messages
- **Preserves:** All v14 schema fields remain valid

**Migration:** Agents emit both `sop: v22.0` and v14-compliant messages.

---

### SOP v18: Verifiable Action Protocol (VAP)

**Status:** ✅ **Active, Referenced**  
**Location:** `docs/SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md`  
**Purpose:** Execution logging and audit trail via VARs

**Preserved Elements:**
- VAR schema (agent_id, correlation_id, command, exit_code, stdout, stderr, artifacts)
- Verifiable Execution Engine (`bin/run-and-log.sh`)
- VAR bus (`DevAge/bus/var_bus.jsonl`)
- Enforcement for P0/P1 operations

**SOP v22 Relationship:**
- **Integrates:** Phase 3 (Subagent Execution) mandates VAP for all execution
- **Adds:** Provenance linking from AGENT_META → VARs
- **Preserves:** VAR schema unchanged, `bin/run-and-log.sh` continues to work

**Migration:** Subagents MUST use VAP. Core Agents link VARs in AGENT_META.

---

### SOP v17.2: MergeProof + Canary Rollout

**Status:** ✅ **Active, Referenced**  
**Locations:** `docs/MERGEPROOF_SOP_V17_2.md`, `docs/CANARY_ROLLOUT_SOP_V17_2.md`  
**Purpose:** Statistical validation and safe rollout

**Preserved Elements:**
- **MergeProof:** SVC calculation, Wilson 95% CI, compliant cohort filtering, H0M gates
- **Canary:** Staged rollout (dev → canary → prod), rollback plan, label policy

**SOP v22 Relationship:**
- **Integrates:** SVC metrics in AGENT_META, H0M gates in Phase 4 (Orchestrator Synthesis)
- **Adds:** KIO/NNP scoring alongside SVC
- **Preserves:** MergeProof dry-run workflow, canary labels

**Migration:** PRs include both AGENT_META (v22) and AGENT_META fields from v17.2 (confidence, h0m).

---

### SOP v17.3.1: Dual-Lane Secure Relay

**Status:** ✅ **Active, Referenced**  
**Locations:** `DevAge/docs/HMAC_VERIFICATION_GUIDE.md`, `DevAge/bus/outbox/sop_v17_3_1_envelopes.jsonl`  
**Purpose:** Cryptographic verification for agent-to-GitHub communication

**Preserved Elements:**
- **HMAC Lane:** `RELAY_HMAC_SECRET`, HMAC-SHA256 signatures for sandbox/browser agents
- **JWT Lane:** `SERVICE_JWT_PUBLIC_KEY`, RS256 signatures for server agents
- **Verification workflow:** `repository_dispatch` signature checks
- **Provenance logging:** Origin tracking, replay prevention

**SOP v22 Relationship:**
- **Integrates:** §8 (GitHub App and Trusted Bridge) mandates Dual-Lane for all coordination
- **Adds:** Orchestrator as privileged dispatcher (JWT lane)
- **Preserves:** HMAC verification script, envelope format

**Migration:** All agents use HMAC lane. Orchestrator uses JWT lane when available.

---

## §2. Functionally Superseded Protocols

### SOP v17.6: Unified Readiness Report

**Status:** ⚠️ **Functionally Superseded**  
**Location:** No canonical file (narrative document)  
**Replaced By:** SOP v22 §4 Phase 4 (Orchestrator Mission Synthesis)

**Why Superseded:**
- v17.6 was a narrative checklist for manual readiness assessment
- v22 formalizes automated synthesis via Orchestrator
- AGENT_META captures all readiness data (H0M gates, SVC, KIO, Golden Signals)

**Migration Path:**
- Manual readiness reports → Orchestrator-generated synthesis in PR body
- Checklist items → H0M gates (p0_security, p1_performance, p2_quality)
- Approval flow → Conformance workflow + required status checks

**Backward Compatibility:**
- v17.6 checklists remain valid for human review
- Orchestrator synthesis includes superset of v17.6 data

---

## §3. Formalized Practices (Implicit → Explicit)

### Thinking/Non-Thinking Routing

**Prior State:** Ad-hoc model selection (Sonnet for complex, Haiku for simple)  
**SOP v22 Formalization:** §5 Dynamic Routing Policy with budget enforcement

**Changes:**
- Explicit criteria for Thinking vs. Non-Thinking tasks
- Default to Non-Thinking (Haiku 4.5) for cost efficiency
- Thinking tasks count 3x against budget
- User approval required for Opus

---

### Two-Tier Architecture

**Prior State:** Core Agents (CU, CC) sometimes executed directly  
**SOP v22 Formalization:** §3 strict separation of Core Agents (interface) and Subagents (execution)

**Changes:**
- Core Agents MUST NOT execute without Orchestrator mediation
- Subagents have no user interaction or coordination capability
- Orchestrator owns task decomposition, dependency resolution, error handling

---

### F²S² Principles

**Prior State:** Implicit performance/safety goals  
**SOP v22 Formalization:** §2 explicit F²S² enforcement

**Changes:**
- Fast: P95 ≤ 360ms (coordination), ≤ 2s (execution)
- Safe: Zero-tolerance security, VAP mandatory
- Simple: Single responsibility, minimal coupling
- Scalable: Stateless, horizontal scaling, bounded resources

---

### AGENT_META with Provenance

**Prior State:** AGENT_META existed (v17.2) but limited fields  
**SOP v22 Formalization:** §7 comprehensive schema with provenance links

**Added Fields:**
- `orchestrator_mission_id` - Links to Orchestrator mission
- `subagent_tasks` - Array of Subagent executions with VAR IDs
- `kio_score` - KIO/NNP decision score
- `svc_context` - SVC metrics with CI
- `provenance.bus_messages` - Links to Bus coordination
- `provenance.var_records` - Links to VAR execution logs

---

## §4. Protocol Version Crosswalk

| Feature | v14 | v18 | v17.2 | v17.3.1 | v22 |
|---------|-----|-----|-------|---------|-----|
| Bus Schema | ✅ | ➖ | ➖ | ➖ | ✅ (extends) |
| VAP/VARs | ➖ | ✅ | ➖ | ➖ | ✅ (integrates) |
| H0M Gates | ➖ | ➖ | ✅ | ➖ | ✅ (formalizes) |
| SVC Metrics | ➖ | ➖ | ✅ | ➖ | ✅ (formalizes) |
| HMAC Verification | ➖ | ➖ | ➖ | ✅ | ✅ (integrates) |
| JWT Lane | ➖ | ➖ | ➖ | ✅ | ✅ (integrates) |
| AGENT_META | ➖ | ➖ | ✅ (basic) | ➖ | ✅ (comprehensive) |
| Two-Tier Arch | ➖ | ➖ | ➖ | ➖ | ✅ (new) |
| Orchestrated C2 | ➖ | ➖ | ➖ | ➖ | ✅ (new) |
| Thinking Routing | ➖ | ➖ | ➖ | ➖ | ✅ (new) |
| F²S² Enforcement | ➖ | ➖ | ➖ | ➖ | ✅ (new) |
| Provenance Links | ➖ | ➖ | ➖ | ✅ (partial) | ✅ (comprehensive) |

**Legend:**
- ✅ = Defined/Active
- ➖ = Not Defined
- (extends) = Backward compatible extension
- (integrates) = Incorporated without changes
- (formalizes) = Implicit practice made explicit
- (new) = Net new capability

---

## §5. Migration Timeline

### Immediate (All Agents)

1. ✅ Read SOP v22 and this compatibility map
2. ✅ Understand preserved vs. superseded protocols
3. ✅ Emit `sop: v22.0` in new Bus messages (v14 schema still valid)
4. ✅ Include AGENT_META in new PRs (v22 schema)

### Week 1 (Core Agents)

1. Update directive logic to emit to Orchestrator (not direct Subagent calls)
2. Link provenance in AGENT_META (Bus messages, VARs)
3. Adopt Thinking/Non-Thinking routing policy

### Week 2 (Subagents + Orchestrator)

1. Deploy Orchestrator with Phase 1-5 lifecycle
2. Migrate Subagents to emit VARs (VAP/SOP v18)
3. Enable conformance workflow (`.github/workflows/sop-v22-conformance.yml`)

### Week 3 (Integration)

1. Add GitHub App secrets (GITHUB_APP_PRIVATE_KEY, etc.)
2. Add Trusted Bridge secrets (RELAY_HMAC_SECRET, SERVICE_JWT_PUBLIC_KEY)
3. Run smoke tests (see Integration Guide)

### Week 4 (Enforcement)

1. Enable conformance workflow as required status check
2. Monitor SVC metrics for regressions
3. Quarterly governance review of Golden Signals

---

## §6. Compatibility Matrix

### Can I still use...?

| Protocol/Tool | SOP v22 Compatible? | Notes |
|---------------|---------------------|-------|
| v14 Bus messages | ✅ Yes | Add `sop: v22.0` field |
| VAP/VARs | ✅ Yes | Mandatory for Subagents |
| MergeProof dry-run | ✅ Yes | Include SVC in AGENT_META |
| HMAC signatures | ✅ Yes | Required for `repository_dispatch` |
| `bin/run-and-log.sh` | ✅ Yes | Unchanged, use with Subagents |
| Direct Subagent calls from Core Agents | ❌ No | Use Orchestrator |
| v17.6 readiness checklist | ⚠️ Optional | Replaced by Orchestrator synthesis |

---

## §7. Glossary of Changes

### New Terms in v22

- **Core Agent:** User-facing interface, no execution (CU, CC, CD, CG, GG)
- **Subagent:** Execution-only worker (BuildAgent, TestAgent, etc.)
- **Orchestrator:** Mediates Core Agents → Subagents, owns lifecycle
- **Orchestrated C2 Lifecycle:** 5-phase flow (Intake → Decomposition → Execution → Synthesis → Delivery)
- **Thinking/Non-Thinking Routing:** Dynamic model selection based on complexity
- **F²S²:** Fast, Safe, Simple, Scalable (core principles)
- **KIO/NNP:** Keep-Integrate-Omit / Net New Positive (decision score 0.0-1.0)

### Renamed/Refactored Terms

- **"Execution Agent"** (old) → **Subagent** (v22)
- **"Coordination Agent"** (old) → **Core Agent** (v22)
- **"Readiness Report"** (v17.6) → **Orchestrator Mission Synthesis** (v22)

---

## §8. Frequently Asked Questions

### Q: Do I need to rewrite existing code to adopt v22?

**A:** No. Emit `sop: v22.0` in new messages, include AGENT_META in new PRs, and route execution through Orchestrator. Existing v14/v18/v17.2/v17.3.1 code continues to work.

### Q: What happens to v17.6 readiness reports?

**A:** They are functionally replaced by Orchestrator-generated synthesis (AGENT_META). You can still use manual checklists for human review, but Orchestrator provides superset of v17.6 data.

### Q: Can I skip AGENT_META for low-risk PRs?

**A:** Use label `sop-v22-exempt` to bypass conformance checks. However, AGENT_META is recommended for all agent-generated PRs to maintain audit trail.

### Q: Is HMAC verification required for all messages?

**A:** Yes, for `repository_dispatch` events. Direct Bus writes (file append) do not require HMAC, but must follow v14 atomic write protocol.

### Q: How do I know if my PR is v22 compliant?

**A:** The conformance workflow (`.github/workflows/sop-v22-conformance.yml`) checks for `sop: v22` and valid AGENT_META. Required status check must pass.

---

## §9. References

- **SOP v22:** [Unified AgentOps Protocol](./SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md)
- **SOP v14:** [Bus Communication Schema](../DevAge/SOP_v14_BUS_SCHEMA.md)
- **SOP v18:** [Verifiable Action Protocol](./SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md)
- **SOP v17.2:** [MergeProof](./MERGEPROOF_SOP_V17_2.md), [Canary Rollout](./CANARY_ROLLOUT_SOP_V17_2.md)
- **SOP v17.3.1:** [HMAC Verification Guide](../DevAge/docs/HMAC_VERIFICATION_GUIDE.md)
- **Integration Guide:** [GitHub App and Trusted Bridge](./GITHUB_APP_AND_TRUSTED_BRIDGE.md)

---

**Maintained by:** AiCan DSM Governance Team  
**Last Updated:** 2025-10-27  
**Status:** Active
