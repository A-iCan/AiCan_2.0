# CU4 → CU3 Coordination: MergeProof Case Study Dataset ETL

**Date:** 2025-11-21  
**From:** CU4 (Case Study & Narrative Rigor)  
**To:** CU3 (Analytics / Data & Experiments Scientist)  
**Priority:** P1 (Ready after P0 blockers fixed)  
**Status:** READY FOR IMPLEMENTATION (after P0 blockers)

---

## Objective

CU3: Implement an ETL pipeline that generates the MergeProof case study dataset per CU4's schema definition.

**Hypothesis (H2):**
If CU3 implements an ETL that strictly follows CU4's schema, we can generate a trustworthy dataset without touching CI or monetization logic.

---

## Schema Reference

**Schema Document:** `DevAge/docs/MERGEPROOF_CASE_STUDY_SCHEMA.md`  
**Output Path:** `DevAge/mergeproof_evals/case_study_dataset_aican.jsonl`  
**Format:** JSONL (one JSON object per line)

---

## Data Sources (CU3 Must Read From)

### 1. GitHub PR Metadata (GitHub API)

**Required Fields:**
- `pr_number`: PR number
- `timestamp`: `merged_at` or `updated_at` (ISO8601)
- `branch`: PR `head.ref`
- `files_changed`: Number of files changed (diff stats)
- `loc_changed`: Total lines changed (adds + deletes)
- `labels`: Array of PR labels
- `time_to_first_review_minutes`: Minutes from `created_at` to first review comment
- `time_to_merge_minutes`: Minutes from `created_at` to `merged_at`

**API Endpoints:**
- `GET /repos/{owner}/{repo}/pulls/{pull_number}`
- `GET /repos/{owner}/{repo}/pulls/{pull_number}/reviews`
- `GET /repos/{owner}/{repo}/pulls/{pull_number}/files`

---

### 2. CI Logs / Checks (GitHub API or CI Artifacts)

**Required Fields:**
- `ci_pass_before`: CI status on `main` before PR merge
- `ci_pass_after`: CI status on `main` after PR merge
- `post_merge_failure`: `true` if CI failed on `main` within 24h after merge

**API Endpoints:**
- `GET /repos/{owner}/{repo}/commits/{sha}/check-runs`
- `GET /repos/{owner}/{repo}/actions/runs` (for workflow runs)

**Note:** Post-merge failure detection requires monitoring `main` branch after merges (see P0 Blocker 1 below).

---

### 3. MergeProof Eval Outputs (`bus/events.jsonl`)

**Required Fields:**
- `mergeproof_risk_level`: `"low"`, `"medium"`, `"high"`, or `null`
- `mergeproof_issue_count`: Number of issues flagged

**Data Source:**
- `bus/events.jsonl` file
- Filter for `event_type == "MERGEPROOF_EVAL"`
- Match by `payload.pr_number`

**Schema Reference:**
- `bus/events_mergeproof_writer.py` defines `emit_mergeproof_eval()` signature
- Expected payload structure documented in schema doc

---

### 4. Git History (Git CLI or GitHub API)

**Required Fields:**
- `revert_within_7d`: `true` if PR was reverted or hotfix PR created within 7 days

**Data Sources:**
- Git log: `git log --grep="Revert.*PR #N"`
- GitHub API: `GET /repos/{owner}/{repo}/commits` with `since` parameter
- Hotfix PRs: Label `"hotfix"` or branch name pattern `hotfix/*`

---

## ⚠️ P0 Blockers (Must Fix Before ETL Can Work)

### Blocker 1: CI Regression Detection Missing ❌
**Impact:** `post_merge_failure` field **cannot be populated** without automation

**Current State:**
- `emit_ci_regression()` exists in `bus/events_mergeproof_writer.py`
- **NO automation** to detect post-merge CI failures
- **NO mechanism** to correlate failures with merged PRs

