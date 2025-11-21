# MergeProof Science Notebook

**Purpose**: Permanent, auditable record of all MergeProof core evaluation experiments.

**Status**: Active - All evaluation runs are automatically logged here.

---

## Structure

```
DevAge/mergeproof_notebook/
├── index.json                    # Master index of all experiments
├── experiments/
│   └── {experiment_id}/
│       ├── metadata.json        # Experiment configuration
│       ├── metrics.json         # Computed metrics
│       ├── claim_verification.json  # Claim pass/fail results
│       ├── predictions.jsonl    # Model predictions (future)
│       ├── ground_truth.jsonl   # Ground truth labels (future)
│       └── report.md            # Human-readable narrative
└── public_case_studies/         # Polished case studies for sales
```

---

## Current Experiments

See `index.json` for the complete list of experiments.

### Baseline Experiments

- **2025-11-18_core_stub_v0.1**: Stub baseline (no predictions, all metrics = 0)
  - Status: OMIT (reference only)
  - Dataset: mergeproof_eval_v1 (n=15, decisions=6)
  - Verdict: Baseline reference, not a production model

---

## Usage

### Automatic Logging

Every run of `scripts/mergeproof_eval.py` automatically:
1. Creates/updates experiment directory
2. Saves metrics and claim verification
3. Updates `index.json`
4. Generates `report.md`

### Manual Query

```bash
# List all experiments
cat DevAge/mergeproof_notebook/index.json | jq '.experiments[] | .experiment_id'

# View specific experiment
cat DevAge/mergeproof_notebook/experiments/2025-11-18_core_stub_v0.1/report.md
```

---

## Scientific Rigor

### Requirements

- **Dataset Size**: ≥300 records for statistical validity
- **Decisions**: ≥600 decisions for HMR confidence bounds
- **Claims**: All claims must be verified via `verify_claim.py`

### Verdicts

- **KEEP**: All critical claims pass, ready for production
- **INTEGRATE**: Some claims pass, needs refinement
- **OMIT**: All claims fail, not production-ready

---

## Sales Use

This notebook provides **auditable evidence** for sales conversations:

1. **Show the process**: Demonstrate scientific rigor
2. **Show the progress**: Baseline → improvements over time
3. **Show the honesty**: Failed experiments are documented (builds trust)

**Current Status**: Baseline experiments only. Real evaluation experiments will be added as core logic is implemented.

---

**Last Updated**: 2025-11-18  
**Notebook ID**: mergeproof_science_notebook

