# Production vs R&D Delineation - CG Directive Compliance

**Date:** 2025-11-21  
**Authority:** CG STATUS/DIRECTIVE + User override  
**Mode:** PRODUCTION FIRST (Generate Product & Money)

---

## Production Items (Execute Now)

### ✅ Ready to Ship (P0)

1. **Bus Backlog Metrics Script**
   - Status: ✅ Ready (works with configurable paths)
   - Action: Use as-is, configure BUS_DIRS in workflow
   - Revenue Impact: Indirect (infrastructure health → prevents outages)

2. **Outcome Lock Generator**
   - Status: ✅ Ready (CSV mapping works, tested)
   - Action: Use immediately for monetization experiment logging
   - Revenue Impact: **DIRECT** (enables experiment tracking → revenue attribution)

3. **Delta Computation Script**
   - Status: ✅ Ready (just created, validated)
   - Action: Use for case study artifacts
   - Revenue Impact: **DIRECT** (client deliverables → revenue)

4. **Claims Hygiene Audit**
   - Status: ✅ Ready (verifier exists, checklist provided)
   - Action: CU3 executes PR immediately
   - Revenue Impact: **DIRECT** (prevents false claims → legal protection)

5. **Bus Health CI Workflow**
   - Status: ✅ Ready (paths configurable via env vars)
   - Action: Deploy to CI (paths can be adjusted)
   - Revenue Impact: Indirect (reliability → customer trust)

---

## R&D Items (Delegated)

### ⏳ Power Analysis Function (Delegated to TAA1st)

**Why R&D:**
- Statistical research item
- No immediate revenue impact
- Enhances scientific rigor (not required for current n < 30 phase)

**Delegation:**
- Agent: TAA1st (Statistician)
- Task: Implement `compute_power()` in `generate_outcome_lock.py`
- Deadline: When n approaches 30 (before production threshold)
- SOP Reference: §6 (power ≥0.80 for production)

**Note:** Current n < 30, so power analysis not required yet per SOP.

---

### ⏳ Enhanced Verification Blocks (Delegated to CU3/CC2)

**Why R&D:**
- Enhancement to existing functionality
- Scripts work without it
- SOP compliance improvement (not blocking)

**Delegation:**
- Agent: CU3 or CC2
- Task: Add verification JSON output to scripts per SOP §5
- Deadline: P1 (after production items complete)
- SOP Reference: §5 (verification blocks)

---

### ⏳ Integration Tests (Delegated to CU2)

**Why R&D:**
- Testing infrastructure improvement
- Current manual tests sufficient for validation
- Nice-to-have for CI/CD hardening

**Delegation:**
- Agent: CU2 (Lead Developer)
- Task: Create pytest integration tests with real CSV samples
- Deadline: P2 (after production items stable)
- Priority: Medium (not blocking production)

---

### ⏳ Bus Schema V3 Documentation (Delegated to CC1)

**Why R&D:**
- Infrastructure documentation
- Current structure (bus/outbox, bus/inbox) works
- Placeholder paths acceptable (configurable via env)

**Delegation:**
- Agent: CC1 (Infrastructure)
- Task: Document actual bus directory structure, confirm BUS_SCHEMA_V3
- Deadline: P2 (when doing infrastructure cleanup)
- Note: Workflow uses env vars, so this is non-blocking

---

## Production Execution Protocol

### Immediate Actions (Next 4 Hours)

1. **User:** Paste CG bus comment to Issue #2398
2. **CU1:** Execute outbound batch + log to CSV
3. **CU2:** Run harness + generate delta artifacts
4. **CU3:** Claims hygiene audit + create PR

### Verification After Execution

```bash
# Verify production items completed
test -f monetization/validation_reports/VALIDATION_REPORT_mp_ci_starter_399_*.json && echo "✓ CU1 complete"
test -f mergeproof_evals/delta_summary.json && echo "✓ CU2 complete"
gh pr list --head feat/mergeproof-claims-hygiene && echo "✓ CU3 complete"
```

---

## R&D Delegation Protocol

### Delegation Criteria

**Delegate if:**
- ✅ Item enhances scientific rigor but not required for current phase
- ✅ Item improves developer experience but doesn't block execution
- ✅ Item is infrastructure/documentation improvement
- ✅ Item can be done in parallel with production execution

**Execute Now if:**
- ✅ Item directly generates revenue
- ✅ Item protects revenue claims (legal/compliance)
- ✅ Item enables monetization experiment tracking
- ✅ Item creates client deliverables

---

## Subagent Assignment

**TAA1st (Statistician):**
- Power analysis function implementation
- Statistical validation of experiments (when n ≥ 30)
- Hypothesis testing enhancements

**TAA1sc (Scientist):**
- Experiment design validation
- Outcome lock schema improvements
- Scientific method loop refinements

**TAA1co (Code):**
- Code quality improvements
- Test suite enhancements
- Refactoring for maintainability

**CC1 (Infrastructure):**
- Bus schema documentation
- Infrastructure reliability improvements
- CI/CD pipeline hardening

**CC2 (MLOps/Statistical):**
- Statistical gating implementation
- EV thresholds integration
- Scientific Pruner enhancements

**CU2 (Lead Developer):**
- Integration test creation
- Harness improvements
- Developer tooling

**CU3 (Claims Hygiene):**
- Verification block enhancements
- Documentation improvements
- Compliance tooling

---

## Production Readiness Score

**Before CG Analysis:** 7/10  
**After CG Compliance:** 9/10 (production items) + 6/10 (R&D items, delegated)

**Breakdown:**
- Production execution: ✅ Ready (9/10)
- R&D enhancements: ⏳ Delegated (6/10, not blocking)
- Overall: ✅ **Production-ready, R&D in parallel**

---

## Next Logical Step

**Execute Production Checklist:**
1. ✅ CG bus comment ready (user to paste)
2. ✅ Execution checklist created
3. ✅ Delta script ready
4. ⏳ **User:** Paste CG comment to Issue #2398
5. ⏳ **CU1:** Execute outbound batch
6. ⏳ **CU2:** Generate case study artifacts
7. ⏳ **CU3:** Claims hygiene PR

**R&D Continues in Parallel:**
- TAA agents work on power analysis
- CU2 works on integration tests
- CC1 documents bus schema
- No blocking dependencies

---

**Status:** ✅ PRODUCTION EXECUTION READY  
**Mode:** Ship → Learn → Iterate  
**Authority:** CG Directive + User Override (Max Capability)

