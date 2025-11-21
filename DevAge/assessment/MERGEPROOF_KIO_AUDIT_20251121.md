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

No dimension may be assigned a numeric score without a short "Data basis" note.

---

## 2. Data Sources (Must Be Real)

For each dimension, list the **files / systems** used:

- CI logs: `.github/workflows/aican-scientific-gate.yml` runs, GitHub Actions history.
- Monetization logs: `DevAge/monetization/monetization_log_*.csv` (when they exist).
- Pilot reports: `docs/MERGEPROOF_REPORT_*.md` (if any).
- Outbound logs: CRM / spreadsheet / `bus/` logs, if structured.

If a data source does not yet exist, mark as `MISSING`.

---

## 3. Current State (Qualitative)

### 3.1 Infrastructure (infra_nnp – qualitative)

- **Tooling present:**
  - Scientific Gate workflow: ✅ EXISTS (`.github/workflows/aican-scientific-gate.yml`)
  - Test harness scripts: ✅ EXISTS (`scripts/audit_wrapper.py`, `scripts/validate_mergeproof_claims.py`, `scripts/append_science_notebook.py`)
  - Claims verification: ✅ EXISTS (`scripts/verify_claim_mergeproof.py`)
  - Service definition: ✅ EXISTS (`docs/MERGEPROOF_SERVICE_DEFINITION.md`)
- **Gaps:**
  - No end-to-end automated MergeProof onboarding (human-guided required).
  - No standardized pilot report format committed yet.

**Provisional assessment (no numeric score yet):**

> MergeProof infra is in **early alpha**: core scripts exist and are CI-guarded (Scientific Gate Guardrail 11), but delivery is human-operated. Tooling is sufficient for guided pilot engagements.

### 3.2 Execution (execution_nnp – qualitative)

- **External repos served:** 0 (until documented otherwise).
- **Pilot reports committed:** 0 (until `docs/MERGEPROOF_REPORT_*.md` exist).
- **Onboarding/billing in production:** Not yet.

**Provisional assessment:**

> Execution is **pre-pilot**. No external delivery is documented in this repo at this time. Ready for first pilot engagement once outbound copy is claims-hygiene verified.

### 3.3 Claims Hygiene (claims_nnp – qualitative)

- `docs/MERGEPROOF_SERVICE_DEFINITION.md` exists: ✅ YES (created 2025-11-21)
- `docs/P0_CLAIMS_HYGIENE_SUMMARY.md` exists: ✅ YES (created 2025-11-21)
- `scripts/verify_claim_mergeproof.py` exists and is functional: ✅ YES (created 2025-11-21)
- CI enforcement of `verify_claim_mergeproof.py`: ⚠️ PENDING (not yet wired into Scientific Gate)

**Provisional assessment:**

> Claims hygiene for MergeProof is **established** (2025-11-21). Core documents and verification script exist. Next step: wire `verify_claim_mergeproof.py` into Scientific Gate CI workflow (Guardrail 10c).

---

## 4. Numeric Scores (ONLY WHEN BACKED BY DATA)

> At this time (2025-11-21), **no numeric NNP scores are assigned** for MergeProof because the required data sources are incomplete.

When ready (future update):

```text
infra_nnp: <0.0–1.0>   # Data basis: <short note, e.g., CI logs from N runs, scripts list>
execution_nnp: <0.0–1.0>   # Data basis: <N external repos, M pilot reports>
claims_nnp: <0.0–1.0>   # Data basis: <CI enforcement of verify_claim_mergeproof.py, manual review>
```

Any agent filling these in **must**:

* List a data source path,
* Briefly summarize the evidence.

---

## 5. Recommendations (Next Concrete Steps)

1. **✅ COMPLETE (2025-11-21):**
   - ✅ `docs/MERGEPROOF_SERVICE_DEFINITION.md` created
   - ✅ `docs/P0_CLAIMS_HYGIENE_SUMMARY.md` created
   - ✅ `scripts/verify_claim_mergeproof.py` created and functional

2. **PENDING (Next Sprint):**
   - [ ] Wire `verify_claim_mergeproof.py` into CI (Scientific Gate Guardrail 10c)
   - [ ] Run `verify_claim_mergeproof.py` on existing outbound copy
   - [ ] Draft MergeProof sales one-pager (passes `verify_claim_mergeproof.py`)

3. **After first 1–3 MergeProof pilots:**
   - [ ] Add `docs/MERGEPROOF_REPORT_<customer-or-hash>.md` with:
     * Baseline vs post-sprint metrics,
     * Qualitative feedback.
   - [ ] Update `DevAge/monetization/monetization_log_*.csv` with pilot outcomes

4. **Only after step 3:**
   - [ ] Revisit this audit and assign **numeric** NNP scores with data basis.

---

## 6. Guardrail

If any future doc or agent claims:

* "infra_nnp = X.YY" or
* "execution_nnp = X.YY"

without updating this audit with a **data basis**, that claim should be treated as **invalid** until corrected.

---

## 7. Verification Commands

To verify current state:

```bash
# Check service definition exists
test -f docs/MERGEPROOF_SERVICE_DEFINITION.md && echo "✅ Service definition exists"

# Check claims hygiene doc exists
test -f docs/P0_CLAIMS_HYGIENE_SUMMARY.md && echo "✅ Claims hygiene doc exists"

# Test verify_claim_mergeproof.py
python3 scripts/verify_claim_mergeproof.py docs/MERGEPROOF_SERVICE_DEFINITION.md && echo "✅ Claims verification passes"

# Check for forbidden phrases in service definition
python3 scripts/verify_claim_mergeproof.py docs/MERGEPROOF_SERVICE_DEFINITION.md || echo "❌ Claims verification failed"
```

---

**Status:** ✅ **TEMPLATE LOCKED** — Ready for numeric scores once pilot data is collected (2025-11-21)

