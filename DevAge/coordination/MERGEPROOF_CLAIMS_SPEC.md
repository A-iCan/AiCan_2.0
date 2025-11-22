# MergeProof Claims Specification

**Version:** 1.0  
**Last Updated:** 2025-11-22  
**Purpose:** Enforce honest framing of MergeProof in all external materials

## Scope

This spec applies to:
- Website copy
- Email templates
- Sales decks
- Documentation
- Social media posts
- Any public-facing material mentioning MergeProof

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
