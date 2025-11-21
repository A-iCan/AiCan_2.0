# MergeProof Case Study: A-iCan/AiCan_2.0 (Internal Phase I)
**Date:** 2025-11-21  
**Status:** PHASE I - DATA COLLECTION  
**Type:** Internal Case Study (Dogfooding)

---

## Executive Summary

**Objective:**
Use A-iCan/AiCan_2.0 as the first MergeProof case study, collecting statistically honest, falsifiable metrics to validate MergeProof effectiveness.

**Critical Constraints:**
- This is **Phase I internal study** - not extrapolated to all repos
- All metrics must be **falsifiable** and **trackable**
- Zero regression requirement: MergeProof must not degrade CI health, claims hygiene, or development velocity
- Honest reporting: report both wins and failures

---

## 1. Explicit Hypotheses (Falsifiable)

### H1: CI Quality Hypothesis
**Hypothesis:** Running MergeProof on all PRs into `main` will reduce **post-merge CI regressions** (failed builds after merge, hotfix PRs) by **≥ 50%** over 30 days, compared to the previous 30 days.

**Null Hypothesis (H0):** No significant change in post-merge regression rate.

**Metrics:**
- Post-merge CI failures (builds that fail on `main` after merge)
- Hotfix PRs created within 24h of merge
- Revert rate (PRs that are reverted)

**Measurement:**
- **Baseline period:** 30 days before MergeProof CI integration (historical data)
- **Treatment period:** 30 days after MergeProof CI integration
- **Comparison:** Regression rate (failures/PRs merged) pre vs post

