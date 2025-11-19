# MergeProof Science Notebook (V2)

This notebook logs MergeProof experiments with enough detail to brief a skeptical CTO.
Fill out one block per experiment.

---

## TEMPLATE
- Experiment ID:
- Date:
- Repo / URL:
- Client / Context:
- Hypothesis:
- Baseline Lighthouse (Perf / Acc / BP / SEO):
- After Lighthouse (Perf / Acc / BP / SEO):
- Time Spent (hours):
- Estimated hourly value impact ($/hr):
- Claims met (Y/N + details):
- Next actions:

---

## LOG

### MP-2025-11-001 – Baseline MergeProof Landing Measurement
- **Date:** 2025-11-19
- **Repo / URL:** `mergeproof_landing` / `http://localhost:8000/mergeproof.html` (DevAge/docs served locally for Lighthouse)
- **Client / Context:** Internal baseline before outbound push
- **Hypothesis:** Verify tooling + guardrails by capturing reference Lighthouse scores.
- **Baseline Lighthouse:** Perf 100 / Acc 83 / BP 96 / SEO 100
- **After Lighthouse:** Perf 100 / Acc 83 / BP 96 / SEO 100
- **Time Spent (hours):** 0.3
- **Estimated hourly value impact ($/hr):** 0 (instrumentation only)
- **Claims met:** ✅ Measurement + documentation pipeline verified; improvement claim deferred until next run.
- **Next actions:** Implement accessibility/perf fixes, rerun audit, attach evidence to first customer outreach.
