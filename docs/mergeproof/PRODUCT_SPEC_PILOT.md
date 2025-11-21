# MergeProof Pilot Product Specification

**Version:** 1.0 (Internal Alpha / Pilot Service)  
**Last Updated:** 2025-11-21  
**Owner:** [A]iCan DevLab (MergeProof Track)  
**Status:** INTERNAL ONLY — Not for external distribution

---

## 1. Purpose & Scope

This document defines the **internal product specification** for the MergeProof pilot service. It sets the boundaries, constraints, guarantees, and non-guarantees for the pilot offering.

**Target Audience:** Internal team, delivery operators, sales (for scoping)

---

## 2. Service Definition

### 2.1 What MergeProof Is (Pilot)

MergeProof is a **guided CI test-hardening sprint** delivered as a **pilot service** to external engineering teams. It is:

- A **time-boxed engagement** (2-4 weeks per repo)
- **Human-operated** (delivered by our team using internal tools)
- **Results-oriented** (before/after CI health metrics)
- **Scientific** (enforced by Scientific Gate CI workflow)

### 2.2 What MergeProof Is NOT (Pilot)

MergeProof is **not**:

- A self-serve SaaS product
- A fully autonomous CI autopilot
- A guaranteed revenue optimizer
- A production-ready general availability service
- A "set-and-forget" solution

---

## 3. Pilot Service Scope

### 3.1 In Scope

**Core Deliverables:**
1. **Baseline Analysis**
   - CI pass/fail rate
   - Test runtime metrics
   - Flake rate (if measurable)
   - PR throughput metrics

2. **Test Hardening**
   - Identify and fix flaky tests
   - Add minimal tests for critical paths
   - Improve test isolation and reliability
   - Extend coverage where high-value

3. **CI Guardrails**
   - Install Scientific Gate workflow (if appropriate)
   - Configure basic telemetry hooks
   - Set up basic merge protection

4. **Before/After Report**
   - Summary of changes made
   - Baseline vs post-sprint metrics
   - Recommendations for ongoing improvement

**Technical Capabilities:**
- Analyze GitHub Actions (or other CI) logs
- Propose and implement test fixes via PRs
- Run Lighthouse audits (if web-based repo)
- Validate claims against metrics

### 3.2 Out of Scope (Pilot)

**Not Included:**
- Building test suite from scratch (requires existing tests)
- Complete rewrite of CI pipeline
- Guaranteed performance improvements
- Long-term support or maintenance
- Multi-repo engagements (one repo per sprint)
- Highly regulated environments (ISO/SOC certification)

**Exclusions:**
- Repos with no test suite at all
- Orgs demanding fully autonomous CI autopilot with SLAs
- Formal certification requirements

---

## 4. Constraints & Guarantees

### 4.1 What We Guarantee (Pilot)

**Process Guarantees:**
- All changes go through normal PR review
- Customer maintains veto power on risky changes
- We will not merge without CI green (and customer approval)
- Clear labeling of all our changes
- Transparent written report

**Technical Guarantees:**
- Scientific Gate enforces quality (no regressions)
- Before/after metrics are measured and reported
- Changes are small and reversible

### 4.2 What We Do NOT Guarantee (Pilot)

