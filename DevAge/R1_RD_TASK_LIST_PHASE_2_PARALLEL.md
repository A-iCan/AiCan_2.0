# R&D Task List — Phase 2 Parallel Development (Non-Blocking)

**Date:** 2025-11-21
**Coordinator:** CC (Infrastructure)
**Assigned To:** CU1, CU2, CU4
**Status:** Ready for immediate assignment
**Blocking Rule:** Do NOT delay Phase 2 revenue execution

---

## Strategic Context

While user and CC2 execute Phase 2 revenue (warm intros + cold emails), R&D team works on:
1. **P0:** Autonomous agent completion (20% → 100%)
2. **P1:** Test suite repair (10-17 hours, non-critical path)
3. **P2:** MergeProof automation (parallel R&D)

**Critical Principle:** Revenue always wins. If R&D work delays Phase 2, **immediately stop R&D and support production.**

---

## P0: Autonomous Agent Completion (CU1/CU2)

**Current Status:** 20% complete (3 stub methods, missing 80% execution logic)
**Target:** 80% complete by 2025-12-04
**Owner:** CU1/CU2 (primary), CU4 (testing)
**Critical Path:** Agents must work for Phase 3 demo coordination

### P0.1: Review Autonomous Agent Code
**File:** `aican/agents/autonomous_tu_orchestrator.py`
**Task:** Identify missing methods and execution gaps
**Time:** 30 minutes
**Owner:** CU1
**Success Criteria:**
- [ ] List all 15+ missing methods
- [ ] Document expected behavior for each
- [ ] Identify blockers (dependencies, API calls)

### P0.2: Implement Core Execution Methods
**Target Methods:**
1. `poll_team_bus()` — Read messages from Team Bus
2. `execute_task()` — Execute delegated task
3. `handle_error()` — Error recovery
4. `report_status()` — Post status updates

**Time:** 5-7 hours (split across CU1/CU2)
**Owner:** CU1 (poll_team_bus) + CU2 (execute_task, handle_error)
**Success Criteria:**
- [ ] Each method callable without errors
- [ ] Methods integrate with TeamBusClient
- [ ] Error handling operational
- [ ] Status reporting functional

### P0.3: Add Persistence Layer
**Task:** Implement checkpointing so agents survive crashes
**Options:**
- Option A: SQLite (simple, local)
- Option B: Redis (distributed, better)

**Time:** 2-3 hours
**Owner:** CU2
**Success Criteria:**
- [ ] Agent state persisted to storage
- [ ] Recovery from crash works
- [ ] Tests pass

### P0.4: Integration Testing
**Task:** Test autonomous agents with real Team Bus messages
**Time:** 2-3 hours
**Owner:** CU4
**Success Criteria:**
- [ ] Agent receives Team Bus message
- [ ] Agent executes task
- [ ] Agent reports status
- [ ] All steps logged

---

## P1: Test Suite Repair (CU1/CU2 — After P0 if time permits)

**Reference:** `DevAge/TEST_SUITE_BROKEN_FILES_ANALYSIS.md`
**Total Time:** 10-17 hours
**Strategy:** Do in phases; stop if Phase 2 needs support

### P1.1: Quick Wins (1-2 hours)
**Owner:** CU1
**Tasks:**
- [ ] Fix missing CLI module imports (2 files, 30 min)
- [ ] Add missing integrations exports (1 file, 15 min)
- [ ] Fix pytest marker config (1 file, 5 min)
- [ ] Remove `__init__` from test classes (5 files, 1 hour)

### P1.2: Medium Effort (1-2 hours)
**Owner:** CU2
**Tasks:**
- [ ] Fix KIODecision imports (3 files, 1 hour)
- [ ] Create missing test data files (1 file, 30 min)
- [ ] Add cloud_init persistence stub (15 min)

### P1.3: Complex (4-6 hours — Defer if Phase 2 needs support)
**Owner:** CU1/CU2
**Tasks:**
- [ ] Trace and fix circular imports (6 files, 4-6 hours)

---

## P2: MergeProof Automation (CU1/CU2 — Nights/Weekends)

