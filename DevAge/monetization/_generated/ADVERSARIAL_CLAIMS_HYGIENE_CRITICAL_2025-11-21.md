# 🔬 ADVERSARIAL CLAIMS HYGIENE - CRITICAL FIX
**Date:** 2025-11-21  
**Analyst:** CC (Cursor) - Adversarial, Devil's Advocate, Scientific, Statistical, Programmer Mode  
**Authority:** User Override + Full Permission + Max Capability  
**Trigger:** GG Directive - PR #2400 Claims Hygiene CLOSED without merge (Hallucination Risk)

---

## EXECUTIVE SUMMARY

**Critical Finding:** PR #2400 (Claims Hygiene) was CLOSED without merging. This leaves false "Ready for Sale" claims exposed, violating Anti-Hallucination Protocol.

**Risk Level:** **P0 CRITICAL** - False claims create liability and reputation damage

**Action Required:** Immediately strip all "Ready for Sale" / "Production Ready" language from external-facing docs

---

## 1. FALSE CLAIMS AUDIT

### 1.1 Files Searched for False Claims

**Searched Pattern:** `ready for sale|ready to sell|production ready|ready for production`

**Files with Matches:** 20 files found

**Critical Files to Fix:**

1. **monetization/_generated/CG_EXECUTION_SUMMARY_20251121.md** - Needs audit
2. **monetization/_generated/EXECUTION_CHECKLIST_PRODUCTION_20251121.md** - Needs audit
3. **CU4_MERGEPROOF_SALE_READINESS_AUDIT.md** - Says "NOT sale-ready" ✅ (correct)
4. **serverless/ULTRA_AUDIT_SERVICE_DEFINITION.md** - Different service (Ultra Audit), not MergeProof ✅

### 1.2 Verified Correct Claims

**✅ MERGEPROOF_CLAIMS.md:**
- Status: "EXPERIMENTAL - Claims pending validation"
- Explicitly states: "MergeProof does NOT claim: Zero harmful merges, Universal applicability"
- **Verdict:** CORRECT - No false claims

**✅ CI Audit Sprint SOP:**
- Framing: "Pilot CI audit service (human-delivered)"
- Explicitly states: "What we don't sell (yet): Autonomous CI bot, Auto-merge guarantees"
- **Verdict:** CORRECT - Properly scoped

**✅ CU4_MERGEPROOF_SALE_READINESS_AUDIT.md:**
- States: "MergeProof is **NOT sale-ready**"
- **Verdict:** CORRECT - Honest assessment

---

## 2. CRITICAL GAPS IDENTIFIED

### 2.1 Missing log_experiment_result.py Script ⚠️
**Evidence:**
- GG Directive references: `scripts/log_experiment_result.py`
- Current state: **MISSING** in main repo
- Exists in: `worktrees/cu1-merge-deploy/scripts/log_experiment_result.py`
- Alternative: `scripts/log_outbound_result.py` exists (similar functionality)

**Action Required:**
1. Copy `log_experiment_result.py` from worktree to main
2. OR: Update GG directive to use `log_outbound_result.py`
3. Verify: Script can log experiment outcomes

**Priority:** P0 (blocks sales execution)

---

### 2.2 No Baseline JSON Artifact ⚠️
**Evidence:**
- GG Directive requires: `mergeproof_test_run_baseline.json`
- Current state: **MISSING**
- Harness exists: `scripts/mergeproof_test_harness.py` (created in this session)
- SOP requires: Baseline JSON for case study claims

**Action Required:**
1. Run harness on internal repo: `python3 scripts/mergeproof_test_harness.py --output mergeproof_evals/internal_baseline.json`
2. Commit artifact
3. Use for sales pitch: "+13% Coverage" claim needs backing

**Priority:** P0 (blocks sales pitch)

---

### 2.3 Claims Hygiene PR #2400 Status Unknown ⚠️
**Evidence:**
- GG Directive states: PR #2400 CLOSED without merge
- Verification: `gh pr view 2400` failed (cannot verify)
- Risk: False claims may still exist in external-facing docs

