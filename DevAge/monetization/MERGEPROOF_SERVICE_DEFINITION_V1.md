# MergeProof Pilot Service — Service Definition (V1)

**Status:** INTERNAL ALPHA / PILOT ONLY  
**Last Updated:** 2025-11-22  
**Owner:** [S³ / AiCan Dev Monetization Lead]

---

## 1. What MergeProof Is (For V1)

MergeProof is a **guided CI hardening sprint** delivered as a **pilot service**, not a self-serve SaaS product.

We run a focused, time-boxed engagement on a small number of eligible repositories to:

- Stabilize and harden their test suite around merge paths.
- Add CI telemetry and minimal experiment logging.
- Produce a **before/after report** on CI health and test behavior.

All work is **operated by humans** using internal tools. MergeProof does **not** run autonomously in customer environments without our involvement.

---

## 2. Who It Is For (ICP V1)

We target:

- Small teams (2–20 engineers),
- With an existing CI pipeline (GitHub Actions / CircleCI / similar),
- Who feel pain from:
  - flaky tests,
  - slow or unpredictable time-to-green,
  - fear of regressions at merge.

We explicitly **exclude**:

- Teams without any automated tests.
- Teams who expect a "one-click CI autopilot" with no human involvement.
- Regulated environments that require formal SLAs and security reviews (for now).

---

## 3. Engagement Shape

Each MergeProof pilot is a **time-boxed sprint** (typically 2–4 weeks) with:

1. **Baseline Snapshot**
   - We collect metrics from recent PRs:
     - CI pass rate at merge,
     - Time-to-green (TTG),
     - Flake/retry rate.
   - We review the existing test suite layout and CI config.

2. **Hardening & Instrumentation**
   - We propose and implement targeted changes to:
     - Test configuration (e.g., splitting slow suites, quarantining known flakes).
     - CI settings (e.g., required checks, branch protections, retrials).
   - We add minimal telemetry hooks to log MergeProof-relevant events.

3. **Treatment Window**
   - For a fixed number of PRs or a fixed time window:
     - MergeProof instruments and monitors CI behavior.
     - We adjust safely within agreed limits.

4. **Final Report**
   - We produce a written summary including:
     - Before/after metrics (pass rate, TTG, flake rate).
     - Key CI/test changes made.
     - Recommendations for ongoing maintenance.

---

## 4. Deliverables

Each pilot includes:

- A baseline vs treatment metrics summary (JSON + human-readable report).
- A list of concrete CI/test changes made, with diffs where applicable.
- A short "risk dashboard" describing:
  - Which tests / areas are still fragile.
  - Where we recommend future investment.

We do **not** deliver:

- A fully autonomous MergeProof SaaS instance.
- Guaranteed prevention of all regressions.
- A long-term maintenance contract (unless separately scoped).

---

## 5. Pricing (Pilot V1)

Pricing is **experiment-driven** and may vary by customer segment. Typical structure:

- Fixed fee per pilot (e.g., $X,XXX) for:
  - 1 repo,
  - 2–4 weeks of work,
  - Fixed PR volume range.

Optional:

- Follow-on maintenance retainer (separately scoped).

All pricing experiments must be logged in the **monetization experiment manifest** and pass through the Scientific Gate.

---

## 6. Guardrails & Claims

### 6.1 Guardrails

We only run MergeProof pilots when:

- `scripts/mergeproof_saas_build_cu.py` returns:
  - `pilot_ready() = true`
- The MergeProof kernel tests pass:
  - `python -m pytest tests/mergeproof -q` → exit 0.

If MergeProof is red, we **pause pilot work** until it is fixed.

### 6.2 Claims

**Allowed (examples):**

- "We run a guided CI hardening sprint using our internal MergeProof tools."
- "We aim to reduce regressions and improve CI predictability."
- "In our pilots, we measure before/after CI behavior and share a written report."

**Forbidden (examples):**

- "MergeProof is a fully autonomous CI autopilot."
- "MergeProof guarantees regression-free merges."
- "MergeProof is a generally available SaaS product."

All external copy must be validated via `scripts/verify_claim.py` against `MERGEPROOF_CLAIMS_SPEC.md`.

---

## 7. Roadmap Out of Pilot

MergeProof becomes a **product/SaaS candidate** only when:

1. We have **multiple completed pilots** with documented metrics in:
   - `DevAge/monetization/mergeproof_pilot_results.json` (or `DevAge/mergeproof_evals/*.json`)

2. The MergeProof kernel and health gate are stable and green over time.

3. We define and implement:
   - self-serve onboarding,
   - minimal auth (API keys / GitHub App),
   - basic operational runbooks.

Until then, MergeProof remains a **guided pilot service**.