**Current Status:** 20% complete
**Target:** Ready for Phase 2 pilot by 2025-12-04
**Owner:** CU2 (primary)
**Note:** Do NOT use for Phase 2 revenue (uses manual audits instead)

### P2.1: Real Code Analysis Engine
**Task:** Build actual code quality analyzer (currently API returns hardcoded 0.85)
**Time:** 5-7 hours
**Success Criteria:**
- [ ] Analyzes real Python code
- [ ] Detects actual issues (not hardcoded)
- [ ] Returns valid 0-100 score

### P2.2: Lighthouse Integration
**Task:** Wire real Lighthouse metrics (currently hardcoded)
**Time:** 2-3 hours
**Success Criteria:**
- [ ] Calls real Lighthouse API
- [ ] Returns actual perf/access/SEO scores
- [ ] No hardcoded fake data

### P2.3: CI Bot Foundation
**Task:** Create CI bot that runs in GitHub workflows
**Time:** 3-4 hours
**Success Criteria:**
- [ ] Bot triggers on PR
- [ ] Analyzes code changes
- [ ] Comments on PR with findings

---

## P3: Autonomous Email Agent (Optional — If P0 Complete)

**Task:** Automate Phase 2 follow-up emails
**Owner:** CU2
**Time:** 4-5 hours
**Note:** Only if Phase 2 email execution lags

---

## Daily Standup Requirements

**Every morning 6am (before Phase 2 execution starts):**

CU1/CU2/CU4 post to Team Bus:
```
P0 Status:
- [ ] Autonomous agent review complete
- [ ] Execution methods implemented: X/4
- [ ] Persistence layer: __ %
- [ ] Integration tests: __ %

P1 Status:
- [ ] Quick wins complete
- [ ] Medium effort: __ %
- [ ] Blockers: [list]

P2 Status:
- [ ] Code analyzer: __ %
- [ ] Lighthouse integration: __ %
- [ ] CI bot: __ %

Blockers:
- [If any]

Next 24 hours:
- [Planned work]
```

---

## Critical Blocking Rules

**IF Phase 2 Revenue Needs Support:**
1. CU1/CU2 IMMEDIATELY stop R&D work
2. Assist CC2 with email setup/tracking
3. Support user with demo/closing if needed
4. Revenue always wins

**IF R&D Blocker Emerges:**
1. Post to Team Bus immediately
2. Do NOT continue on blocked task
3. Switch to different task
4. Escalate to GG if critical

---

## Success Metrics

**P0 Success:** Autonomous agents 80%+ complete, integration tested
**P1 Success:** Quick wins 100% done, medium effort 80%+ done
**P2 Success:** MergeProof automation ready for Phase 2 pilot

**Bonus:** If all three complete by 2025-12-04, project is ready for Phase 3 automation

---

## Resource Allocation (13-Day Sprint)

| Team | Phase 2 | R&D | Total |
|------|---------|-----|-------|
| User | 8-10 hrs | 0 hrs | 8-10 hrs |
| CC2 | 4-5 hrs | 0 hrs | 4-5 hrs |
| CU1 | 0 hrs | 8-10 hrs | 8-10 hrs |
| CU2 | 0 hrs | 8-10 hrs | 8-10 hrs |
| CU4 | 0 hrs | 3-4 hrs | 3-4 hrs |
| **Total** | **13 hrs** | **27-34 hrs** | **40-47 hrs** |

**Parallel Execution:** Both streams active simultaneously
**Non-Blocking:** R&D can be interrupted without affecting Phase 2

---

## References

- `DevAge/TEST_SUITE_BROKEN_FILES_ANALYSIS.md` — Detailed test failures
- `aican/agents/autonomous_tu_orchestrator.py` — Implementation target
- `PHASE_2_EXECUTION_PLAN_REVISED.md` — Revenue execution plan
- `.claude/commands/bus.md` — Team Bus coordination

---

**Status:** Ready for team assignment
**Next Step:** CG posts this to Team Bus, CU1/CU2/CU4 acknowledge and begin P0

