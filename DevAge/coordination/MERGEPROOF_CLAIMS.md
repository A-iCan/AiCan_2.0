# MergeProof Claims Specification (FQS)

**Product**: MergeProof Record Deduplication System  
**Version**: 1.0  
**Date**: 2025-01-27  
**Status**: EXPERIMENTAL - Claims pending validation

---

## Functional (F)

### Core Function

MergeProof takes a set of records (e.g., leads/contacts) from one or more sources and returns:

1. **Proposed duplicate clusters** - Groups of records that MergeProof believes represent the same entity
2. **Merge plan for each cluster** - Specification of:
   - Which record survives (canonical record)
   - Which fields are combined from merged records
   - Confidence scores for each merge decision
3. **Manual review flags** - Clusters flagged for human review due to:
   - Low confidence scores
   - Ambiguous field matches
   - Explicit conflict resolution requirements

### Input Format

- **Records**: List of dictionaries with fields such as:
  - `email`, `phone`, `name`, `company`, `country`, `last_activity`, etc.
- **Config**: Optional configuration specifying:
  - Match thresholds (e.g., email similarity ≥ 0.95)
  - Field weights for matching
  - Conflict resolution rules

### Output Format

- **Clusters**: List of lists, where each inner list contains record IDs that should be merged
- **Merge plans**: Dict mapping cluster ID to merge specification
- **Review flags**: List of cluster IDs requiring manual review

---

## Quality (Q) - Numeric Thresholds

### Primary Metrics

**Target Performance (on `mergeproof_eval_v1` dataset):**

| Metric | Threshold | Direction | Statistical Requirement |
|--------|-----------|-----------|------------------------|
| **Merge Precision** | ≥ 0.98 | Higher is better | Of all merges proposed, ≥98% are correct |
| **Merge Recall** | ≥ 0.85 | Higher is better | Of all merges that should happen, ≥85% are caught |
| **Harmful Merge Rate** | ≤ 0.005 (0.5%) | Lower is better | ≤0.5% of merges are harmful (wrong entities merged) |

### Statistical Rigor Requirements

**Harmful Merge Rate Confidence:**

To claim "harmful merge rate ≤ 0.5% with 95% confidence" when observing 0 harmful merges:

- **Minimum dataset size**: N ≥ 600 merge decisions
- **Formula**: p_max ≈ 3/N (one-sided 95% upper bound)
- **Example**: With N=600 and 0 observed harmful merges, p_max ≈ 0.005 (0.5%)

**If harmful merges are observed:**

- Count explicitly: `harmful_fp_pairs` / `pred_pairs_total`
- Require larger N to achieve confidence bound
- Document all harmful merges for analysis

### Secondary Metrics

| Metric | Target | Purpose |
|--------|--------|---------|
| **F1 Score** | ≥ 0.91 | Balanced precision/recall |
| **False Positive Pairs** | Minimize | Incorrect merge proposals |
| **False Negative Pairs** | Minimize | Missed merges |

---

## Scope (S)

### Validated Dataset Types

**Current Validation Scope:**

- **CRM-style records** with fields:
  - `email` (primary identifier)
  - `phone` (secondary identifier)
  - `name` (fuzzy matching)
  - `company` (fuzzy matching)
  - `country`, `city` (geographic context)
  - `last_activity` (temporal metadata)

### Validation Locale/Domain Limits

**Tested:**
- Western name formats (English, common European)
- US/Canada phone number formats
- Common email domain patterns

**Untested (Out of Scope):**
- Non-Western name formats (Asian, Middle Eastern, etc.)
- International phone formats (outside US/Canada)
- Non-Latin character sets
- Highly specialized domains (medical records, financial data with strict regulations)

### Dataset Size Range

**Tested:**
- Small batches: 10-100 records
- Medium batches: 100-1,000 records
- Large batches: 1,000-10,000 records (performance testing)

**Not Tested:**
- Very large batches: >10,000 records (scalability untested)
- Real-time streaming (batch processing only)

### Data Quality Assumptions

**Assumed:**
- Records contain at least one of: `email`, `phone`, `name`
- Field values are mostly accurate (not adversarial/corrupted)
- Duplicates are unintentional (not malicious data poisoning)

**Not Handled:**
- Adversarial inputs designed to cause false merges
- Heavily corrupted data (>50% fields missing/invalid)
- Intentional duplicates (e.g., multiple accounts for same person)

---

## Out-of-Scope Claims

**MergeProof does NOT claim:**

1. **Zero harmful merges** - We target ≤0.5% with statistical confidence
2. **Universal applicability** - Only validated on CRM-style records in tested locales
3. **Real-time processing** - Batch processing only
4. **Adversarial robustness** - Not tested against malicious inputs
5. **Regulatory compliance** - Not validated for HIPAA, GDPR merge requirements

---

## Validation Status

**Current State**: EXPERIMENTAL

**Validation Requirements (Before Production Claims):**

- [ ] Gold-standard dataset with ≥600 merge decisions created
- [ ] Evaluation harness (`scripts/mergeproof_eval.py`) implemented
- [ ] Metrics computed on gold dataset
- [ ] All thresholds met (precision ≥0.98, recall ≥0.85, harmful rate ≤0.005)
- [ ] CI integration blocking PRs that violate thresholds
- [ ] Validation report published

**Until validation complete**: MergeProof must be positioned as **experimental/beta** with explicit scope limitations.

---

## References

- **Evaluation Dataset**: `data/mergeproof_eval_v1.yaml`
- **Evaluation Harness**: `scripts/mergeproof_eval.py`
- **Metrics Output**: `monetization/metrics/MERGEPROOF_EVAL_*.json`
- **Validation Report**: `coordination/MERGEPROOF_VALIDATION_ANALYSIS.md`

