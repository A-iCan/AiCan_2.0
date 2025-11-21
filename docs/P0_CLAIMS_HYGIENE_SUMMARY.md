# P0 Claims Hygiene Summary

**Purpose:** Prevent over-claiming in outbound copy, especially for early-stage services like MergeProof.

---

## 1. Global Principles

1. **No claim without evidence.**
   - If we cannot point to data, logs, or a documented case study, we treat it as a *hypothesis*, not a guarantee.

2. **Stage-accurate language.**
   - Alpha / pilot services are not called "fully productized" or "general availability" unless we have:
     - Repeatable delivery
     - Multiple external case studies
     - Stable onboarding & billing

3. **Numeric claims need a source.**
   - Any percentage or dollar figure used in marketing must:
     - Be backed by a specific dataset
     - Be reproducible by another team member

---

## 2. MergeProof-Specific Rules (P0)

### Allowed Phrases (examples)

- "MergeProof is a **guided CI test-hardening sprint**."
- "MergeProof is currently offered as an **internal alpha / pilot service**."
- "MergeProof is operated by our team using internal tools (harnesses, bots, and scientific CI gates)."
- "We provide a **before/after CI health report**, where CI data is available."

### Forbidden Phrases (until explicitly upgraded)

- "Fully autonomous CI autopilot."
- "Set-and-forget MergeProof product."
- "One-click CI autopilot."
- "Production-ready MergeProof SaaS."
- "MergeProof is a self-serve SaaS product."
- "Guaranteed CI improvement."
- "Guaranteed revenue uplift."

Any public copy must pass:

```bash
python scripts/verify_claim.py <files>
```

---

## 3. Enforcement

- `scripts/verify_claim.py` is the first enforcement layer:
  - It checks for forbidden phrases and exits non-zero on violation.
- CI (MergeProof CI workflow) **must** run `verify_claim.py` for:
  - `docs/MERGEPROOF_SERVICE_DEFINITION.md`
  - `docs/P0_CLAIMS_HYGIENE_SUMMARY.md`
  - Any other MergeProof marketing docs.

No PR that introduces forbidden phrases into tracked files should pass CI.
