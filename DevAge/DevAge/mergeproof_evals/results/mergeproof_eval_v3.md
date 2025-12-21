# MergeProof Validation Analysis

- **Run ID**: `2025-11-19T10:08:50.169060+00:00Z`
- **Dataset**: `mergeproof_eval_v3`

## Dataset Statistics

- Records: 1350
- Gold clusters: 600
- Non-duplicate pairs: 100
- Expected merge decisions: 600

## Metrics

| Metric | Value |
|--------|-------|
| **Precision** | 1.0000 |
| **Recall** | 1.0000 |
| **F1 Score** | 1.0000 |
| **Harmful Merge Rate** | 0.0000 (0 harmful pairs) |
| **Harmful Rate Upper Bound (95%)** | 0.0050 |

### Confusion Matrix

- True Positives (correct merges): 600
- False Positives (incorrect merges): 0
- False Negatives (missed merges): 0

### Statistical Notes

With 0 observed harmful merges and 600 decisions, the 95% upper bound on harmful merge rate is approximately 0.0050.
To achieve ≤0.5% bound, need N ≥ 600 decisions.
