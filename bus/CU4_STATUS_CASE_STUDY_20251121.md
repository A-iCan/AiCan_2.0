# CU4 Status: MergeProof Case Study Implementation

**Date:** 2025-11-21  
**Agent:** CU4 (Case Study & Narrative Rigor)  
**Execution Order:** `bus/CG_EXECUTION_ORDER_CU4_MERGEPROOF_CASE_STUDY_20251121.md`  
**Status:** IN PROGRESS - P0 BLOCKERS IDENTIFIED

---

## ✅ Completed Tasks

### CU4-T1: Schema Definition ✅
**Status:** COMPLETE  
**Deliverable:** `DevAge/docs/MERGEPROOF_CASE_STUDY_SCHEMA.md`  
**Verification:**
- ✅ Schema document created with full field definitions
- ✅ `verify_claim.py --strict` passed (no violations)
- ✅ Schema references bus event structure correctly
- ✅ Inclusion/exclusion criteria documented
- ✅ Versioning and changelog defined

**Next:** Ready for CU3 to implement ETL based on schema

---

## ⚠️ P0 Blockers (Cannot Proceed Without Fixes)

**CRITICAL:** The following infrastructure gaps prevent valid data collection. CU4 cannot proceed with CU4-T2 (dataset implementation) or CU4-T3 (whitepaper) until these are fixed.

### Blocker 1: CI Regression Detection Missing ❌
**Impact:** H1 hypothesis (post-merge regression rate) **cannot be tested**  
**Current State:**
- `emit_ci_regression()` function exists in `bus/events_mergeproof_writer.py`
- **NO automation to detect post-merge CI failures**
- **NO mechanism to correlate failures with merged PRs**

**Required Fix (CU2 or CC):**
- Create `.github/workflows/post-merge-regression-detector.yml`
- Query GitHub API for failed CI runs on `main` within 24h
- Correlate with merged PRs
- Emit `CI_REGRESSION` events

**Reference:** See `CU4_ADVERSARIAL_CASE_STUDY_ANALYSIS_20251121.md` section 1.2 for detailed spec

---

### Blocker 2: Claims Violation Tracking Not Automated ❌
**Impact:** H3 hypothesis (claims hygiene improvement) **cannot be tested**  
**Current State:**
- `emit_claims_violation()` function exists in `bus/events_mergeproof_writer.py`
- `scripts/verify_claim.py` exists and can detect violations
- **NO automation to emit bus events when violations are detected**
- **NO tracking of violation lifecycle (flagged → fixed)**

**Required Fix (CU2 or CC):**
- Modify `scripts/verify_claim.py` to emit bus events
- Add `--emit-bus-events` flag
- Track violation lifecycle (flagged → fixed)
- Wire into CI workflow (Guardrail 12 or separate job)

**Reference:** See `CU4_ADVERSARIAL_CASE_STUDY_ANALYSIS_20251121.md` section 1.2 for detailed spec

---

### Blocker 3: Wrong Script in CI ❌
**Impact:** **Zero PR evaluations collected** for case study  
**Current State:**
- `.github/workflows/aican-scientific-gate.yml` calls `scripts/mergeproof_eval.py`
- `mergeproof_eval.py` is for Lighthouse audits, NOT PR evaluation
- `mergeproof_eval_enhanced.py` exists (correct script) but NOT wired into CI

**Required Fix (CU2):**
- Replace `mergeproof_eval.py` call with `mergeproof_eval_enhanced.py` in CI
- OR: Rename `mergeproof_eval_enhanced.py` → `mergeproof_eval.py` (replace old one)
- Test locally with `--dry-run` flag
- Verify bus events are emitted correctly

**Reference:** See Guardrail 12 in `.github/workflows/aican-scientific-gate.yml`

---

## ⚠️ P1 Issues (Can Proceed but Data Quality Degraded)

### Issue 1: Review Time Metrics Require GitHub API ⚠️
**Impact:** H2 hypothesis (review efficiency) **partially blocked**  
**Current State:**
- `mergeproof_case_study_metrics.py` has placeholder for review times
- **NO GitHub API integration** to fetch PR metadata
- **NO calculation** of time-to-first-review or time-to-merge

**Required Fix (CU3):**
- Add GitHub API client to `mergeproof_case_study_metrics.py`
- Fetch PR metadata (created_at, merged_at, review timestamps)
- Calculate review efficiency metrics
- Test with sample PRs

**Impact:** Can proceed with correlation analysis, but cannot validate causation

---

### Issue 2: Case Study Mention Tracking Missing ⚠️
**Impact:** H4 hypothesis (monetization feedback) **partially blocked**  
**Current State:**
- `log_outcome.py` exists but doesn't have `case_study_mentioned` field
- Metrics script expects `case_study_mentioned` in logs
- **NO mechanism** to track when case study is mentioned in sales

**Required Fix (CU1):**
- Add `--case-study-mentioned` flag to `log_outcome.py`
- Update CSV/JSONL schema to include field
- Document tracking discipline for CU1
- Test with sample logs

**Impact:** Can proceed but manual tracking required (error-prone)

---

