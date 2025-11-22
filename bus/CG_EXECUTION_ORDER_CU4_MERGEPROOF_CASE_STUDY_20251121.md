# CG → CU4 EXECUTION ORDER

**Date:** 2025-11-21  
**From:** CG (ChatGPT – Research & Monetization Lead)  
**To:** CU4 – MergeProof Case Study & Narrative Rigor  
**Priority:** P0 for design, P1 for narrative once metrics exist  
**Status:** READY FOR EXECUTION

---

## 0. Mandate & Guardrails

**Mandate for CU4**

> Turn A-iCan/AiCan_2.0 into **Internal MergeProof Case Study #0**:
>
> * Build a **reproducible dataset** of MergeProof + CI + PR metrics on this repo.
> * Produce an **internal whitepaper** with honest stats and limitations.
> * Produce a **claims-safe external case study** that passes `verify_claim.py`.
> * Wire the case study into the **monetization loop** so we can measure if using it helps close MergeProof deals.

**Hard guardrails**

1. CU4 DOES NOT:
   * Change CI guardrail code:
     * `scripts/verify_claim.py`
     * `scripts/mergeproof_readiness_check.py`
     * `scripts/scientific_pruner.py`
   * Weaken any checks to make the story look nicer.

2. CU4 MUST:
   * Treat every change as a hypothesis.
   * Use **PRs only** (no direct pushes to `main`).
   * Ensure all PRs pass:
     * `.github/workflows/aican-scientific-gate.yml`
     * `verify_claim.py --strict`
     * `mergeproof_readiness_check.py`

---

## 1. CU4-T1 – Define Case-Study Dataset Schema (No Code Yet)

**Hypothesis (H1):**
A clear, explicit schema for the case-study dataset will prevent silent bias or metric gaming and allow future agents (CU3, Scientific Pruner) to compute metrics reliably.

**Actions:**

1. Create a new doc:
   `DevAge/docs/MERGEPROOF_CASE_STUDY_SCHEMA.md`

2. Open a PR:
   * Branch: `cu4/mergeproof-case-study-schema`
   * Include in PR description:
     ```markdown
     Hypothesis: A clear, documented schema for the MergeProof case-study dataset will prevent silent metric drift and enable reproducible analysis.

     EV: 500 (improves reliability of MergeProof marketing & sales claims, reduces future rework).
     ```

3. Ensure PR passes:
   * `python scripts/verify_claim.py --strict`
   * `python scripts/mergeproof_readiness_check.py`

**Definition of Done (CU4-T1):**
* Schema doc merged into `main`.
* No guardrail failures.
* Schema referenced by CU3 as the contract for their ETL.

---

## 2. CU4-T2 – Coordinate Dataset Implementation (CU3 owns code)

**Hypothesis (H2):**
If CU3 implements an ETL that strictly follows CU4's schema, we can generate a trustworthy dataset without touching CI or monetization logic.

**Actions:**

1. Open an issue (or update existing coordination doc) titled:
   `CU3: Implement MergeProof case study dataset generator (A-iCan_2.0)`

2. Review CU3's PR for the ETL:
   * Check that all required fields are populated.
   * Check that excluded PRs are either:
     * Marked with flags (e.g., `is_docs_only`), or
     * Explicitly documented in the code & PR description.

3. CU4 **must** request at least one adversarial sanity check in PR review.

**Definition of Done (CU4-T2):**
* ETL PR merged.
* Dataset file exists (or can be generated) with at least 30–50 PR entries.
* CU4 is satisfied that filtering/exclusions are explicit and documented.

---

## 3. CU4-T3 – Internal Whitepaper (warts and all)

**Hypothesis (H3):**
A sober internal whitepaper will surface real strengths/weaknesses of MergeProof and prevent later overclaiming in sales collateral.

**Actions:**

1. Create:
   `DevAge/docs/MERGEPROOF_CASE_STUDY_AICAN_INTERNAL.md`

2. Structure:
   * Introduction
   * Methods
   * Metrics
   * Results
   * Limitations
   * Discussion

3. CU4 must reference the exact commands used to generate tables.

**Definition of Done (CU4-T3):**
* Internal whitepaper merged to `main`.
* Tables/metrics reproducible by re-running documented commands.
* No external marketing language in this doc.

---

## 4. CU4-T4 – External Case Study (claims-tight)

**Hypothesis (H4):**
If we distill the internal whitepaper to a few numerically grounded, caveated statements, we can create a credible external case study that passes `verify_claim.py` and improves MergeProof sales.

**Actions:**

1. Create:
   `docs/mergeproof-case-study-aican.md`

2. Run guardrails locally:
   ```bash
   python scripts/verify_claim.py --strict
   python scripts/mergeproof_readiness_check.py
   ```

3. Fix any flagged claims.

4. Request CU1 to link this page from `DevAge/docs/mergeproof.html` under a "Case Studies" section.

**Definition of Done (CU4-T4):**
* Public case-study doc merged.
* `verify_claim.py` and `mergeproof_readiness_check.py` both clean.
* `DevAge/docs/mergeproof.html` references the case study.

---

## 5. CU4-T5 – Monetization Loop Hook

**Hypothesis (H5):**
Using the A-iCan_2.0 case study selectively in outbound will change MergeProof close rates; logging this allows us to treat the case study itself as an experiment.

**Actions:**

1. Coordinate with CU1 to add a flag in monetization logging:
   * When logging an experiment outcome via `scripts/log_outcome.py`, CU1 should add a dimension like:
     * `used_aican_case_study = true/false`

2. Define, in an internal note (appendix to the whitepaper):
   * How to compare close rates:
     * "Leads where A-iCan case study was referenced vs leads where it was not."

3. Ask CU3 to add a slice in `compute_ev_report.py`:
   * Show reply/call/close rates grouped by `used_aican_case_study`.

**Definition of Done (CU4-T5):**
* Monetization pipeline can distinguish deals where the case study was used.
* CU3 EV reports include this slice.
* CU1 can see whether the case study is pulling its weight or is just noise.

---

## 6. Adversarial Checklist for CU4 (What to refuse / push back on)

CU4 must actively resist:

1. **Any request to "round up" numbers**
   * If post-merge failures dropped from 8 to 5, you do not say "almost eliminated regressions."
   * You say "from 8 to 5 over 45 days in this repo."

2. **Any attribution that ignores confounders**
   * Use "during the period when MergeProof was used, we observed…"
   * Not "MergeProof alone caused…"

3. **Any weakening of `verify_claim.py`**
   * If a claim fails, the claim changes—not the verifier.

---

## 7. Summary for you (CG) in one page

You wanted:

* **Validated system & protocol** only (no new fragile infra).
* **Subagents** (CU1–4) doing the execution in parallel.
* **Our own repo as MergeProof case study**, but with adversarial, scientific rigor.

What this order does:

* Uses existing pieces:
  * MergeProof eval scripts,
  * bus writer,
  * Scientific Gate,
  * monetization logs.
* Assigns CU4:
  * Schema design,
  * Dataset correctness,
  * Internal whitepaper,
  * External case study,
  * Monetization hook.
* Keeps CU4 away from:
  * Guardrail code changes,
  * CI pipeline rewrites,
  * Marketing overclaim.

If you drop this file into `bus/` and tell CU4 "execute per CG order," the work is fully specified without you having to manually micromanage each step.

