# TL;DR: CU4 Verification & Pilot Service Execution Plan

**Date:** 2025-11-21  
**Status:** ✅ Infrastructure gaps identified, execution plan ready

---

## Critical Finding

**CU4 Claims vs. Reality:**
- CU4 reported infrastructure exists, but verification shows **files missing in current workspace**
- Some monetization infrastructure exists (`monetization_events.py`) but specific files missing
- **Action:** Build missing infrastructure OR verify correct branch/worktree

---

## What Actually Exists ✅

- ✅ Scientific Gate workflow (`.github/workflows/aican-scientific-gate.yml`)
- ✅ Test harness (`scripts/mergeproof_test_harness.py` - 89 tests, but all skipped)
- ✅ Experiment files created:
  - `experiments/monetization/M-20251121-001-mergeproof-warm-outreach.md`
  - `experiments/monetization/M-20251121-002-mergeproof-client-zero-case-study.md`
- ✅ Delta computation script (`scripts/mergeproof_compute_delta.py`)
- ✅ Some monetization infrastructure (`aican/monetization/monetization_events.py`)

---

## What's Missing ❌ (Needs Creation)

- ❌ Telemetry infrastructure:
  - `aican/monetization/bus_event_publisher.py`
  - `scripts/api/leads_mergeproof.py`
  - `tests/mergeproof/test_lead_bus_event.py`
- ❌ Monetization loop infrastructure:
  - `experiments/monetization/README.md`
  - `scripts/monetization_experiment_check.py`

---

## Execution Plan

### Phase 1: Build Missing Infrastructure (P0)

**Priority 1: Telemetry System**
```bash
# Create files:
# - aican/monetization/bus_event_publisher.py
# - scripts/api/leads_mergeproof.py
# - tests/mergeproof/test_lead_bus_event.py
# Then test:
pytest tests/mergeproof/test_lead_bus_event.py -q
```

**Priority 2: Monetization Loop**
```bash
# Create files:
# - experiments/monetization/README.md
# - scripts/monetization_experiment_check.py
# Then test:
python scripts/monetization_experiment_check.py
```

**Priority 3: Fix Test Harness**
```bash
# Investigate why 89 tests are skipped
python scripts/mergeproof_test_harness.py --summary
# Fix test collection/execution
```

### Phase 2: Execute Revenue Experiments (P0)

**Once Infrastructure is Built:**

**Sanity Checks (MUST PASS):**
```bash
# 1) Telemetry smoke
PYTEST_ADDOPTS=--no-cov pytest tests/mergeproof/test_lead_bus_event.py -q

# 2) Monetization experiment schema
python scripts/monetization_experiment_check.py

# 3) MergeProof harness summary
python scripts/mergeproof_test_harness.py --summary
```

**M-20251121-001: Warm Outreach**
1. Execute 20-30 warm contacts
2. Log every send via lead API
3. Track outcomes in bus events
4. Measure after n≥20 sends

**M-20251121-002: Client Zero Case Study**
1. Run baseline: `python scripts/mergeproof_test_harness.py --json-out _generated/mergeproof_baseline.json`
2. Execute improvement sprint
3. Run post-sprint: `python scripts/mergeproof_test_harness.py --json-out _generated/mergeproof_post_sprint.json`
4. Compute delta: `python scripts/mergeproof_compute_delta.py`

---

## Revenue Generation Strategy

**Pilot Service Positioning:**
- ✅ Paid pilot sprints (test-hardening, CI health improvements)
- ✅ Measurable before/after metrics (harness-based)
- ✅ Internal case study (M-20251121-002 results)

**Cannot Claim:**
- ❌ "Production-ready MergeProof product"
- ❌ "Fully automated CI bot"
- ❌ Guaranteed benefits without evidence

---

## R&D Delegation (Parallel Work)

**Agent A: Productization & CI Bot**
- Harden CI bot modules
- GitHub Action workflows
- Config-driven scanner

**Agent B: EV Model & Bandits**
- EV/bandit engine
- Thompson Sampling
- Experiment prioritization

**Agent C: E/CRM & Best Practices**
- Event-sourced architecture
- Experiment registry
- Safety rails

---

## Next Steps

1. **Build missing infrastructure** (Phase 1)
2. **Run sanity checks** (all must pass)
3. **Execute revenue experiments** (Phase 2)

**Status:** ✅ Execution plan ready, infrastructure gaps identified

**Files Created:**
- `experiments/monetization/M-20251121-001-mergeproof-warm-outreach.md`
- `experiments/monetization/M-20251121-002-mergeproof-client-zero-case-study.md`
- `scripts/mergeproof_compute_delta.py`
- `ADVERSARIAL_CU4_VERIFICATION_2025-11-21.md`
- `PILOT_SERVICE_EXECUTION_PLAN_2025-11-21.md`