**Performance Guarantees:**
- ❌ Specific percentage improvement in CI pass rate
- ❌ Specific reduction in test runtime
- ❌ Zero flake rate
- ❌ Guaranteed revenue uplift
- ❌ Zero regressions (we aim for it, but don't guarantee)

**Uptime/SLA Guarantees:**
- ❌ No uptime guarantees (we're not the CI provider)
- ❌ No incident-free guarantees
- ❌ No SLA commitments

**Outcome Guarantees:**
- ❌ "Best effort" improvements, not absolute guarantees
- ❌ Results may vary by repo and team context

---

## 5. Service Model & Pricing

### 5.1 Engagement Format

- **Mode:** Remote, guided sprint
- **Duration:** 2-4 weeks per repo (pilot offer)
- **Team:** 1-2 MergeProof operators (human) + internal tools
- **Deliverables:** Best-effort improvements with explicit metrics

### 5.2 Pricing (Pilot)

**Suggested pilot framing:**
- **Base fee:** USD 1,500–3,000 per 2-4 week sprint (fixed scope)
- **Optional success component:**
  - Bonus tied to measurable improvements (e.g., CI pass rate, flake reduction, time-to-green)
  - OR improved merge throughput

**Pricing Principles:**
- Fixed scope (not hourly)
- Clear deliverables (report + metrics)
- Transparent about limitations

---

## 6. Technical Requirements

### 6.1 Customer Requirements

**Repo Access:**
- GitHub repository (public or private, with appropriate access)
- CI system logs (GitHub Actions, CircleCI, etc.)
- Permission to view and propose changes to:
  - Test code
  - CI configuration (workflows)

**Data Requirements:**
- At least 10-20 PRs during or near the sprint window
- OR reasonably active commit cadence
- Existing test suite (even if flaky/sparse)

### 6.2 Our Internal Requirements

**Technical Readiness (Enforced by `mergeproof_ready_for_sale_check.py`):**
- ✅ Telemetry wired (`bus/events_mergeproof_writer.py`)
- ✅ Harness healthy (`scripts/run_mergeproof_workflow.sh`)
- ✅ Monetization loop present (`scripts/log_outcome.py`, `scripts/measure_monetization_experiments.py`)
- ✅ Claims hygiene enforced (`scripts/verify_claim.py`)
- ✅ Scientific Gate active (`.github/workflows/aican-scientific-gate.yml`)

**Operational Readiness:**
- ✅ Delivery playbook documented
- ✅ Product spec (this document) tracked
- ✅ Readiness checker passing

---

## 7. Success Criteria

### 7.1 Customer Success

**Minimum Success (Pilot):**
- Baseline metrics collected
- At least 1-2 test improvements implemented
- Before/after report delivered
- Customer feedback positive

**Target Success (Pilot):**
- Measurable improvement in CI pass rate (>5%)
- Reduction in flake rate (if applicable)
- Customer satisfaction positive
- Reference case study potential

### 7.2 Internal Success

**Technical Success:**
- Harness runs successfully
- Metrics collected and logged
- No regressions introduced
- Scientific Gate enforces quality

**Operational Success:**
- Delivery playbook followed
- Readiness check passes
- Claims hygiene maintained
- Repeatable process

---

## 8. Limitations & Risks

### 8.1 Known Limitations

**Technical:**
- Harness requires existing test suite
- Lighthouse audits limited to web-based repos
- CI analysis depends on available logs
- Results may vary by repo context

**Operational:**
- Human-operated (not fully automated)
- Limited scalability (1-2 operators)
- Pilot service (not production SKU)

### 8.2 Risk Factors

**Customer Risks:**
- Expectations may exceed pilot capabilities
- Results may not meet specific targets
- Engagement may require more time than estimated

**Operational Risks:**
- Repo access issues
- CI system limitations
- Customer team availability
- Scope creep

**Mitigation:**
- Clear scope definition upfront
- Regular communication with customer
- Scientific Gate prevents regressions
- Transparent reporting

---

## 9. Roadmap to Product (Internal Only)

**Not Promised to Customers:**

**Phase 1: Pilot (Current)**
- Human-operated service
- Limited number of engagements
- Manual delivery process

**Phase 2: Productization (Future)**
- Validate performance across N ≥ 10 external repos
- Standardize playbooks and tooling
- Develop self-serve onboarding (if appropriate)

**Phase 3: SKU (Future)**
- Stable Stripe/Billing flows
- Repeatable playbooks
- Clear reference case studies
- Multi-repo support

**Timeline:** Not committed to customers. Internal roadmap only.

---

## 10. Legal / Risk Framing

**Pilot Engagement Framing:**
- Best-effort technical consulting
- No uptime, revenue, or incident-free guarantees
- Customer maintains control (veto power)
- Transparent written report

**Liability:**
- Limited to engagement fee (no consequential damages)
- Changes go through normal PR review
- Customer maintains veto power

---

## 11. Internal SLAs (Not Customer-Facing)

**Response Times (Internal):**
- Initial response: Within 24 hours
- PR reviews: Within 48 hours
- Report delivery: Within 5 days of sprint completion

**Quality Gates (Internal):**
- All changes must pass Scientific Gate
- All claims must pass claims verification
- All metrics must be measured, not estimated

---

## 12. Version Control

**This Document:**
- Tracked in `docs/mergeproof/PRODUCT_SPEC_PILOT.md`
- Updated when pilot scope changes
- Versioned and committed to git

**Related Documents:**
- Service definition: `docs/MERGEPROOF_SERVICE_DEFINITION.md` (external-facing)
- Delivery playbook: `docs/mergeproof/DELIVERY_PLAYBOOK.md`
- Readiness checker: `scripts/mergeproof_ready_for_sale_check.py`

---

**Internal Use Only** — Do not share with customers without review.