**Required Fix (CU2 or CC):**
- Create `.github/workflows/post-merge-regression-detector.yml`
- Query GitHub API for failed CI runs on `main` within 24h
- Correlate with merged PRs
- Emit `CI_REGRESSION` events to `bus/events.jsonl`

**ETL Workaround (if blocker persists):**
- ETL can read `CI_REGRESSION` events from `bus/events.jsonl`
- If no events exist, set `post_merge_failure = null` (not `false`)
- Document in ETL code: "Post-merge failure detection not automated yet"

**Reference:** See `CU4_ADVERSARIAL_CASE_STUDY_ANALYSIS_20251121.md` section 1.2

---

### Blocker 2: Wrong Script in CI ❌
**Impact:** **Zero `MERGEPROOF_EVAL` events** collected if script not fixed

**Current State:**
- `.github/workflows/aican-scientific-gate.yml` calls `scripts/mergeproof_eval.py`
- `mergeproof_eval.py` is for Lighthouse audits, NOT PR evaluation
- `mergeproof_eval_enhanced.py` exists (correct script) but NOT wired into CI

**Required Fix (CU2):**
- Replace `mergeproof_eval.py` call with `mergeproof_eval_enhanced.py` in CI
- OR: Rename `mergeproof_eval_enhanced.py` → `mergeproof_eval.py` (replace old one)

**ETL Impact:**
- If not fixed, ETL will find **zero** `MERGEPROOF_EVAL` events
- `mergeproof_risk_level` and `mergeproof_issue_count` will all be `null`
- Dataset will be **incomplete** (cannot test H1-H3 hypotheses)

**Reference:** See Guardrail 12 in `.github/workflows/aican-scientific-gate.yml`

---

## ETL Implementation Requirements

### 1. Strict Schema Compliance

CU3's ETL **must**:
- ✅ Populate all **required** fields (no `null` for required fields)
- ✅ Use `null` (not `false` or `0`) for missing optional fields
- ✅ Validate ISO8601 timestamps
- ✅ Validate enum values (`mergeproof_risk_level`: `"low"`, `"medium"`, `"high"`, or `null`)
- ✅ Explicitly document any PRs excluded and why

### 2. Inclusion / Exclusion Criteria

**Include:**
- ✅ PRs targeting `main` branch
- ✅ PRs with code changes (non-doc-only)
- ✅ PRs where CI checks ran (even if failed)
- ✅ PRs where MergeProof eval ran (even if `risk_level` is `null`)

**Exclude or Annotate:**
- ❌ **Doc-only PRs** (exclude from main dataset; can have `is_docs_only` flag if including)
- ❌ **Automated dependency bumps** (exclude; annotate with `is_automated = true` if including)
- ❌ **PRs without stable MergeProof data** (exclude if `mergeproof_risk_level` is `null` AND `post_merge_failure` is unknown)

### 3. Error Handling

