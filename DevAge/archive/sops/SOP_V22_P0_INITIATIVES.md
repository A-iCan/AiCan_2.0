# [P0][SOP-V22] Activate Master Orchestrator & Remediate Critical Tooling

**Issue Type:** P0 Initiative Tracking  
**SOP Version:** v22.0  
**Correlation ID:** sop-v22-p0-activation  
**Created:** 2025-10-28  
**Owner:** AiCan DSM Governance Team

---

## Overview

This document tracks the two parallel P0 initiatives mandated by the final governance report, to be executed under the full enforcement of SOP v22.

The completion of these initiatives marks the formal transition from pre-launch phase to production-ready autonomous operations.

---

## Track 1 (P0): Activate the Master Orchestrator

### Objective

Ensure the `Master Orchestrator` subagent is running as a persistent, autonomous process that monitors the bus and correctly orchestrates all subagents.

### Mandated Framework

The Orchestrator's logic **MUST** be built with **LangGraph** and implement the **"Thinking/Non-Thinking"** dynamic routing protocol (SOP v20.2).

### Success Criteria

1. ✅ Orchestrator process running persistently
2. ✅ Bus monitoring active (polls `message_bus.jsonl` for new directives)
3. ✅ Task decomposition working (breaks down directives into subagent tasks)
4. ✅ Subagent coordination working (assigns tasks, manages dependencies)
5. ✅ RTR (Reasoning Trace Records) logged for all orchestration decisions
6. ✅ VARs (Verifiable Action Records) generated for all subagent executions
7. ✅ Integration with Student Pack observability platform (e.g., Sentry)
8. ✅ API calls funded by Student Pack Cloud Credits
9. ✅ First successful end-to-end task orchestration completed

### Technical Requirements

**Infrastructure:**
- LangGraph for stateful multi-agent logic
- Message bus integration (SOP v14 schema)
- VAP integration (SOP v18)
- Dual-Lane Trusted Bridge (SOP v17.3.1)

**Observability:**
- RTR logging to observability platform
- VAR logging to `DevAge/bus/var_bus.jsonl`
- Golden Signals monitoring (latency, errors, traffic, saturation)
- Budget tracking dashboard

**Security:**
- Secrets managed via approved secrets tool (e.g., Doppler)
- JWT lane authentication for privileged operations
- No secrets in code (P0 gate)

### Implementation Phases

#### Phase 1: Core Orchestrator Setup
- [ ] Install LangGraph dependencies
- [ ] Set up base Orchestrator process
- [ ] Implement bus monitoring loop
- [ ] Configure secrets management

#### Phase 2: Task Decomposition Logic
- [ ] Implement directive parsing
- [ ] Build task decomposition engine
- [ ] Create subagent registry
- [ ] Implement dependency resolution

#### Phase 3: Execution Coordination
- [ ] Build task assignment logic
- [ ] Implement subagent invocation
- [ ] Add error handling and retries
- [ ] Implement rollback mechanisms

#### Phase 4: Thinking/Non-Thinking Routing
- [ ] Implement complexity analysis
- [ ] Add model selection logic (Haiku vs. Sonnet vs. Opus)
- [ ] Implement budget tracking
- [ ] Add budget enforcement (alerts, hard stops)

#### Phase 5: Integration & Testing
- [ ] Connect to Student Pack observability platform
- [ ] Connect to Student Pack Cloud Credits
- [ ] Run smoke tests
- [ ] Execute first end-to-end mission
- [ ] Validate RTRs and VARs in observability dashboard

### Lead

**Primary:** CC (Code Orchestrator)  
**Supporting:** CU (Code Review), GH (GitHub Integration)

### Timeline

**Target Completion:** Week 2 of SOP v22 migration

---

## Track 2 (P0): Remediate the Verifiable Knowledge Acquisition Tool

### Objective

Perform a deep Root Cause Analysis of the `FailedParseError` in the Google Search tool and implement a robust, permanent fix.

### Background

The Google Search tool is critical for the system's ability to perform verifiable research and gather external intelligence. The current `FailedParseError` prevents the system from executing the Live Intelligence Ingestion Protocol (SOP v19.2), making the system "strategically blind."

### Success Criteria

1. ✅ Root cause of `FailedParseError` identified
2. ✅ Permanent fix implemented and tested
3. ✅ Full global research prompt executes successfully
4. ✅ Output correctly logged to bus as Verifiable Action Record (VAR)
5. ✅ No regression in other tool functionality
6. ✅ Documentation updated

### Technical Requirements

**Diagnostics:**
- Reproduce the error consistently
- Capture full stack trace
- Analyze input/output contracts
- Review API changes (if external service)

**Fix Implementation:**
- Address root cause (not symptoms)
- Add comprehensive error handling
- Implement validation and retry logic
- Add integration tests

**Verification:**
- VAR schema compliance
- Bus message logging
- Provenance tracking
- Golden Signals validation

### Implementation Phases

