# SUBJECT_DELTA Trial Instructions

**Objective:** Run a research-grade MergeProof audit on AiCan_2.0 (this repository) following the same protocol as SUBJECT_CHARLIE.

**Status:** Ready for execution  
**Expected Outcome:** Second internal case study with scientific gate PASS

---

## Prerequisites

- MergeProof engine canonicalized (feat/mergeproof-canonicalization branch)
- Scientific gate verifier functional
- All production scripts marked and verified

---

## Trial Configuration

**Subject ID:** `SUBJECT_DELTA`  
**Repository:** `git@github.com:A-iCan/AiCan_2.0.git` (this repo)  
**Branch:** `main`  
**Audit Date:** `$(date -I)` (today's date in YYYY-MM-DD format)

---

## Execution Steps

### 1. Set Environment Variables

```bash
cd /Users/nguythe/DevAge

export SUBJECT_ID="SUBJECT_DELTA"
export GIT_REPO_URL="git@github.com:A-iCan/AiCan_2.0.git"
export GIT_BRANCH="main"
export AUDIT_DATE="$(date -I)"
export OUT_DIR="DevAge/audits/${SUBJECT_ID}/${AUDIT_DATE}"
```

### 2. Run MergeProof Audit

```bash
python3 scripts/run_mergeproof_audit.py \
  --repo-url "$GIT_REPO_URL" \
  --branch "$GIT_BRANCH" \
  --subject-id "$SUBJECT_ID" \
  --output-dir "$OUT_DIR"
```

**Expected outputs:**
- `$OUT_DIR/summary.json` (with client_commit, engine_commit, engine_version, risk_score, verdict, findings)
- `$OUT_DIR/report.md` (generated report)
- Raw logs in `$OUT_DIR/`

### 3. Generate Report

```bash
python3 scripts/generate_mergeproof_report.py \
  --summary "${OUT_DIR}/summary.json" \
  --output "${OUT_DIR}/report.md"
```

### 4. Log Audit Run

```bash
python3 scripts/log_audit_run.py \
  --summary "${OUT_DIR}/summary.json" \
  --repo-slug "$SUBJECT_ID" \
  --date "$AUDIT_DATE" \
  --log-environment
```

**Expected outputs:**
- Entry in `DevAge/mergeproof_notebook/experiments/audit_runs.jsonl`
- Entry in `DevAge/mergeproof_notebook/experiments/audit_environment.jsonl`

### 5. Run Aggregator

```bash
python3 DevAge/mergeproof_notebook/aggregate_trials.py
```

**Expected output:**
- Updated `DevAge/mergeproof_notebook/experiments/aggregate_trials.json`
- Updated `DevAge/mergeproof_notebook/experiments/aggregate_trials.csv`

### 6. Verify Scientific Gate

```bash
python3 DevAge/mergeproof_notebook/verify_scientific_gate.py "$SUBJECT_ID"
```

**Expected result:** `[PASS] Scientific gate checks passed for SUBJECT_DELTA`

---

## Verification Checklist

Before marking SUBJECT_DELTA as complete, verify:

- [ ] `summary.json` contains all required fields:
  - [ ] `client_commit` (non-empty SHA)
  - [ ] `engine_commit` (non-empty SHA)
  - [ ] `engine_version` (matches `mergeproof-v0.1-charlie`)
  - [ ] `risk_score` (0.0-1.0)
  - [ ] `verdict` (ALLOW/NEEDS_REVIEW/BLOCK)
  - [ ] `findings` (list, may be empty)

- [ ] `report.md` generated and readable

- [ ] Audit run logged to `audit_runs.jsonl`

- [ ] Environment entry logged to `audit_environment.jsonl` with:
  - [ ] `engine_commit`
  - [ ] `engine_version`
  - [ ] `platform`
  - [ ] `python_version`

- [ ] Aggregator includes SUBJECT_DELTA row

- [ ] Scientific gate: **PASS**

---

## Expected Artifacts

After successful execution:

```
DevAge/audits/SUBJECT_DELTA/YYYY-MM-DD/
├── summary.json
├── report.md
├── TRIAL_INDEX_*.md
└── [logs, stdout, stderr if any]

DevAge/mergeproof_notebook/experiments/
├── audit_runs.jsonl (new entry for SUBJECT_DELTA)
├── audit_environment.jsonl (new entry for SUBJECT_DELTA)
├── aggregate_trials.json (updated with SUBJECT_DELTA)
└── aggregate_trials.csv (updated with SUBJECT_DELTA)
```

---

## Success Criteria

**SUBJECT_DELTA trial is complete when:**

1. ✅ All artifacts generated
2. ✅ Scientific gate returns **PASS**
3. ✅ All verification checklist items met
4. ✅ Trial index created

---

## Post-Trial Actions

Once SUBJECT_DELTA passes the scientific gate:

1. **Create case study** (optional):
   - `docs/MERGEPROOF_CASE_STUDY_SUBJECT_DELTA.md`
   - Follow same format as SUBJECT_CHARLIE case study

2. **Update aggregator dataset:**
   - Verify both SUBJECT_CHARLIE and SUBJECT_DELTA appear in `aggregate_trials.json`

3. **Post to Team Bus:**
   - STATUS message confirming SUBJECT_DELTA completion
   - Include risk score, verdict, findings count
   - Confirm scientific gate PASS

---

## Troubleshooting

### If scientific gate fails:

1. Check which specific check failed (engine_version, engine_commit, client_commit consistency)
2. Review `verify_scientific_gate.py` output for specific mismatches
3. Fix inconsistencies (e.g., backfill missing fields, regenerate logs)
4. Re-run scientific gate

### If audit run fails:

1. Check `summary.json` for `error` field
2. Review logs in `$OUT_DIR/`
3. Verify repo access and branch name
4. Re-run audit with corrected parameters

### If aggregator fails:

1. Check `audit_runs.jsonl` for valid JSON entries
2. Verify `summary_path` in run entries points to valid files
3. Check file permissions

---

## Notes

- This trial uses the **same engine version** as SUBJECT_CHARLIE (`mergeproof-v0.1-charlie`)
- The audit is on **this repository** (AiCan_2.0), so it's a self-audit
- Results can be used as a second internal case study
- Both SUBJECT_CHARLIE and SUBJECT_DELTA will appear in the aggregated dataset

---

**Ready to execute?** Run the steps above in sequence. Post STATUS to Team Bus when complete.

