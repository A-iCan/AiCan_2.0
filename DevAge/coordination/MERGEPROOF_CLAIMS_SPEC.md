# MergeProof Claims Specification (V1)

**Status:** ACTIVE — PILOT-ONLY  
**Owner:** Monetization & Scientific Gate  
**Last Updated:** 2025-11-22

## 1. Scope

This spec governs **all mentions of "MergeProof"** in:

- Website copy and landing pages
- Decks, PDFs, and one-pagers
- Outbound messages (email, LinkedIn, DMs)
- Internal docs that may be reused externally

The goal is to:

- Prevent **over-claiming** (e.g., "full SaaS", "guaranteed regression-free")
- Keep all MergeProof messaging aligned with **actual implementation and evidence**
- Make claims hygiene **machine-checkable** via `scripts/verify_mergeproof_claims.py`

---

## 2. Current Truth (V1)

As of this version:

- MergeProof is **not** a generally-available, self-serve SaaS product.
- MergeProof is an **internal CI hardening framework** being developed and tested.
- At best, we can offer **guided pilot services** using internal MergeProof tooling on a small number of repos.
- There are **no public, large-n case studies** proving statistically significant uplift.

All claims must be compatible with these facts.

---

## 3. Allowed Framing (Examples)

These are **allowed** patterns, assuming they are literally true for the specific engagement:

- "MergeProof is an **internal CI hardening framework** under active development."
- "We run a **guided CI hardening sprint** using our internal MergeProof tools."
- "MergeProof is currently available as a **limited pilot service** for selected teams."
- "During a pilot, we:
  - instrument CI,
  - harden tests,
  - and produce a **before/after report** on CI behavior."

We may talk about **goals** as long as they are clearly aspirational, e.g.:

- "MergeProof aims to make merges safer by tightening tests and surfacing risk on PRs."
- "Our goal is to reduce regressions and improve CI predictability for teams in the pilot."

---

## 4. Forbidden Framing (Hard-Block)

The following claims are **forbidden** in all external-facing content (and will be blocked by tooling):

1. **Productization / GA overreach**

   - "MergeProof is a **production-ready SaaS product**."
   - "MergeProof is a **fully self-serve CI tool** available to anyone."
   - "One-click CI autopilot" / "Plug-and-play MergeProof SaaS."

2. **Guarantees and absolutes**

   - "MergeProof **guarantees** no regressions."
   - "MergeProof makes your CI **100% reliable**."
   - "MergeProof ensures you will **never ship a bug** via CI."

3. **Evidence inflation**

   - "MergeProof has been proven across **dozens/hundreds of teams**" (without committed case study data).
   - "MergeProof consistently delivers **X% improvement**" (without a specific, referenced evaluation artifact).
   - Any numeric claim without a corresponding JSON / MD artifact under `DevAge/mergeproof_evals/`.

4. **Security / compliance overreach**

   - "MergeProof is **SOC 2 / ISO certified**" (until actually certified).
   - "MergeProof is fully compliant with **all major regulations**."

---

## 5. Conditional Claims (Require Evidence Artifact)

The following are **conditionally allowed** only when a specific pilot evaluation exists in the repo:

- "In one pilot, MergeProof helped:
  - reduce CI time-to-green by **X%**, or
  - increase pass rate at merge by **Y percentage points**."

Conditions:

1. There must be a corresponding file:
   - `DevAge/mergeproof_evals/<pilot_id>_summary.json` or `.md`

2. The claim must:
   - reference that pilot explicitly (even if customer is anonymized),
   - not generalize beyond that pilot ("in one pilot", not "for all teams").

---

## 6. Implementation Hooks

This spec is enforced by:

- `scripts/verify_mergeproof_claims.py`
  - Scans files for MergeProof-related claims.
  - Flags forbidden phrases and missing evidence references.
- Scientific Gate / CI (once GitHub Actions is re-enabled)
  - Runs the verifier on:
    - website content,
    - marketing decks (text exports),
    - outbound templates.

Any violation is treated as a **P0 failure** for MergeProof-related changes.

---

## 7. Change Management

- All edits to this spec must be reviewed by:
  - Monetization lead, **and**
  - Scientific Gate owner.
- Each spec version must:
  - document newly allowed claims and the **evidence** justifying them.
- When we have enough pilots + infra to move from **"pilot service" → "SaaS product"**,
  - This spec must be updated *first*,
  - Then the verifier and website copy can be upgraded accordingly.

## Allowed Claims

These phrases are **permitted** in MergeProof marketing and documentation:

### Pilot Service Framing
- "guided CI hardening sprint"
- "pilot service"
- "limited pilot — invite only"
- "time-boxed engagement"
- "guided service, not SaaS"
- "operated by humans"

### Value Proposition
- "aim to reduce regressions"
- "improve CI predictability"
- "harden test suite"
- "measure before/after CI behavior"
- "targeted CI/test changes"

### Honest Status
- "under active development"
- "internal tools"
- "experimental"
- "limited availability"

### Metrics (with caveats)
- "In our pilots, we observed..."
- "Specific to this team and pipeline"
- "Results may not generalize"

## Forbidden Claims

These phrases are **strictly forbidden**:

### Over-Promising Autonomy
- "fully autonomous CI autopilot"
- "self-serve CI SaaS"
- "one-click CI autopilot"
- "set-and-forget CI"
- "automated CI bot"
- "CI runs itself"

### Guarantees
- "guaranteed regression-free merges"
- "guaranteed X% improvement"
- "eliminates all test flakiness"
- "100% CI stability"

### Product Maturity
- "production-ready SaaS"
- "generally available product"
- "self-serve signup available"
- "ready for enterprise"

### Universal Claims
- "works for all teams"
- "universal solution"
- "tested across hundreds of repos"
- "proven at scale" (unless evidence exists)

## Required Anchors

Any material mentioning MergeProof **must** include at least one of these anchor phrases to ensure honest framing:

- "pilot"
- "guided service"
- "test-hardening sprint"
- "limited availability"

## Validation

All external copy must be validated via:

```bash
python3 scripts/verify_claim.py --file <path-to-file>
```

Or integrated into CI/pre-commit hooks.

## Enforcement

**Error (blocks publication):**
- Forbidden phrases found
- Missing required anchor phrases

**Warning (review required):**
- Overly optimistic language
- Missing caveats on metrics

## Examples

### ✅ Allowed (from website copy)
> "MergeProof is a **guided CI hardening sprint** for teams who want safer merges. We run a **time-boxed pilot** on your real repository."

### ❌ Forbidden (over-claiming)
> "MergeProof is a **fully autonomous CI autopilot** that **guarantees regression-free merges**."

### ✅ Allowed (with caveats)
> "In our pilots, we observed X% improvement in pass rate. Results are specific to this team and may not generalize."

### ❌ Forbidden (universal claim)
> "MergeProof improves CI stability by X% for all teams."

## Updates

This spec must be updated when:
- MergeProof evolves from pilot to product
- New claims are validated with evidence
- Forbidden phrases become allowed (and vice versa)

All updates require explicit approval and must be reflected in `scripts/verify_claim.py`.
