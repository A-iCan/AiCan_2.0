# CU3 Adversarial Assessment: MergeProof Self-Case-Study Entrypoint

**Date:** 2025-11-22  
**Status:** ADMITTED — Entrypoint semantically wrong, sprint not actually running  
**Correlation ID:** `cu3-adversarial-entrypoint-assessment-20251122`

---

## Adversarial Verdict

**The adversarial assessment is correct.**

- ✅ **Experiment scaffolding is complete** — experiment defined, harness created, CI wired, aggregator ready, template prepared
- ❌ **Entrypoint is semantically wrong** — `mergeproof_test_harness.py` runs pytest on repo, not evaluating MergeProof as a CI audit product
- ❌ **Sprint has not actually started** — only the logger is running, not MergeProof evaluation

---

## Current State

### What Exists (Scaffolding)

1. **Experiment Definition** — `E-MP-SELF-001-AICAN2` in `EXPERIMENTS_MERGEPROOF.yaml`
   - Hypothesis: catch ≥2 material issues, false-positive rate <30%
   - Metrics: num_issues_caught_pre_merge, false_positive_rate, etc.
   - Guardrails: false_positive_rate <0.30, delay <8h

2. **Harness Script** — `scripts/mergeproof_self_case_study.py`
   - Captures CI metadata (branch, commit, PR number)
   - Measures runtime and exit code
   - Logs to `DevAge/mergeproof_notebook/experiments/self_case_study_runs.jsonl`

3. **CI Workflow** — `.github/workflows/mergeproof_self_case_study.yml`
   - Triggers on PR and push to main
   - Runs harness on each change

4. **Aggregator** — `DevAge/mergeproof_notebook/aggregate_self_case_study.py`
   - Summarizes sprint-level metrics from JSONL log

5. **Case Study Template** — `DevAge/assessment/MERGEPROOF_SELF_CASE_STUDY_AICAN2_2025-11-22.md`
   - Forces KEEP/INTEGRATE/OMIT pass on claims

### What's Wrong (Entrypoint)

**Current entrypoint:** `scripts/mergeproof_test_harness.py`

**What it does:**
- Runs `pytest -q` on the entire repo
- Emits JSON summary with pass/fail status
- Exits 0 if tests pass, 1 if they fail

**What it does NOT do:**
- Evaluate MergeProof as a CI audit product
- Catch "material issues before merge" (as hypothesis requires)
- Measure false-positive rate
- Perform MergeProof-specific checks

**First run result:**
- Exit code: 1 (failure)
- Duration: 100.96 seconds
- Notes: null
- Reason: 26 import errors blocking pytest collection

**Semantic misalignment:**
- Experiment hypothesis: "MergeProof will catch at least 2 material issues"
- What we're measuring: "Can pytest run without import errors"

These are **not the same thing**.

---

## Available Options

### Option A: `mergeproof_eval.py`
- **Description:** Evaluates baseline/after pairs from Lighthouse audits
- **Requires:** External audit data (`DevAge/mergeproof_evals/`)
- **Semantic:** ✅ Correct (evaluates MergeProof impact on Lighthouse scores)
- **Usability:** ❌ Not applicable for PR-level evaluation (requires external audits)

### Option B: `mergeproof_test_harness.py` (current)
- **Description:** Runs pytest on repo
- **Requires:** Working test suite
- **Semantic:** ❌ Wrong (tests repo, not MergeProof)
- **Usability:** ❌ Broken (26 import errors)

### Option C: `verify_mergeproof_merge_readiness.py`
- **Description:** Checks infrastructure readiness (files exist, imports work, tests pass, health gate)
- **Requires:** MergeProof files exist
- **Semantic:** ❌ Wrong (checks readiness, not evaluation)
- **Usability:** ⚠️ Works but wrong target

### Option D: Create minimal MergeProof PR evaluator
- **Description:** New script that performs MergeProof-specific checks on PRs
- **Requires:** Define what MergeProof actually checks
- **Semantic:** ✅ Correct (evaluates MergeProof impact)
- **Usability:** ⚠️ Needs to be built

---

## KEEP / INTEGRATE / OMIT

### KEEP
- Experiment scaffolding (complete, correct)
- CI integration approach (PR + main triggers)
- Logging structure (captures needed metadata)
- Hypothesis and guardrails (scientifically sound)
- Case study template (forces KEEP/INTEGRATE/OMIT on claims)

### INTEGRATE
- **P0:** Fix or swap entrypoint to canonical MergeProof evaluation
- **P0:** Acknowledge proxy measure if using test health (test suite health ≠ MergeProof impact)
- **P0:** Fix 26 import errors if keeping pytest harness
- **P1:** Create minimal MergeProof PR evaluator if none exists
- **P1:** Extend aggregator to compute false-positive rate (requires human labels)

### OMIT
- Claim that sprint is running (only logger is running)
- Claim that MergeProof evaluation is happening (it is not)
- Claim ready for sprint execution (entrypoint broken/wrong)
- Claim "internally validated" (0 clean runs, 0 labeled PRs)

---

## Honest Readiness Assessment

| Dimension | Status | Evidence |
|-----------|--------|----------|
| **Instrumentation / experiment scaffolding** | ✅ HIGH | Experiment defined, harness created, CI wired, aggregator ready, template prepared |
| **Technical stability as CI component** | ❌ LOW | Entrypoint broken (26 import errors), semantically wrong |
| **Empirical validation** | ❌ VERY LOW | 1 failing run, 0 clean runs, 0 labeled PRs |
| **Claims readiness** | ❌ MINIMAL | Can claim scaffolding ready, cannot claim sprint running |

---

## Next Steps (Prioritized)

### P0 (Critical)

1. **Decide entrypoint strategy:**
   - **Option A:** Fix `mergeproof_test_harness.py` import errors AND confirm it evaluates MergeProof (not just pytest)
   - **Option B:** Swap to canonical MergeProof entrypoint (if exists)
   - **Option C:** Create minimal MergeProof PR evaluator

2. **Fix 26 import errors** (if keeping pytest harness)

3. **Get clean 0-exit-code runs** on main/PRs before claiming sprint started

### P1 (High)

1. **Identify or create canonical MergeProof PR evaluation script**
   - Should evaluate MergeProof's impact (catch issues, false positives)
   - Should NOT just run pytest

2. **Extend aggregator** to compute false-positive rate (requires human labels per PR)

3. **Link runs to human judgments** (material issue vs false positive per PR)

---

## Verification

```bash
# Check first run result
cd /Users/nguythe/DevAge/worktrees/cu1-merge-deploy
tail -n 1 DevAge/mergeproof_notebook/experiments/self_case_study_runs.jsonl | python3 -m json.tool

# Expected output:
# exit_code: 1
# duration_seconds: 100.964035987854
# notes: null
```

**Timestamp:** 2025-11-22T13:05:00Z  
**Agent:** CU3

---

## Conclusion

**Adversarial verdict:** Experiment scaffolding is complete and correct. But the entrypoint choice is semantically wrong — we are measuring test suite health, not MergeProof as a CI audit product. This means the sprint has not actually started yet.

**Honest position:**
- ✅ "We've wired MergeProof into our own repo's CI with an internal experiment, but we are still debugging the entrypoint."
- ❌ "MergeProof self-case-study is running and passing on AiCan_2.0." (FALSE)
- ❌ "MergeProof has passed its internal sprint validation." (FALSE)

**Next honest step:** Fix or swap the entrypoint, then get clean runs on ≥10 PRs before claiming any validation results.

