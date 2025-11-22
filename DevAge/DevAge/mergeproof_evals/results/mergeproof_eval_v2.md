# MergeProof Validation Analysis

- **Run ID**: `2025-11-19T09:39:30.623534+00:00Z`
- **Dataset**: `mergeproof_eval_v2`

## Dataset Statistics

- Records: 360
- Gold clusters: 160
- Non-duplicate pairs: 20
- Expected merge decisions: 160

## Metrics

| Metric | Value |
|--------|-------|
| **Precision** | 1.0000 |
| **Recall** | 1.0000 |
| **F1 Score** | 1.0000 |
| **Harmful Merge Rate** | 0.0000 (0 harmful pairs) |
| **Harmful Rate Upper Bound (95%)** | 0.0187 |

### Confusion Matrix

- True Positives (correct merges): 160
- False Positives (incorrect merges): 0
- False Negatives (missed merges): 0

### Statistical Notes

⚠️ **Warning**: Dataset has only 160 merge decisions.
For rigorous harmful merge rate bounds (≤0.5% with 95% confidence), recommend ≥600 decisions.

With 0 observed harmful merges and 160 decisions, the 95% upper bound on harmful merge rate is approximately 0.0187.
To achieve ≤0.5% bound, need N ≥ 600 decisions.