**Success Criteria:**
- ≥50% reduction in post-merge regression rate
- p < 0.05 (if statistical test possible)
- No increase in false positives (PRs blocked that shouldn't be)

---

### H2: Review Efficiency Hypothesis
**Hypothesis:** MergeProof will reduce **median human review time per PR** (first review-to-merge duration) by **≥ 20%** without increasing defect rate.

**Null Hypothesis (H0):** No significant change in review time.

**Metrics:**
- Median time from PR creation to first review
- Median time from first review to merge
- Total time from PR creation to merge

**Measurement:**
- **Baseline period:** 30 days before MergeProof
- **Treatment period:** 30 days after MergeProof
- **Control:** PRs with MergeProof annotations vs PRs without (if applicable)

**Success Criteria:**
- ≥20% reduction in median review-to-merge time
- No increase in defect rate (post-merge regressions)
- No decrease in code quality (maintain CI pass rate)

---

### H3: Claims Hygiene Hypothesis
**Hypothesis:** MergeProof + `verify_claim.py` will reduce **unsupported public claims** in docs by **≥ 80%**, measured as flagged vs fixed instances.

**Null Hypothesis (H0):** No significant change in claims violations.

**Metrics:**
- Number of unsupported claims flagged by `verify_claim.py`
- Number of claims fixed (removed or backed by experiments)
- Claims violation rate (violations/docs updated)

**Measurement:**
- **Baseline:** Run `verify_claim.py --strict` on current docs (snapshot)
- **Treatment:** Track violations over 30 days after MergeProof CI integration
- **Comparison:** Violation rate pre vs post

**Success Criteria:**
- ≥80% reduction in unsupported claims
- Claims fixed rate ≥ violation rate (net improvement)
- Zero new claims without backing experiments

---

### H4: Monetization Feedback Hypothesis
**Hypothesis:** Using MergeProof-generated PR summaries and risk classifications will improve **close rate on MergeProof leads** by **≥ 10%** compared to baseline.

**Null Hypothesis (H0):** No significant change in close rate.

**Metrics:**
- Lead-to-call conversion rate
- Call-to-deal conversion rate
- Overall close rate (leads → deals)

**Measurement:**
- **Baseline:** Historical close rates from `monetization_log_*.csv`
- **Treatment:** Close rates after including A-iCan_2.0 case study in sales narrative
- **Comparison:** Conversion rates pre vs post case study mention

**Success Criteria:**
- ≥10% improvement in close rate
- n≥30 leads per period (statistical validity)
- Case study mention tracked in monetization logs

---

## 2. Data Collection Schema

### 2.1 MergeProof Eval Events (Bus Events)

**Event Type:** `MERGEPROOF_EVAL`

**Schema:**
```json
{
  "cap": "MERGEPROOF",
  "event_type": "MERGEPROOF_EVAL",
  "ts": "2025-11-21T14:32:05Z",
  "payload": {
    "pr_number": 2419,
    "pr_author": "CU",
    "branch": "feat/mergeproof-minimal-harness",
    "risk_level": "medium",
    "mergeproof_score": 0.72,
    "issues_detected": [
      {"type": "security", "severity": "high", "file": "scripts/validate_mergeproof_claims.py"},
      {"type": "performance", "severity": "medium", "file": "scripts/audit_wrapper.py"}
    ],
    "files_changed": 5,
    "lines_added": 150,
    "lines_removed": 50,
    "ci_status": "passed",
    "scientific_gate_status": "passed"
  },
  "correlation_id": "mergeproof_eval_PR_2419"
}
```

**Collection:** Via `bus/events_mergeproof_writer.py` on each PR eval

---

### 2.2 CI Regression Events

**Event Type:** `CI_REGRESSION`

**Schema:**
```json
{
  "cap": "CI",
  "event_type": "CI_REGRESSION",
  "ts": "2025-11-21T15:00:00Z",
  "payload": {
    "pr_number": 2419,
    "merged_at": "2025-11-21T14:45:00Z",
    "regression_detected_at": "2025-11-21T15:00:00Z",
    "failure_type": "build_failure|test_failure|deployment_failure",
    "hotfix_pr_number": 2420,
    "mergeproof_risk_level": "medium",
    "mergeproof_score": 0.72
  },
  "correlation_id": "ci_regression_PR_2419"
}
```

**Collection:** Via CI workflow monitoring or post-merge checks

---

### 2.3 Claims Violation Events

**Event Type:** `CLAIMS_VIOLATION`

**Schema:**
```json
{
  "cap": "CLAIMS",
  "event_type": "CLAIMS_VIOLATION",
  "ts": "2025-11-21T14:32:05Z",
  "payload": {
    "file": "docs/MERGEPROOF_CASE_STUDY_AICAN.md",
    "violation_type": "unsupported_claim|missing_experiment",
    "claim_text": "MergeProof reduces regressions by 50%",
    "status": "flagged|fixed",
    "fixed_at": "2025-11-21T15:00:00Z"
  },
  "correlation_id": "claims_violation_docs_MERGEPROOF_CASE_STUDY"
}
```

**Collection:** Via `scripts/verify_claim.py --strict` runs

---

### 2.4 Monetization Outcomes (Existing)

**Event Type:** `LEAD_CREATED`, `DEAL_CLOSED`

**Schema:** (Already defined in monetization logs)

**Collection:** Via `scripts/log_outcome.py` and monetization logs

**Enhancement:** Add `case_study_mentioned` boolean field

---

## 3. Implementation Tasks (CU)

### CU2 – CI / Integrations

**Task 2.1: Verify MergeProof Eval Script**
```bash
# Test mergeproof_eval.py locally
python3 scripts/mergeproof_eval.py --help
python3 scripts/mergeproof_eval.py --pr-number 2419 --dry-run
```

**Task 2.2: Wire MergeProof into CI**
- Add job to `.github/workflows/aican-scientific-gate.yml`:
  - Run `scripts/mergeproof_eval.py` on each PR
  - Post PR comment with risk classification
  - Emit bus event via `events_mergeproof_writer.py`

**Task 2.3: Baseline Snapshot**
- Compute baseline metrics from last 30 days of commits:
  - Post-merge CI failures
  - Hotfix PRs
  - Revert rate
  - Review times (from PR metadata)

**Task 2.4: Post-Merge Regression Detection**
- Add CI job that monitors `main` branch after merges
- Detect CI failures within 24h of merge
- Emit `CI_REGRESSION` events

---

### CU1 – Monetization / Leads

**Task 1.1: Instrument Leads API**
- Update `scripts/api/leads_mergeproof.py` to log case study mention
- Add `case_study_mentioned` field to lead records

**Task 1.2: Update Sales Narrative**
- Create "A-iCan_2.0 Internal Case Study - Phase I" section
- Include real metrics as they accumulate (no fabricated numbers)
- Track which leads see the case study

**Task 1.3: Log Case Study Mentions**
- Update `scripts/log_outcome.py` to include `case_study_mentioned` field
- Correlate case study mentions with close rates

---

### CU3 – Analytics

**Task 3.1: Case Study Metrics Script**
- Create `scripts/mergeproof_case_study_metrics.py`:
  - Reads bus events (MERGEPROOF_EVAL, CI_REGRESSION, CLAIMS_VIOLATION)
  - Reads PR metadata (via GitHub API)
  - Reads monetization logs
  - Computes pre/post metrics for H1-H4

**Task 3.2: Statistical Analysis**
- Pre/post comparison (30 days baseline vs 30 days treatment)
- Simple t-test or chi-square test if sample sizes permit
- Report p-values and confidence intervals

**Task 3.3: Dashboard/Report Generation**
- Generate `DevAge/mergeproof_evals/aican_case_study/metrics_report.json`
- Generate markdown summary for `MERGEPROOF_CASE_STUDY_AICAN.md`

---

## 4. Success Criteria & Reporting

### 4.1 Reporting Frequency
- **Weekly:** Progress update (PRs evaluated, regressions detected)
- **After 30 days:** Full metrics report (H1-H4 results)

### 4.2 Honest Reporting Requirements
- Report **all** hypotheses, including failures
- Include confidence intervals and p-values where applicable
- Acknowledge limitations (single repo, selection bias, Hawthorne effect)
- Distinguish between correlation and causation

### 4.3 Marketing Use Criteria
- Only use case study in marketing **after** 30-day validation period
- Only claim improvements that meet success criteria (≥50% for H1, ≥20% for H2, etc.)
- Include disclaimers: "Internal Phase I study - results may vary"

---

## 5. Current Status

**Status:** PHASE I - DATA COLLECTION  
**Baseline Period:** [TBD - 30 days before CI integration]  
**Treatment Period:** [TBD - 30 days after CI integration]  

**Next Steps:**
1. CU2: Wire MergeProof into CI (Task 2.1-2.4)
2. CU1: Instrument leads API (Task 1.1-1.3)
3. CU3: Create metrics script (Task 3.1-3.3)
4. Begin baseline data collection
5. After 30 days: Run full analysis and update this doc

---

**Status:** READY FOR IMPLEMENTATION  
**Next:** CU2 wires MergeProof into CI, CU3 creates metrics script

