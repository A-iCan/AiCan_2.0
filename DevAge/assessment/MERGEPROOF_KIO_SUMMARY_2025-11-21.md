# MergeProof KIO Summary – 2025-11-21

**Service:** MergeProof CI Test-Hardening Sprint  
**Stage:** Internal Alpha / Guided Pilot  
**Authority:** CG (Production Lead)

---

## Overall Assessment

- **Production Readiness (Pilot Service):** ✅ **YES**
- **Production Readiness (Self-Serve SaaS):** ❌ **NO**
- **Recommended framing:** **Guided CI Test-Hardening Sprint (Pilot)**

---

## Infra vs Execution

### Infra_NNP: ~0.8

**What's Strong:**
- Scientific Gate workflow (`.github/workflows/aican-scientific-gate.yml`)
- Scientific Pruner (`scripts/scientific_pruner.py`)
- Claims verification (`scripts/verify_claim.py`)
- Monetization loop (sprint + log + measure)
- MergeProof core package (isolated, tested)
- Scientific Method framework (rapid experimentation)

**What's Missing:**
- End-to-end automated onboarding
- Self-serve SaaS infrastructure
- Production billing/contracts

**Interpretation:**
- Infra is strong enough to support **internal use and a small number of guided pilots**.
- Not ready for self-serve SaaS without additional infrastructure.

### Execution_NNP: ~0.1

**What Exists:**
- Internal dogfooding (using MergeProof on own repos)
- Structured monetization experiments (`EXPERIMENTS_MERGEPROOF.yaml`)
- Execution protocol (`bus/CG_EXECUTION_ORDER_CU_20251121.md`)

**What's Missing:**
- < 5 external pilot clients
- Limited documented before/after metrics
- No repeatable onboarding flow for external customers

**Interpretation:**
- External evidence base is still thin – **not enough for "battle-tested SaaS" claims**.
- Ready for **guided pilot service** delivery to a small number of customers.

---

## Guardrails in Effect

1. **Scientific Gate + Scientific Pruner**
   - Enforces code quality and EV thresholds
   - Prevents regressions

2. **Claims verification**
   - `scripts/verify_claim.py` enforces allowed/forbidden phrases
   - CI workflow enforces on PRs

3. **Monetization loop**
   - Sprint planning (`scripts/monetization_sprint.py`)
   - Outcome logging (`scripts/log_outcome.py`)
   - Measurement (`scripts/measure_monetization_experiments.py`)

4. **Readiness checks**
   - `scripts/mergeproof_readiness_check.py` (if exists)
   - Science artifact checks

---

## Go / No-Go

### ✅ Go for:

- **MergeProof CI Test-Hardening Sprint (guided pilot)**
- Outbound to warm prospects with existing CI/test suites
- Pricing: Pilot pricing (fixed fee + optional success bonus)

### ❌ No-go for:

- Public GA SaaS claims
- "CI autopilot" messaging
- Guaranteed revenue claims
- One-click or set-and-forget behavior
- Self-serve onboarding

---

## Two-Lane Strategy

### Lane A: Production Revenue (Now)

**Product:** MergeProof CI Test-Hardening Sprint (Pilot Service)

**Execution:**
- Use existing validated system (`scripts/monetization_sprint.py`, etc.)
- Strict claims hygiene enforcement
- Human-operated delivery
- Focus on highest-EV experiments from `EXPERIMENTS_MERGEPROOF.yaml`

**Constraints:**
- All outbound must pass `verify_claim.py`
- Scientific Gate must pass for all changes
- No regression guarantees

### Lane B: SaaS R&D (DevLab)

**Scope:**
- API surface design (`DevAge/mergeproof_saas/`)
- Harness refactoring (service-like module)
- Onboarding flow sketches
- Self-serve infrastructure (future)

**Constraints:**
- All work under `DevAge/` or `lab/*` branches
- Gated by Scientific Gate (no bypass)
- Conservative claims ("internal SaaS harness", "DevLab prototype")
- Never public "GA SaaS" until evidence supports it

---

## Next Evidence Milestones

Before upgrading MergeProof to "SKU-ready":

1. **≥ 3–5 external pilot clients**
2. **Documented before/after CI metrics per client**
3. **At least one repeatable, codified onboarding flow**
4. **Updated KIO with observed, not hypothetical, metrics**

---

## Data Sources

**Current:**
- Internal tooling: ✅ Strong
- CI workflows: ✅ Validated
- Monetization experiments: ✅ Structured
- External pilots: ⚠️ Thin (need more data)

**Future (when available):**
- Pilot reports: `docs/MERGEPROOF_REPORT_*.md`
- Monetization logs: `DevAge/monetization/monetization_log_*.csv`
- Experiment runs: `DevAge/science/experiment_runs.jsonl`

---

## Guardrail

If any future doc or agent claims:
- "infra_nnp = X.YY" or
- "execution_nnp = X.YY"

without updating this summary with a **data basis**, that claim should be treated as **invalid** until corrected.

---

**Last Updated:** 2025-11-21  
**Related:** `DevAge/serverless/MERGEPROOF_SERVICE_DEFINITION_v2.md`, `DevAge/coordination/MERGEPROOF_CLAIMS_SPEC_v2.yaml`

