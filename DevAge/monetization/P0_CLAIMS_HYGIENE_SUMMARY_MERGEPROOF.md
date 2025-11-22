# P0 Claims Hygiene Summary – MergeProof

**Purpose:** Prevent over-claiming in outbound copy, especially for early-stage services like MergeProof.

---

## Canonical Positioning

- MergeProof is a **guided CI test-hardening sprint (pilot service)**.
- It is **not** a self-serve SaaS and **not** a "CI autopilot."
- All public copy **must** align with `MERGEPROOF_SERVICE_DEFINITION_v2.md`.

---

## Allowed Claim Types (Examples)

- "We run a time-boxed MergeProof CI Test-Hardening Sprint to stabilize your tests."
- "We install the Scientific Gate as a guardrail on your CI."
- "We deliver a before/after CI health report and recommendations."
- "MergeProof is delivered by humans using the MergeProof stack."
- "This is a guided pilot service, not a self-serve SaaS."

---

## Forbidden Claim Types (Examples)

**Any language implying:**
- Fully autonomous CI
- General availability SaaS
- Guaranteed revenue uplift
- One-click or set-and-forget behavior
- Production-ready self-serve product

**Specific forbidden phrases:**
- "fully automated CI autopilot"
- "self-serve MergeProof SaaS"
- "guaranteed revenue uplift"
- "production-ready SaaS"
- "one-click MergeProof"
- "set-and-forget MergeProof"

---

## Operational Rule

**Before sending any outreach/messaging that mentions "MergeProof," run:**

```bash
python3 scripts/verify_claim.py --strict <files>
```

If the script flags a violation, the copy **must be revised** before sending.

---

## Enforcement

- `scripts/verify_claim.py` checks against `MERGEPROOF_CLAIMS_SPEC_v2.yaml`
- Scientific Gate workflow enforces claims hygiene on PRs
- Manual review required for any new claim types

---

## Ownership

- **Maintainer:** CG (Production Lead)
- **Changes to this file require:**
  - A PR with:
    - `Hypothesis:` why the new claim type is safe/needed
    - Evidence from experiments or pilots

---

**Last Updated:** 2025-11-21  
**Related:** `DevAge/serverless/MERGEPROOF_SERVICE_DEFINITION_v2.md`, `DevAge/coordination/MERGEPROOF_CLAIMS_SPEC_v2.yaml`

