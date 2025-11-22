# MergeProof CI Test-Hardening Sprint – Service Definition (V1)

**Status:** Sellable pilot service  
**Owner:** [A]iCan Dev / MergeProof team  
**Last updated:** 2025-11-21

---

## 1. What MergeProof V1 *is*

MergeProof V1 is a **guided CI test-hardening sprint**, operated by humans using our internal
MergeProof tooling:

- Scientific Gate CI workflow
- Scientific Pruner
- Monetization experiment engine
- MergeProof telemetry + reporting scripts

It is **not** a self-serve, one-click CI SaaS. All work is performed in collaboration with the
client team.

---

## 2. Customer profile (P0)

We only accept repos that meet:

- Actively maintained GitHub repo with:
  - At least one CI workflow already running (GitHub Actions, Circle, etc.)
  - A test suite that *sometimes* fails (flakes, slow tests, flaky integration tests)
- Team size: 2–20 engineers
- Willing to grant:
  - Read access to repo + CI
  - PR-based write access (no force-pushes, no direct pushes to main)

---

## 3. Deliverables (what the customer gets)

By the end of the sprint (typically 2–4 weeks), the customer receives:

1. **CI Health Baseline Report**
   - Current pass rate
   - Flake distribution
   - Slowest tests / suites
   - Historical failure patterns (where data exists)

2. **MergeProof CI Hardening Plan**
   - List of high-value test fixes and refactors
   - Prioritized by expected CI stability impact
   - Marked with "Easy / Medium / Hard" tags

3. **Implemented CI Improvements (Guaranteed Scope)**
   - 3–7 targeted test/CI improvements delivered via PRs
   - Each change:
     - Is fully reversible
     - Includes clear description and links to telemetry

4. **After-Action Report**
   - Before vs After comparison:
     - CI pass rate
     - Flake rate
     - Mean + P95 CI duration (where observable)
   - Recommendations for follow-up work (inside or outside MergeProof)

---

## 4. Engagement model

- **Duration:** 2–4 weeks
- **Pricing (pilot):**
  - Fixed fee (e.g. $1,500–$3,000) per repo for the sprint
  - Optional follow-on maintenance retainer (TBD based on P0 experiments)
- **Execution:**
  - Work is performed as:
    - A series of PRs to the customer repo
    - Status updates via GitHub issues and/or Slack/Discord

---

## 5. Safety and guarantees

We explicitly **do not** promise:

- Fully autonomous CI bot
- Guaranteed % improvement in velocity or revenue
- "Set-and-forget" configuration

We **do** guarantee:

- All changes go through PRs, never direct pushes to `main`
- All changes are covered by:
  - Scientific Gate CI workflow
  - Our internal checklists for CI safety
- If a change causes regressions:
  - We will revert and restore prior behavior at no cost to the client

---

## 6. Claims boundaries (for marketing & sales)

**Allowed (examples):**

- "MergeProof is a guided CI test-hardening sprint operated by our team."
- "We use our internal MergeProof stack to stabilize your CI and improve test reliability."
- "We deliver a before/after CI health report with concrete improvements."

**Forbidden (examples):**

- "MergeProof is a fully autonomous, self-serve CI autopilot."
- "Just turn it on and your CI maintains itself."
- "Guaranteed 3× engineering velocity."

All outbound copy **must** be validated via `scripts/verify_claim.py` before use.

