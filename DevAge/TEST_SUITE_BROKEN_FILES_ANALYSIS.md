# Test Suite Infrastructure Analysis — Broken Files Documentation

**Date:** 2025-11-21
**Assessor:** CC (Adversarial Analysis)
**Purpose:** Document root causes of 20+ test failures for R&D prioritization
**Status:** Not blocking Phase 2 revenue (can be fixed in parallel)

---

## Summary

The test suite has **20+ broken test files** preventing comprehensive baseline metrics. This analysis documents each failure and recommended fix priority.

**Total Test Files Affected:** 20+
**Tests Collectible (Despite Errors):** 1,041
**Critical Path Impact:** NONE (Phase 2 uses manual audits, not test metrics)

---

## Category 1: Missing Module Imports (13 files)

### A. Missing `aican.agents.io.team_bus_schema`

**Affected Files:**
- `tests/agents/test_read_orchestrator.py:5`

**Error:**
```
ModuleNotFoundError: No module named 'aican.agents.io.team_bus_schema'
```

**Root Cause:** Module was refactored; old import path no longer exists
**Fix:** Update import to correct path (likely `aican.agents.io_agents.team_bus_schema` or similar)
**Priority:** P1 (team bus coordination depends on this)
**Time to Fix:** 15-30 minutes

---

### B. Missing `aican.cli` Modules

**Affected Files:**
- `tests/cli/test_cloud_detector.py:11` — Missing `aican.cli.cloud_detector`
- `tests/cli/test_deploy.py:10` — Missing `aican.cli.deploy`

**Error:**
```
ModuleNotFoundError: No module named 'aican.cli.cloud_detector'
ModuleNotFoundError: No module named 'aican.cli.deploy'
```

**Root Cause:** CLI modules not implemented yet
**Fix:** Either implement `aican/cli/` modules OR skip tests until implemented
**Priority:** P3 (CLI not part of core execution)
**Time to Fix:** 1-2 hours (if implementing) or 5 min (if skipping)

---

### C. Missing `aican.integrations.ReadClient`

**Affected Files:**
- `tests/integration/test_read_integration.py:17`

**Error:**
```
ImportError: cannot import name 'ReadClient' from 'aican.integrations'
```

**Root Cause:** ReadClient not exported from integrations module
**Fix:** Add `ReadClient` to `aican/integrations/__init__.py`
**Priority:** P2 (integration tests, not critical path)
**Time to Fix:** 10-15 minutes

---

### D. Missing `aican.persistence.cloud_init`

**Affected Files:**
- `tests/test_database_bootstrap.py:30`

**Error:**
```
ModuleNotFoundError: No module named 'aican.persistence.cloud_init'
```

**Root Cause:** Persistence module incomplete
**Fix:** Implement or create stub for `aican/persistence/cloud_init.py`
**Priority:** P2 (database bootstrap, important but not urgent)
**Time to Fix:** 30-45 minutes

---

## Category 2: Undefined Symbols (5 files)

### E. Missing `KIODecision` Symbol

**Affected Files:**
- `tests/test_h1_e1_cg_orchestrator.py` — NameError: name 'KIODecision' is not defined
- `tests/test_h2_e1_tier1_agent_pack.py` — NameError: name 'KIODecision' is not defined
- `tests/test_h3_e1_email_agents.py` — NameError: name 'KIODecision' is not defined

**Error:**
```
NameError: name 'KIODecision' is not defined
```

**Root Cause:** `KIODecision` class removed/renamed; old tests still reference it
**Fix:** Replace with correct class (likely from `aican.kio` module) or remove tests
**Priority:** P1 (affects orchestration tests)
**Time to Fix:** 20-30 minutes per file

---

## Category 3: Collection/Configuration Errors (2 files)

### F. Invalid Test Marker Configuration

**Affected Files:**
- `tests/functional/test_product_agent_h59.py`

**Error:**
```
Failed: 'functional' not found in `markers` configuration option
```

**Root Cause:** pytest marker 'functional' not defined in `pytest.ini`
**Fix:** Add `functional` marker to pytest configuration
**Priority:** P3 (low impact)
**Time to Fix:** 5 minutes

---

### G. Invalid Test Class Constructors

