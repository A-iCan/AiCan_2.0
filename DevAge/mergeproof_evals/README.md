# MergeProof Validation Data Directory

This directory contains empirical data from MergeProof validation audits.

## Structure

```
DevAge/mergeproof_evals/
├── README.md                          # This file
├── VALIDATION_PLAN.md                 # Validation protocol
├── validation_log.json                # Aggregated validation results
├── sales_metrics_report.md             # Sales-ready metrics report
├── {repo_name}_lighthouse_baseline.json
├── {repo_name}_lighthouse_after.json
├── {repo_name}_metrics_baseline.json
├── {repo_name}_metrics_after.json
├── {repo_name}_fix_list_baseline.md
└── {repo_name}_fix_list_after.md
```

## Usage

### 1. Run Baseline Audit

```bash
python3 scripts/audit_wrapper.py https://your-target-url.com/ \
  --baseline \
  --repo-name your_repo_name
```

### 2. Apply Fixes (Manual, 6 hours max)

Follow the prioritized fix list in `{repo_name}_fix_list_baseline.md`

### 3. Run After Audit

```bash
python3 scripts/audit_wrapper.py https://your-target-url.com/ \
  --after \
  --repo-name your_repo_name
```

### 4. Update Validation Log

Manually update `validation_log.json` with:
- Baseline metrics
- After metrics
- Time spent
- Fixes applied

### 5. Generate Sales Metrics

```bash
python3 scripts/validate_mergeproof_claims.py
```

This generates `sales_metrics_report.md` with validated claims.

## Data Integration

Validation results feed into:
- `EXPERIMENTS_MERGEPROOF.yaml` (calibrate priors)
- Sales pitch (use real numbers)
- Case studies (before/after metrics)

