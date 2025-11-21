# MergeProof – Guided CI Test-Hardening Sprint

**Stage:** Internal alpha / guided pilot service  
**Owner:** [A]iCan DevLab (MergeProof Track)  
**Last updated:** 2025-11-21

---

## 1. What MergeProof *is* (and is not)

MergeProof is a **guided CI test-hardening sprint**, delivered by humans using internal tooling
("MergeProof bot", harnesses, and scientific gate scripts).

It is **not** today:

- A self-serve SaaS,
- A fully autonomous "set-and-forget" CI autopilot,
- A guaranteed revenue optimizer.

Instead, MergeProof is sold as a **time-boxed engagement** where we:

1. Analyze your existing CI + test suite,
2. Stabilize and extend tests using our internal harness and heuristics,
3. Wire **basic telemetry + monetization experiment hooks** where appropriate,
4. Produce a **before/after report** on CI health and test behavior.

---

## 2. Target Customer Profile (for pilots)

**Short-term ideal customer (P0, monetization-first):**

- Small to mid-size engineering team (2–20 engineers),
- Actively maintained GitHub repo with:
  - Existing CI (GitHub Actions, CircleCI, etc.),
  - Some test coverage (even if flaky / sparse),
- Frequent PRs to `main` (at least several per week),
- Pain points:
  - Flaky tests,
  - Slow or noisy CI,
  - Fear of merging due to brittle coverage.

**Exclusions (for now):**

- Orgs demanding "fully autonomous CI autopilot" with strict SLAs.
- Repos with no test suite at all (we're not yet in the business of building a full test stack from scratch).
- Highly regulated environments requiring formal certification (ISO/SOC) from the CI vendor itself.

---

## 3. Engagement Model

### 3.1 Format

- **Mode:** Remote, guided sprint.
- **Duration:** 2–4 weeks per repo (pilot offer).
- **Team:** 1–2 MergeProof operators (human) + internal MergeProof tools.
- **Deliverables are framed as "best effort with explicit metrics," not absolute guarantees.**

### 3.2 Typical Sprint Steps

1. **Intake & Baseline (Day 1–3)**
   - Connect to GitHub repo.
   - Gather baseline metrics:
     - CI pass/fail rate,
     - Test runtime,
     - Flake rate (if data available),
     - PR throughput.
   - Confirm customer's "definition of done" for CI.

2. **Harness & Guardrail Setup (Day 3–7)**
   - Install / configure:
     - Scientific Gate workflow (if appropriate),
     - Basic MergeProof harness scripts,
     - Telemetry hooks (logging to JSONL / CSV).
   - Run dry-runs on selected branches.

3. **Test Hardening & Improvements (Day 7–21)**
   - Identify flaky and high-value tests.
   - Propose and implement changes:
     - Flake reduction (timeouts, retries, isolation),
     - Small new tests around critical paths,
     - Minimal refactors to make tests reliable.
   - Keep changes as small and reversible as possible.

4. **Measurement & Report (Final 3–5 days)**
   - Compare baseline vs post-sprint metrics:
     - CI pass rate,
     - Time-to-green,
     - Flake frequency,
     - Any observed impact on PR throughput.
   - Provide a **MergeProof Sprint Report**:
     - Summary of changes,
     - Before/after metrics,
     - Recommendations.

---

## 4. Pricing & Monetization (Pilot)

> NOTE: All exact numbers are placeholders and must be validated per customer before quoting.

**Suggested pilot framing:**

- **Base fee:** e.g., USD 1,500–3,000 per 2–4 week sprint (fixed scope).
- **Optional success component:**
  - e.g., bonus tied to:
    - Reduction in CI failures / flakes,
    - Reduction in average CI time-to-green,
    - OR, for some customers, improved merge throughput.

We **do not** promise specific revenue uplift figures.  
We **do** position this as:

> "We make your CI less painful, more reliable, and safer to move fast. That indirectly supports your product and revenue – but we'll only claim what we can measure."

---

## 5. Current Readiness & Limitations

### 5.1 Stage

- MergeProof is **dogfood-ready and pilot-ready**, not a fully productized SKU.
- Internally, we treat it as:
  - A **service** delivered by human operators,
  - Powered by internal tools that are still evolving.

### 5.2 What We Can Honestly Claim (Today)

We can safely claim:

- We run **guided CI test-hardening sprints** using internal tools.
- We provide **before/after CI metrics** (as long as CI data is available).
- We operate behind a **Scientific Gate**: no change ships without tests & checks passing.

We **cannot** honestly claim (yet):

- "Fully autonomous CI autopilot."
- "Set-and-forget MergeProof product."
- "Guaranteed performance improvements across all repos."
- "Battle-tested on dozens of external organizations."

---

## 6. Data & Metrics Requirements

To deliver a MergeProof sprint, we require:

- Access to CI logs / history (GitHub Actions / other CI).
- Permission to view and propose changes to:
  - Test code,
  - CI configuration (workflows).
- Agreement that:
  - All changes go through normal PR review,
  - Customer maintains veto power on risky changes.

We strongly prefer repos where we can observe:

- At least 10–20 PRs during or near the sprint window, or
- A reasonably active commit cadence.

---

## 7. Legal / Risk Framing (Pilot)

- Engagement is best framed as **"best-effort technical consulting"** plus internal tooling.
- No uptime, revenue, or incident-free guarantees.
- We commit to:
  - Not merging without CI green (and customer approval),
  - Clearly labeling all our changes,
  - Providing a transparent written report.

---

## 8. Roadmap to SKU (Not Yet Promised to Customers)

Internal only:

- Move from human-run harness to increasingly automated MergeProof bot.
- Validate performance across **N ≥ 10 external repos** before calling this "product-ready."
- Add self-serve onboarding only after we have:
  - Stable Stripe/Billing flows,
  - Repeatable playbooks,
  - Clear reference case studies.

