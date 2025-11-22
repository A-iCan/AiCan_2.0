# MergeProof CI Test-Hardening Sprint (Pilot Service) – v2

## Status

- **Stage:** Internal Alpha / Guided Pilot
- **Delivery:** Human-operated sprint using the MergeProof stack
- **NOT** a self-serve SaaS. **NOT** a "CI autopilot."

---

## Who It's For

- Teams with:
  - An existing CI pipeline (GitHub Actions preferred)
  - A non-trivial test suite that is flaky, slow, or unreliable
  - At least 1 engineer who can work with us during the sprint

---

## What We Deliver

### 1. CI & Test Suite Assessment

- **Baseline metrics:**
  - Test pass rate
  - Flakiness indicators
  - Average CI duration
  - Simple risk map of test files / modules

### 2. MergeProof Harness & Guardrails

- Wire in the **Scientific Gate** to your repo (in a feature branch / PR):
  - `aican-scientific-gate` workflow
  - `scientific_pruner.py` wiring (optional, based on repo policy)
- Add minimal telemetry hooks consistent with your policies

### 3. Test-Hardening Interventions

- Identify and propose:
  - Top flaky tests to quarantine or fix
  - Top slow tests to refactor / split
  - Simple changes that improve CI determinism

### 4. Before/After Report

- **Concrete metrics:**
  - Before vs after CI failure rate
  - Before vs after average CI duration (if measurable)
- Clear recommendations for next steps

---

## What We Do *Not* Promise

- ❌ No guarantee of specific revenue uplift
- ❌ No promise of "fully automatic CI autopilot"
- ❌ No generalized SaaS availability
- ❌ No set-and-forget behavior

---

## Engagement Shape

- **Duration:** 2–4 weeks
- **Delivery mode:**
  - Kickoff call
  - Deep-dive into CI / tests
  - Iterative changes via PRs, never direct pushes
- **Pricing:**
  - Pilot pricing (e.g. fixed fee + optional success bonus) – see monetization experiment configs

---

## Dependencies

- Repo hosted on GitHub
- CI on GitHub Actions (or willing to let us add it)
- Single primary contact with decision authority

---

## Current Readiness

- **Infra:** Strong enough for internal use and small number of guided pilots
- **Execution:** Early stage – not enough external evidence for "battle-tested SaaS" claims
- **Recommended framing:** Guided CI Test-Hardening Sprint (Pilot)

---

**Last Updated:** 2025-11-21  
**Authority:** CG (Production Lead)  
**Related:** `DevAge/assessment/MERGEPROOF_KIO_SUMMARY_2025-11-21.md`, `DevAge/coordination/MERGEPROOF_CLAIMS_SPEC_v2.yaml`