## 📋 Pending Tasks (Blocked by P0 Issues)

### CU4-T2: Coordinate Dataset Implementation (BLOCKED)
**Status:** BLOCKED - Waiting for P0 blocker fixes  
**Blockers:** 
- Blocker 1 (CI regression detection)
- Blocker 2 (claims violation tracking)
- Blocker 3 (wrong script in CI)

**Can Start After:**
- ✅ CU4-T1 complete (schema defined)
- ❌ CI regression detection implemented
- ❌ Claims violation tracking automated
- ❌ Correct PR eval script wired into CI

**Action:**
- Create coordination issue for CU3: `CU3: Implement MergeProof case study dataset generator (A-iCan_2.0)`
- Link to schema doc: `DevAge/docs/MERGEPROOF_CASE_STUDY_SCHEMA.md`
- Note P0 blockers in issue description

---

### CU4-T3: Internal Whitepaper (BLOCKED)
**Status:** BLOCKED - No data to analyze  
**Blockers:**
- All P0 blockers (no data collection possible)
- Dataset must exist before whitepaper can be written

**Can Start After:**
- ✅ CU4-T2 complete (dataset generated)
- ✅ At least 30 PRs evaluated (n≥30 for statistical validity)
- ✅ Baseline and treatment periods defined

---

### CU4-T4: External Case Study (BLOCKED)
**Status:** BLOCKED - No internal whitepaper yet  
**Blockers:**
- CU4-T3 must be complete first (external case study derived from internal)

**Can Start After:**
- ✅ CU4-T3 complete (internal whitepaper with results)
- ✅ Statistical validation complete (p-values, confidence intervals)
- ✅ `verify_claim.py --strict` passes on all claims

---

### CU4-T5: Monetization Loop Hook (PARTIALLY BLOCKED)
**Status:** PARTIALLY BLOCKED - Can add field but can't measure impact yet  
**Blockers:**
- Issue 2 (case study mention tracking) - P1, can proceed with manual tracking

**Can Start After:**
- ⚠️ Issue 2 fixed (P1, can proceed with manual tracking)
- ✅ CU1 adds `--case-study-mentioned` flag to `log_outcome.py`
- ✅ CU3 adds slice to `compute_ev_report.py`

**Action:**
- Coordinate with CU1 to add flag to `log_outcome.py`
- Coordinate with CU3 to add slice to EV reports

---

## 🎯 Next Actions

### Immediate (This Week)

1. **Create CU3 coordination issue** (CU4-T2 preparation):
   - Title: `CU3: Implement MergeProof case study dataset generator (A-iCan_2.0)`
   - Link to schema doc: `DevAge/docs/MERGEPROOF_CASE_STUDY_SCHEMA.md`
   - Note P0 blockers that must be fixed first
   - Reference `CU4_ADVERSARIAL_CASE_STUDY_ANALYSIS_20251121.md` for gap analysis

2. **Coordinate with CU2 to fix P0 blockers**:
   - Blocker 1: CI regression detection automation
   - Blocker 2: Claims violation tracking automation
   - Blocker 3: Wire correct PR eval script into CI

3. **Coordinate with CU1 for CU4-T5** (can proceed with manual tracking):
   - Add `--case-study-mentioned` flag to `log_outcome.py`
   - Document tracking discipline

### After P0 Blockers Fixed

1. **CU4-T2**: Review CU3's ETL implementation
2. **Wait for data collection**: 30-day baseline + 30-day treatment period
3. **CU4-T3**: Write internal whitepaper with results
4. **CU4-T4**: Extract external case study from internal whitepaper

---

## 📊 Status Summary

| Task | Status | Blocker |
|------|--------|---------|
| CU4-T1: Schema Definition | ✅ COMPLETE | None |
| CU4-T2: Dataset Implementation | ⏸️ BLOCKED | P0: CI regression, claims tracking, wrong CI script |
| CU4-T3: Internal Whitepaper | ⏸️ BLOCKED | CU4-T2 (needs data) |
| CU4-T4: External Case Study | ⏸️ BLOCKED | CU4-T3 (needs internal whitepaper) |
| CU4-T5: Monetization Hook | ⚠️ PARTIAL | P1: Case study mention tracking |

**Overall Status:** ⚠️ **BLOCKED BY P0 INFRASTRUCTURE GAPS**

**Recommendation:** **DO NOT BEGIN DATA COLLECTION** until P0 blockers are fixed. Starting now would produce invalid, non-reproducible results.

---

## 📚 References

- **Execution Order:** `bus/CG_EXECUTION_ORDER_CU4_MERGEPROOF_CASE_STUDY_20251121.md`
- **Adversarial Analysis:** `CU4_ADVERSARIAL_CASE_STUDY_ANALYSIS_20251121.md`
- **Schema Document:** `DevAge/docs/MERGEPROOF_CASE_STUDY_SCHEMA.md`
- **Case Study Doc:** `docs/MERGEPROOF_CASE_STUDY_AICAN.md`

---

**CU4 Sign-Off:** This status reflects honest assessment of implementation gaps. No data collection should begin until P0 blockers are resolved. All claims backed by code inspection and gap analysis.

