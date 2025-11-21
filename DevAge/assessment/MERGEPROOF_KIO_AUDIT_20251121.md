# MergeProof KIO / Readiness Audit – 2025-11-21

**Service:** MergeProof (CI Test-Hardening Sprint)  
**Stage:** Internal alpha / guided pilot  
**Author:** CG (Research & Monetization Lead) – template  
**NOTE:** Numeric scores MUST be backed by concrete data sources.

---

## 1. Dimensions & Definitions

We score each dimension `NNP` (Neural Network Proxy) from 0.0 to 1.0 **only when** we have data:

- `infra_nnp` – Quality & completeness of internal tooling:
  - Harnesses, scripts, CI workflows, logging.
- `execution_nnp` – Real-world delivery:
  - Number of external repos served,
  - Number of pilots completed,
  - Stability of process.
- `claims_nnp` – Claims hygiene:
  - Degree to which public copy matches actual capabilities.

**No dimension may be assigned a numeric score without a short "Data basis" note.**

---

## 2. Data Sources (Must Be Real)

For each dimension, list the **files / systems** used:

- CI logs: `.github/workflows/mergeproof-ci.yml` runs, GitHub Actions history.
- Monetization logs: `DevAge/monetization/monetization_log_*.csv` (when they exist).
- Pilot reports: `docs/MERGEPROOF_REPORT_*.md` (if any).
- Outbound logs: CRM / spreadsheet / `bus/` logs, if structured.

If a data source does not yet exist, mark as `MISSING`.

---

## 3. Current State (Qualitative)

### 3.1 Infrastructure (infra_nnp – qualitative)

- **Tooling present:**
  - MergeProof core package: `mergeproof/` (self-contained, test-backed) ✅
  - JUnit parser: Functional ✅
  - Report generator: Functional ✅
  - CI workflow: `.github/workflows/mergeproof-ci.yml` ✅
  - Claims hygiene: `scripts/verify_claim.py` ✅
- **Gaps:**
  - No end-to-end automated MergeProof onboarding.
  - No standardized harness report format committed yet (beyond basic JUnit → Markdown).

**Provisional assessment:**

> MergeProof infra is in **early alpha**: Core tooling exists in isolated `mergeproof/` package with tests. CI enforcement exists for MergeProof-specific changes. Core tool is ready for manual pilot use.

### 3.2 Execution (execution_nnp – qualitative)

- **External repos served:** 0 (until documented otherwise).
- **Pilot reports committed:** 0 (until `docs/MERGEPROOF_REPORT_*.md` exist).
- **Onboarding/billing in production:** Not yet.

**Provisional assessment:**

> Execution is **pre-pilot**. No external delivery is documented in this repo at this time.

### 3.3 Claims Hygiene (claims_nnp – qualitative)

- `docs/MERGEPROOF_SERVICE_DEFINITION.md` exists: YES/NO (verify after creation).
- `docs/P0_CLAIMS_HYGIENE_SUMMARY.md` exists: YES/NO (verify after creation).
- `scripts/verify_claim.py` exists and is wired into CI: YES (MergeProof CI workflow).

**Provisional assessment:**

> Claims hygiene for MergeProof is being established now. Once service definition and claims hygiene docs exist and pass `verify_claim.py`, this dimension is **complete**.

---

## 4. Numeric Scores (ONLY WHEN BACKED BY DATA)

> At this time (2025-11-21), **no numeric NNP scores are assigned** for MergeProof because the required data sources are incomplete.

When ready (future update):

```text
infra_nnp: <0.0–1.0>  # Data basis: <short note, e.g., CI logs from N runs, tests passing>
execution_nnp: <0.0–1.0>  # Data basis: <N external repos, M pilot reports>
claims_nnp: <0.0–1.0>  # Data basis: <CI enforcement of verify_claim.py, manual review>
```

Any agent filling these in **must**:
* List a data source path,
* Briefly summarize the evidence.

---

## 5. Recommendations (Next Concrete Steps)

1. **Complete service definition:**
   * Create `docs/MERGEPROOF_SERVICE_DEFINITION.md`
   * Ensure it passes `verify_claim.py`

2. **After first 1–3 MergeProof pilots:**
   * Add `docs/MERGEPROOF_REPORT_<customer-or-hash>.md` with:
     * Baseline vs post-sprint metrics,
     * Qualitative feedback.

3. **Only after step 2:**
   * Revisit this audit and assign **numeric** NNP scores.

---

## 6. Guardrail

If any future doc or agent claims:
* "infra_nnp = X.YY" or
* "execution_nnp = X.YY"

without updating this audit with a **data basis**, that claim should be treated as **invalid** until corrected.

---

## 7. What MergeProof Is (Canonical Definition)

**MergeProof is:**
- A **guided CI test-hardening sprint** (pilot service)
- Delivered by humans using internal tools
- Providing before/after CI health reports

**MergeProof is NOT:**
- A fully autonomous CI autopilot
- A self-serve SaaS product
- A "set-and-forget" solution

**Current readiness:** Ready for sale as **guided pilot consulting service**, not as fully autonomous SaaS.