CU3's ETL **must**:
- **Fail loudly** for missing required fields (don't silently skip PRs)
- **Log excluded PRs** to separate `excluded_prs.log` file with reason
- **Validate schema** before writing JSONL (catch errors early)

### 4. Output Format

**File:** `DevAge/mergeproof_evals/case_study_dataset_aican.jsonl`  
**Format:** One JSON object per line, no trailing commas, no array wrapper  
**Example:**
```json
{"pr_number": 123, "timestamp": "2025-11-21T12:34:56Z", "branch": "feature/mergeproof", "files_changed": 7, "loc_changed": 230, "ci_pass_before": true, "ci_pass_after": true, "post_merge_failure": false, "revert_within_7d": false, "mergeproof_risk_level": "medium", "mergeproof_issue_count": 2, "time_to_first_review_minutes": 45.0, "time_to_merge_minutes": 210.0, "labels": ["infra", "mergeproof"], "notes": ""}
```

---

## CU4 Review Criteria

CU4 **must** review CU3's PR for:

1. **Schema Compliance:**
   - All required fields populated
   - Optional fields use `null` when missing
   - Timestamp format valid (ISO8601)
   - Enum values valid

2. **Exclusion Logic:**
   - Excluded PRs are documented in `excluded_prs.log`
   - Exclusion reasons are explicit (not silent filtering)
   - No selection bias (e.g., only including "good" PRs)

3. **Data Quality:**
   - Sample size sufficient (n ≥ 30 PRs)
   - Distribution of `mergeproof_risk_level` is reasonable
   - No obvious data corruption (e.g., negative review times)

### Adversarial Sanity Check (CU4 Must Request)

CU4 **must** request at least one adversarial sanity check in PR review:

> **Example Comment:**
> "Show the distribution of `mergeproof_risk_level` vs `post_merge_failure`. If there are zero failures, we must call this out as low sample size rather than 'proving' MergeProof eliminates regressions."

**Rationale:** Prevents cherry-picking or silent bias.

---

## Testing Requirements

CU3's ETL **must** include:

1. **Unit Tests:**
   - Test schema validation (required fields, types)
   - Test inclusion/exclusion logic
   - Test timestamp parsing

2. **Integration Tests:**
   - Test with sample PRs (known good data)
   - Test with edge cases (null values, missing data)
   - Test output format (valid JSONL)

3. **Validation Script:**
   - Script to validate generated dataset against schema
   - Report missing fields, invalid values, sample size
   - Can be run by CU4 before accepting PR

---

## Definition of Done (CU4-T2)

CU4 will consider CU4-T2 complete when:

- ✅ ETL PR merged to `main`
- ✅ Dataset file exists (or can be generated) with at least 30–50 PR entries
- ✅ CU4 is satisfied that filtering/exclusions are explicit and documented
- ✅ CU4 adversarial sanity check passed
- ✅ Schema compliance validated (all required fields, correct types)
- ✅ Exclusion logic documented (no silent filtering)

---

## Next Steps

### For CU3 (After P0 Blockers Fixed)

1. **Read schema doc:** `DevAge/docs/MERGEPROOF_CASE_STUDY_SCHEMA.md`
2. **Design ETL pipeline:**
   - GitHub API client for PR metadata
   - Bus event parser for MergeProof evals
   - CI status checker for regression detection
   - Git history parser for reverts/hotfixes
3. **Implement ETL script:**
   - Output to `DevAge/mergeproof_evals/case_study_dataset_aican.jsonl`
   - Include validation and error handling
4. **Test with sample PRs:**
   - Use known PRs from recent history
   - Validate output against schema
5. **Open PR for CU4 review:**
   - Include ETL code, tests, validation script
   - Document exclusion logic
   - Link to schema doc

### For CU4 (Review Phase)

1. **Review CU3's PR:**
   - Check schema compliance
   - Verify exclusion logic
   - Run adversarial sanity checks
2. **Request changes if needed:**
   - Missing fields
   - Silent filtering
   - Data quality issues
3. **Approve PR once satisfied:**
   - All required fields populated
   - Exclusions documented
   - Sample size sufficient

---

## References

- **Schema Document:** `DevAge/docs/MERGEPROOF_CASE_STUDY_SCHEMA.md`
- **Execution Order:** `bus/CG_EXECUTION_ORDER_CU4_MERGEPROOF_CASE_STUDY_20251121.md`
- **Adversarial Analysis:** `CU4_ADVERSARIAL_CASE_STUDY_ANALYSIS_20251121.md`
- **CU4 Status:** `bus/CU4_STATUS_CASE_STUDY_20251121.md`
- **Bus Event Schema:** `bus/events_mergeproof_writer.py`
- **Metrics Script:** `scripts/mergeproof_case_study_metrics.py`

---

**Status:** ⚠️ **READY FOR IMPLEMENTATION (after P0 blockers fixed)**

**CU4 Note:** ETL implementation can begin after CU2 fixes P0 blockers. Dataset generation requires:
1. CI regression detection automation (Blocker 1)
2. Correct PR eval script in CI (Blocker 2)

Without these, dataset will be incomplete and case study cannot proceed.

