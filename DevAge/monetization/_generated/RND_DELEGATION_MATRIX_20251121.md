# R&D Delegation Matrix - Research Items Assigned

**Date:** 2025-11-21  
**Authority:** CG Directive + User Override  
**Mode:** Production First, R&D in Parallel  
**Status:** Delegations Ready

---

## Delegation Protocol

**Production Items:** Execute NOW (revenue-generating or compliance-protecting)  
**R&D Items:** Delegate to research agents (enhancements, not blockers)

---

## R&D Items Delegated

### 1. Power Analysis Function (TAA1st - Statistician)

**Item:** Add `compute_power()` to `experiments/outcome_locks/generate_outcome_lock.py`

**Why R&D:**
- Statistical enhancement
- Not required for current n < 30 phase
- Enhances rigor but doesn't block execution

**Delegation:**
- **Agent:** TAA1st (Statistician)
- **Task:** Implement power analysis per SOP §6 (power ≥0.80 for production)
- **Deadline:** Before n ≥ 30 (production threshold)
- **SOP Reference:** §6 (Power ≥0.80 for production experiments)
- **Location:** `experiments/outcome_locks/generate_outcome_lock.py`

**Specification:**
```python
def compute_power(
    effect_size: float,
    sample_size: int,
    alpha: float = 0.05,
    test_type: str = "two_sided"
) -> float:
    """
    Compute statistical power for hypothesis test.
    
    Args:
        effect_size: Cohen's d or proportion difference
        sample_size: Current sample size (n)
        alpha: Significance level (default 0.05)
        test_type: "one_sided" or "two_sided"
    
    Returns:
        Power (0.0 to 1.0)
    
    SOP §6 Requirement: Power ≥0.80 for production
    """
    # Implementation: Use scipy.stats or manual calculation
    # Return power value (0.0 to 1.0)
```

**Integration:**
- Add to `OutcomeLock` dataclass: `power: float | None`
- Add to `compute_arm_metrics()`: Compute power when n ≥ 30
- Add warning if power < 0.80 (per SOP §6)

---

### 2. Enhanced Verification Blocks (CU3/CC2)

**Item:** Add verification JSON output to production scripts

**Why R&D:**
- SOP compliance enhancement
- Scripts work without it
- Improves auditability but not blocking

**Delegation:**
- **Agent:** CU3 or CC2
- **Task:** Add verification blocks per SOP §5 (command/output/timestamp/agent_id)
- **Deadline:** P1 (after production items stable)
- **SOP Reference:** §5 (Verification Blocks)
- **Scripts:**
  - `bus/bus_backlog_metrics.py`
  - `experiments/outcome_locks/generate_outcome_lock.py`
  - `mergeproof_evals/compute_delta.py`

**Specification:**
```python
def emit_verification(agent_id: str, command: str, output: str) -> Dict[str, Any]:
    """Emit verification block per SOP §5."""
    return {
        "command": command,
        "output": output,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent_id": agent_id
    }
```

**Output Format:**
- JSON to stdout/stderr or separate file
- Include in script exit messages
- Optional: Write to `bus/verification.jsonl`

---

### 3. Integration Tests (CU2)

**Item:** Create pytest integration tests with real CSV samples

**Why R&D:**
- Testing infrastructure improvement
- Manual tests sufficient for validation
- CI/CD hardening (nice-to-have)

**Delegation:**
- **Agent:** CU2 (Lead Developer)
- **Task:** Create integration test suite
- **Deadline:** P2 (after production items stable)
- **Priority:** Medium (not blocking production)

**Test Coverage:**
- `test_bus_backlog_metrics_integration.py`:
  - Test with actual `bus/outbox`, `bus/inbox` directories
  - Verify SLO violations trigger correct exit codes
  - Test atomic write protocol
  
- `test_outcome_lock_generator_integration.py`:
  - Test with real CSV samples
  - Verify CSV column mapping works
  - Verify Wilson interval calculations
  - Test edge cases (n=0, successes > n)

**Location:**
- `tests/integration/test_bus_backlog_metrics.py`
- `tests/integration/test_outcome_lock_generator.py`

---

### 4. Bus Schema V3 Documentation (CC1)

**Item:** Document actual bus directory structure

**Why R&D:**
- Infrastructure documentation
- Current structure works (bus/outbox, bus/inbox)
- Placeholder paths acceptable (configurable via env)

**Delegation:**
- **Agent:** CC1 (Infrastructure)
- **Task:** Document actual bus directory structure, confirm BUS_SCHEMA_V3
- **Deadline:** P2 (infrastructure cleanup phase)
- **Priority:** Low (non-blocking, workflow uses env vars)

**Documentation:**
- Create `bus/SCHEMA_V3.md`
- Document coordination directory structure
- Update workflow comments if needed
- Note: BUS_DIRS configurable via env (non-blocking)

---

## Production Items (Execute Now)

### ✅ Ready for Execution

1. **Bus Backlog Metrics** - Ready (paths configurable)
2. **Outcome Lock Generator** - Ready (CSV mapping works)
3. **Delta Computation Script** - ✅ Created and validated
4. **Bus Health CI Workflow** - Ready (env vars configurable)
5. **CG Bus Comment** - ✅ Ready to paste
6. **Execution Checklist** - ✅ Created
7. **Internal SOP Doc** - ✅ Created

### ⏳ Pending User/CU Execution

1. **Post CG bus comment** - User/CU2 action required
2. **Execute outbound batch** - CU1 action required
3. **Generate case study artifacts** - CU2 action required
4. **Claims hygiene PR** - CU3 action required

---

## Delegation Status

**TAA1st:**
- ✅ Power analysis function assigned
- ⏳ Waiting for n approaching 30 threshold

**CU3/CC2:**
- ✅ Verification blocks assigned
- ⏳ Waiting for P1 phase (after production stable)

**CU2:**
- ✅ Integration tests assigned
- ⏳ Waiting for P2 phase (after production stable)

**CC1:**
- ✅ Bus schema documentation assigned
- ⏳ Waiting for infrastructure cleanup phase

---

## Production vs R&D Decision Framework

**Execute NOW if:**
- ✅ Generates revenue directly
- ✅ Protects revenue claims (legal/compliance)
- ✅ Enables monetization experiment tracking
- ✅ Creates client deliverables
- ✅ Blocks revenue generation if missing

**Delegate R&D if:**
- ✅ Enhances scientific rigor but not required for current phase
- ✅ Improves developer experience but doesn't block execution
- ✅ Infrastructure/documentation improvement
- ✅ Can be done in parallel with production execution
- ✅ Required for future phases (n ≥ 30, production threshold)

---

**Status:** ✅ DELEGATIONS COMPLETE  
**Production:** ✅ READY FOR EXECUTION  
**R&D:** ⏳ ASSIGNED TO RESEARCH AGENTS  
**Next:** Execute production checklist