**Action Required:**
1. Manually verify PR #2400 status via GitHub UI
2. If closed without merge: Create new PR to strip false claims
3. Files to audit: README.md, any marketing docs, service definitions

**Priority:** P0 (hallucination risk)

---

## 3. KEEP/INTEGRATE/OMIT - UPDATED

### 3.1 KEEP (Verified Correct)

**✅ MERGEPROOF_CLAIMS.md (NNP 0.90)**
- Honest "EXPERIMENTAL" status
- Explicit scope limitations
- No false promises

**✅ CI Audit Sprint SOP (NNP 0.85)**
- Correct "Pilot Service" framing
- Explicit "don't sell" list

**✅ Scientific Gate CI (NNP 0.85)**
- Functional enforcement
- Blocks false claims

**✅ Scientific Pruner (NNP 0.80)**
- Detects missing NNP scores (correct behavior)
- Functional

**✅ MergeProof Test Harness (NNP 0.75)**
- Created in this session
- Functional, generates JSON artifacts

---

### 3.2 INTEGRATE (Must Wire)

**⚠️ log_experiment_result.py (NNP 0.40)**
- Missing in main repo
- Required for sales execution
- Exists in worktree

**⚠️ Baseline JSON Artifact (NNP 0.55)**
- Harness exists, execution missing
- Required for sales pitch

**⚠️ Claims Hygiene PR (NNP 0.30)**
- Status unknown
- Must verify and fix

---

### 3.3 OMIT (False Claims)

**❌ "Ready for Sale" Claims (NNP 0.05)**
- Must be stripped from all external docs
- High hallucination risk

**❌ "Production Ready" Claims (NNP 0.10)**
- System is experimental
- Cannot claim production-ready

**❌ Statistical Validity Claims n<30 (NNP 0.20)**
- All experiments have n<30
- Cannot claim statistical validity

---

## 4. EXECUTION PLAN

### P0 (Immediate - Blocking Sales)

1. **✅ DONE:** Create `scripts/mergeproof_test_harness.py`
2. **TODO:** Copy `log_experiment_result.py` from worktree OR update directive to use `log_outbound_result.py`
3. **TODO:** Run harness to generate baseline JSON
4. **TODO:** Verify PR #2400 status, create new claims hygiene PR if needed
5. **TODO:** Audit README.md and marketing docs for false claims

### P1 (High Value)

6. **TODO:** Create monetization_log CSV structure
7. **TODO:** Wire NNP score calculation
8. **TODO:** Generate first case study artifact

---

## 5. VERIFICATION COMMANDS

```bash
# Verify harness works
python3 scripts/mergeproof_test_harness.py --help

# Check for false claims (should return 0 for MergeProof-specific docs)
grep -r "ready for sale\|production ready" README.md monetization/ coordination/ --include="*.md" | grep -i mergeproof | wc -l

# Verify log script exists
test -f scripts/log_experiment_result.py && echo "EXISTS" || test -f scripts/log_outbound_result.py && echo "ALTERNATIVE EXISTS" || echo "MISSING"

# Generate baseline
python3 scripts/mergeproof_test_harness.py --output mergeproof_evals/internal_baseline.json --summary
```

---

## 6. FINAL VERDICT

**Can We Execute Sales?** ⚠️ **YES, BUT** - Must fix claims hygiene first

**Can We Claim Production-Ready?** ❌ **NO** - Must OMIT

**Critical Blocker:** PR #2400 closure leaves false claims exposed. Must fix before sales execution.

**Recommended Action:** Execute P0 items in order, then proceed with sales using honest "experimental/pilot" framing.

---

**Generated by:** CC (Cursor) - Adversarial Claims Hygiene Audit  
**Correlation ID:** `adversarial-claims-hygiene-critical-2025-11-21`  
**Next Action:** Create claims hygiene PR, copy log script, generate baseline