**Affected Files:**
- `tests/test_agent.py:16` — TestAgent class has `__init__`
- `tests/test_aio_system.py:55` — TestProgress class has `__init__`
- `tests/test_contracts.py:20` — TestAgent class has `__init__`
- `tests/test_enhanced_coding_agents.py:112` — TestRunner class has `__init__`
- `tests/test_error_handling_system.py:35` — TestErrorHandlingSystem class has `__init__`
- `tests/test_n8n_langgraph_integration.py:18` — TestResult dataclass

**Error:**
```
PytestCollectionWarning: cannot collect test class 'ClassName' because it has a __init__ constructor
```

**Root Cause:** Pytest requires test classes to have NO `__init__` (use fixtures instead)
**Fix:** Remove `__init__` methods or convert to fixtures
**Priority:** P2 (affects test organization)
**Time to Fix:** 10-15 minutes per file (5 files = 50-75 min total)

---

## Category 4: Missing Files/Data (2 files)

### H. File Not Found Errors

**Affected Files:**
- `tests/test_mergeproof_monetization_gate.py` — FileNotFoundError: [Errno 2]

**Root Cause:** Test expects data files that don't exist
**Fix:** Create missing data files or mock them
**Priority:** P3 (mergeproof tests, not critical for Phase 2)
**Time to Fix:** 15-30 minutes

---

## Category 5: Unresolved Import Dependencies (4 files)

### I. Circular or Broken Imports

**Affected Files:**
- `tests/test_enhanced_agents.py`
- `tests/test_enhanced_workflow_system.py`
- `tests/test_game_engine.py`
- `tests/test_hypothesis_rollback_v2.py`
- `tests/test_log_experiment_result.py`
- `tests/test_openai_generation.py`

**Root Cause:** Modules depend on undefined or circular dependencies
**Fix:** Trace import chain and resolve dependencies
**Priority:** P2 (affects core functionality tests)
**Time to Fix:** 45-60 minutes per file (6 files = 4-6 hours total)

---

## Summary Table

| Category | Files | Priority | Total Time | Impact |
|----------|-------|----------|------------|--------|
| Missing modules (CLI) | 2 | P3 | 1-2 hrs | Low |
| Missing modules (core) | 5 | P1/P2 | 1-2 hrs | Medium |
| Missing symbols | 3 | P1 | 1 hr | Medium |
| Config/marker issues | 1 | P3 | 5 min | Low |
| Invalid constructors | 5 | P2 | 1-1.5 hrs | Low |
| File not found | 1 | P3 | 30 min | Low |
| Circular imports | 6 | P2 | 4-6 hrs | High |
| **TOTAL** | **23** | **Mixed** | **10-17 hrs** | **Medium** |

---

## Recommended R&D Roadmap (Parallel to Phase 2)

### Phase 1: Quick Wins (1-2 hours)
1. ✅ Fix missing module imports (B, C, D)
2. ✅ Add pytest marker configuration (F)
3. ✅ Fix invalid test constructors (G)

### Phase 2: Medium Effort (1-2 hours)
1. ✅ Resolve KIODecision symbol errors (E)
2. ✅ Create missing data files (H)

### Phase 3: Complex Resolution (4-6 hours)
1. ⏳ Trace and fix circular imports (I)
2. ⏳ Implement missing CLI modules (A) — if needed

### Phase 4: Post-Phase-2 (After revenue achieved)
1. ⏳ Test suite quality pass
2. ⏳ Full test coverage validation
3. ⏳ CI/CD integration testing

---

## Why This Doesn't Block Phase 2

✅ **Phase 2 Revenue Strategy** uses manual code audits
✅ **NOT dependent** on test suite metrics
✅ **Case study** uses proven import-error cleanup (17→0)
✅ **Tests** can be fixed in parallel by R&D team
✅ **Critical path** is customer acquisition, not infrastructure

---

## Recommendations

**For Leadership (GG):**
- Assign test suite repair to CU1/CU2 as P2 (not blocking)
- Prioritize Phase 2 revenue execution (14-day sprint)
- Schedule full test suite cleanup for post-Phase-2

**For Engineering (CU1/CU2/CU4):**
- Start with Quick Wins phase (1-2 hours) to unblock some tests
- Document each fix with before/after
- Do NOT block Phase 2 revenue on test repairs

**For CC (Infrastructure):**
- Baseline will remain "BROKEN_INFRASTRUCTURE" until repairs complete
- This is honest assessment, not failure
- Provide test repair guidance to R&D team as needed

---

**Status:** Ready for R&D team assignment
**Next Step:** CU1/CU2 begins Quick Wins phase after Phase 2 launch confirmation

