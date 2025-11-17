# ADSM Orchestrator Agent v1

## Overview

The **ADSM Orchestrator Agent** is the single control point for managing the 600+ session pool and enforcing the AiCan Development Scientific Method (ADSM) framework. It prevents chaos through centralized coordination and ensures all work follows the H→E→X→V→S→P→R lifecycle.

## Mission

1. **Read Team Bus Issue #216** for H-state Issues (hypotheses)
2. **Dispatch work** to idle CC sessions from the 600-session pool
3. **Enforce ADSM Phases:** H → E → X → V → S → P → R (full lifecycle)
4. **Prevent chaos** by ensuring only ONE agent coordinates work
5. **Manage guardrails:** Margin floors (40%), latency budgets (P95 ≤5s), cost controls, zero-regression

## Architecture

### Components

- **BusCoordinator**: Reads GitHub Issues with `H-state` label from Team Bus #216
- **SessionPool**: Manages 600+ idle CC sessions
- **TaskDispatcher**: Assigns H-state work to idle sessions
- **LifecycleManager**: Monitors H→E→X→V→S→P→R progression
- **GuardrailEnforcer**: Validates margin floors, latency, costs, zero-regression

### Key Principles

✅ **H-State Isolation:** All H-states (hypotheses) MUST be Issues, not PRs
✅ **Preflight Protocol:** All work requires Bus coordination before execution
✅ **Single Dispatcher:** Only the Orchestrator opens work to the session pool
✅ **Zero-Regression:** aidsm_enforcement.yml gates every merge
✅ **Audit Trail:** All decisions logged immutably in workflow artifacts

## Workflow

```
┌─────────────────────────────────────────────────────┐
│  Team Bus Issue #216 (SSOT - Single Source of Truth) │
│  - Lists all H-state Issues                          │
│  - Tracks work status for each hypothesis            │
└────────────────┬────────────────────────────────────┘
                 │
                 ▼
         ┌──────────────────┐
         │  BusCoordinator  │ Read H-state Issues
         └────────┬─────────┘
                  │
         ┌────────▼──────────┐
         │  SessionPool      │ 600+ idle CC sessions
         └────────┬──────────┘
                  │
         ┌────────▼──────────────────┐
         │  TaskDispatcher           │ Assign work
         └────────┬──────────────────┘
                  │
         ┌────────▼──────────────────────────┐
         │  LifecycleManager                 │
         │  H→E→X→V→S→P→R progression      │
         └────────┬──────────────────────────┘
                  │
         ┌────────▼──────────────────────────┐
         │  GuardrailEnforcer                │
         │  - Margin floor (40%)             │
         │  - Latency (P95 ≤5s)              │
         │  - Cost controls                  │
         │  - Zero-regression                │
         └──────────────────────────────────┘
```

## Guardrails Enforced

### Financial Guardrails
- **Margin Floor:** All pricing must maintain ≥40% gross margin (H60 hard requirement)
- **Cost Limits:** Token costs must stay within budget (H59 ≤0.05/call, H60 ≤0.15/call)
- **Discount Cap:** Maximum 30% discount on any offer (monetization constraint)

### Performance Guardrails
- **Latency Budget:** P95 latency ≤5000ms for all operations
- **Throughput:** Minimum 100 offers/hour for H59, 50 quotes/hour for H60
- **Error Rate:** <1% timeout rate, <2% API errors

### Quality Guardrails
- **Sample Size:** n≥30 for all pilot experiments
- **Statistical Significance:** p<0.05 for hypothesis validation
- **Zero-Regression:** No code merge without passing ADSM checks

## Dispatch Rules

### Phase H (Hypothesis)
- **Entry:** New H-state Issue created with `H-state` label
- **Action:** BusCoordinator detects, posts to #216
- **Assignment:** No CC session assignment yet (phase is pure definition)
- **Duration:** Until ready to experiment (1-2 hours typical)

### Phase E (Experiment)
- **Entry:** Issue updated with `experiment-ready` label
- **Action:** SessionPool finds idle session, posts DIRECTIVE to #216
- **Assignment:** CC session begins building scientific test (data collection, baselines)
- **Duration:** 2-4 hours (real sample collection)

