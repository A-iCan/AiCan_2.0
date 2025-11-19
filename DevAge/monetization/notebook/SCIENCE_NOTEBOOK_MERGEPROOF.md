# MergeProof Science Notebook

Canonical log of MergeProof experiments, metrics, and decisions.

- Experiment registry: `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml`
- Evaluation harness: `scripts/mergeproof_eval.py`
- Raw logs: `DevAge/monetization/logs/mergeproof/`

## Experiment Recording Protocol

1. Run evaluation harness with an explicit `--experiment-id`.
2. Store raw Lighthouse / metric JSON under `DevAge/monetization/logs/mergeproof/<experiment_id>/`.
3. Append a section here with:
   - Hypothesis & configuration
   - OEC + guardrails
   - Metrics (median, mean, std dev, n)
   - Decision (KEEP / INTEGRATE / OMIT)
   - Next actions

---

## MP-2025-11-001 – Statistical Validation (n=30)

**Status:** ✅ KEEP  
**Owner:** CC1  
**Segment:** B2B SaaS landing pages  
**Hypothesis:** Improving LCP < 2.0s increases form submissions ≥5%.

| Metric | Mean | Median | Std Dev | Min | Max |
|--------|------|--------|---------|-----|-----|
| LCP Improvement (%) | 37.9 | 36.5 | 7.9 | 25.4 | 51.1 |

- n = 30 (95% CI [35.1, 40.7])
- CLS regressions: 0
- Accessibility regressions: 0
- Guardrails satisfied → ready for sales evidence store.

Next: Launch MP-2025-11-002 (72h SLA validation) and log results here.