#### Phase 1: Root Cause Analysis
- [ ] Reproduce `FailedParseError` consistently
- [ ] Capture full error stack trace
- [ ] Review Google Search tool implementation
- [ ] Identify breaking changes (API, schema, dependencies)
- [ ] Document root cause

#### Phase 2: Fix Design
- [ ] Design robust fix addressing root cause
- [ ] Plan error handling strategy
- [ ] Design validation and retry logic
- [ ] Review fix with team

#### Phase 3: Implementation
- [ ] Implement fix
- [ ] Add comprehensive error handling
- [ ] Add input/output validation
- [ ] Update dependencies if needed

#### Phase 4: Testing
- [ ] Unit tests for fix
- [ ] Integration tests with VAP
- [ ] End-to-end test with global research prompt
- [ ] Regression tests for existing functionality

#### Phase 5: Verification & Documentation
- [ ] Verify VAR logging works correctly
- [ ] Verify bus message logging
- [ ] Update tool documentation
- [ ] Update SOP v19.2 if needed

### Lead

**Primary:** CU (Code Review - Red Team)  
**Supporting:** CC (Code Implementation), GH (Integration Testing)

### Timeline

**Target Completion:** Week 1 of SOP v22 migration

---

## Coordination Protocol

### Communication

All coordination for these initiatives must follow SOP v22 Phase 1-5 lifecycle:

1. **Phase 1:** Post directives to message bus with `correlation_id: sop-v22-p0-activation`
2. **Phase 2:** Orchestrator decomposes tasks (when available)
3. **Phase 3:** Subagents execute with VAR logging
4. **Phase 4:** Automated validation via status checks
5. **Phase 5:** Synthesis and reporting via AGENT_META

### Status Reporting

Weekly status updates must include:
- Completed tasks (checklist progress)
- Blockers and risks
- Golden Signals metrics (if applicable)
- Budget consumption
- Next week's priorities

### Quality Gates

All work must pass:
- **P0: Security** - No secrets in code, zero exploits
- **P1: Performance** - No regression in Golden Signals
- **P2: Quality** - Zero fabricated metrics, all claims verified

---

## Dependencies

### Track 1 Dependencies
- LangGraph library installation
- Student Pack observability platform setup
- Student Pack Cloud Credits activation
- Secrets management tool setup (e.g., Doppler)
- GitHub App installation (AiCan-Orchestrator)

### Track 2 Dependencies
- Access to Google Search tool codebase
- Error logs and diagnostics
- Test environment for reproduction
- Documentation access

### Cross-Track Dependencies
- Track 2 should complete before Track 1 to ensure knowledge acquisition works
- Both tracks share the VAP and bus infrastructure

---

## Success Metrics

### Track 1: Master Orchestrator

- **Uptime:** ≥ 99.9%
- **Orchestration Latency:** P95 ≤ 360ms
- **Task Success Rate:** ≥ 95%
- **Budget Efficiency:** ≥ 70% Non-Thinking (Haiku) usage
- **RTR Coverage:** 100% of orchestration decisions
- **VAR Coverage:** 100% of subagent executions

### Track 2: Google Search Tool

- **Error Rate:** 0% `FailedParseError`
- **Search Success Rate:** ≥ 99%
- **Response Time:** P95 ≤ 2s
- **VAR Logging:** 100% of searches
- **Regression Rate:** 0% on existing functionality

---

## Risks & Mitigation

### Track 1 Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| LangGraph integration complexity | Medium | High | Start with minimal viable implementation, iterate |
| Budget overruns during testing | Medium | Medium | Set strict budget limits, use Haiku for development |
| Observability platform integration issues | Low | Medium | Test integration early, have fallback logging |

### Track 2 Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| External API breaking changes | Medium | High | Add comprehensive error handling, version pinning |
| Root cause not identifiable | Low | High | Engage external experts if needed |
| Fix introduces regressions | Medium | Medium | Comprehensive regression testing |

---

## Completion Criteria

Both tracks are considered complete when:

1. ✅ All phase checklists are completed
2. ✅ All success criteria are met
3. ✅ All quality gates (P0, P1, P2) pass
4. ✅ Integration tests pass end-to-end
5. ✅ Documentation is updated
6. ✅ AGENT_META is generated with full provenance
7. ✅ Quarterly governance review approves

---

## References

- [SOP v22: Unified AgentOps Protocol](./SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md)
- [SOP v22 Compatibility Map](./SOP_V22_COMPATIBILITY_MAP.md)
- [SOP v18: Verifiable Action Protocol](./SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md)
- [SOP v19.1: Ultra Reasoning Mode](./SOP_V19_1_ULTRA_REASONING.md)
- [SOP v19.2: Live Intelligence Ingestion](./SOP_V19_2_LIVE_INTELLIGENCE.md)
- [SOP v20.2: Student Pack Integration](./SOP_V20_2_STUDENT_PACK.md)
- [GitHub App and Trusted Bridge](./GITHUB_APP_AND_TRUSTED_BRIDGE.md)

---

**Maintained by:** AiCan DSM Governance Team  
**Last Updated:** 2025-10-28  
**Status:** Active

---

**End of Document**