### Phase X (Execution)
- **Entry:** Experiment infrastructure ready, tagged `execution-ready`
- **Action:** TaskDispatcher marks as `execution-assigned`
- **Assignment:** CC session runs the agent implementation
- **Duration:** 4-8 hours (implementation + testing)

### Phase V (Validation)
- **Entry:** Agent code merged to feature branch
- **Action:** TaskDispatcher monitors validation workflow
- **Assignment:** Validation scripts collect real data (n≥30)
- **Duration:** 1-3 hours (automated validation)

### Phase S (Selection)
- **Entry:** Results meet success criteria (p<0.05)
- **Action:** Merge to main branch
- **Assignment:** ADSM governance workflow gates merge
- **Duration:** 30 minutes (merge + post-merge validation)

### Phase P (Promotion)
- **Entry:** Code in main, monitoring active
- **Action:** Feature flagged for gradual rollout
- **Assignment:** Operations team (not CC session)
- **Duration:** 1-7 days (canary → staging → production)

### Phase R (Retrospective)
- **Entry:** Feature fully live in production
- **Action:** Data analysis team reviews real-world performance
- **Assignment:** Analytics (not CC session)
- **Duration:** Ongoing (weekly retrospectives)

## Session Pool Management

The 600 available CC sessions are dispatched by phase:

| Phase | CC Sessions | Duration | Purpose |
|-------|------------|----------|---------|
| H | 1-2 | ~2h | Hypothesis creation + spec |
| E | 2-3 | ~3h | Experiment design + baselines |
| X | 1-2 | ~6h | Implementation + unit tests |
| V | 1 | ~2h | Validation + data collection |
| **Total Parallel** | 5-8 | ~13h per hypothesis | One full ADSM cycle |

**Scaling Formula:** 600 sessions ÷ 6 sessions per cycle = ~100 concurrent hypotheses under full orchestration

## Usage

### Reading Bus Directives

The Orchestrator periodically reads Issue #216 for:

```
[H-state] H61: Lead Scoring Agent
- Status: hypothesis-ready
- Assigned: none
- Next: awaiting CC session dispatch
```

### Dispatching Work

When Phase E is ready:

```
/task dispatch-h61
- Phase: E (Experiment)
- Session: CC-407 (idle)
- Duration: 3 hours
- Success Criteria: Baseline data collected, n≥30
```

### Monitoring Progression

Tracks Phase completion and gates merges:

```
H61 Progression:
  ✅ H (Hypothesis): Complete (1h)
  🔄 E (Experiment): In Progress (1.5h / 3h)
  ⏳ X (Execution): Pending
  ⏳ V (Validation): Pending
  ⏳ S (Selection): Pending
  ⏳ P (Promotion): Pending
  ⏳ R (Retrospective): Pending
```

## Next Implementation Phases

**v1 (Current):** Core orchestrator scaffold, read Bus, basic dispatch
**v2:** Full lifecycle monitoring (H→E→X→V→S→P→R)
**v3:** Predictive resource allocation (forecast next wave)
**v4:** Self-healing (auto-retry failed phases)
**v5:** Cost optimization (batch similar tasks)

## Critical Success Factors

1. **Single Source of Truth:** All work visible on Team Bus #216
2. **Exclusive Dispatcher:** Only Orchestrator opens new session work
3. **Immutable Audit Trail:** All decisions logged in workflow artifacts
4. **Hard Guardrails:** Margin floors, latency budgets enforced in code
5. **Statistical Rigor:** Only real data with p<0.05 gets promoted

## Activation Conditions

The Orchestrator is activated when:

✅ Platform is stable (builds passing)
✅ Process is disciplined (30 legacy PRs pruned)
✅ Governance is automated (aidsm_enforcement.yml live)
✅ 600 sessions are available (resource pool ready)
✅ Team Bus is SSOT (Issue #216 active)

**All conditions met as of 2025-11-15T09:30:00Z**

---

**Version:** 1.0
**Last Updated:** 2025-11-15
**Authority:** GG (Lead Strategist)
**Correlation ID:** gg-20251115-orchestrator-launch
