# MergeProof Claims Specification (FQS Framework)

**Product:** MergeProof Design System Hardening Audit  
**Version:** 1.0.0  
**Last Updated:** 2025-11-18  
**Status:** Validation Pending

---

## Functional Claims (F)

### F1: Audit Execution
**Claim:** MergeProof identifies performance, accessibility, and privacy issues in design systems and marketing surfaces.

**Measurement:** 
- Runs Lighthouse CI on target repository
- Executes accessibility checks (axe-core, Lighthouse a11y)
- Scans for privacy/consent issues (cookie consent, GDPR headers, third-party trackers)

**Validation:** Presence of audit findings in structured output (JSON).

---

### F2: Fix Generation
**Claim:** MergeProof produces ready-to-merge pull requests with concrete fixes.

**Measurement:**
- PR contains file changes
- Changes target identified issues
- PR passes CI checks (linting, tests)

**Validation:** PR creation success rate, file change count, CI pass rate.

---

### F3: Metrics Delivery
**Claim:** MergeProof captures baseline and post-fix metrics for Lighthouse, accessibility, and privacy.

**Measurement:**
- Baseline metrics captured (Lighthouse scores, WCAG violations, privacy headers)
- Post-fix metrics captured (same measurements on PR branch)
- Delta computed and reported

**Validation:** Metrics exist in audit output, deltas are non-negative for improvements.

---

## Quality Claims (Q)

### Q1: Issue Detection Precision
**Claim:** `precision ≥ 0.85` - At least 85% of reported issues are valid problems worth fixing.

**Definition:**
- Precision = True Positives / (True Positives + False Positives)
- Issue is "valid" if human reviewer confirms it's a real problem
- Issue is "false positive" if it's noise, already fixed, or not actionable

**Threshold:** `precision ≥ 0.85` (15% false positive rate acceptable)

---

### Q2: Metric Improvement Recall
**Claim:** `recall ≥ 0.70` - At least 70% of major issues (P0/P1) identified in gold-standard audits are found by MergeProof.

**Definition:**
- Recall = True Positives / (True Positives + False Negatives)
- "Major issue" = Lighthouse score drop >10 points, WCAG violation, missing privacy header
- Gold-standard = Human expert audit on same codebase

**Threshold:** `recall ≥ 0.70` (acceptable to miss 30% if we find the most critical ones)

---

### Q3: Safety (No Regressions)
**Claim:** `regression_rate ≤ 0.05` - At most 5% of audits introduce regressions (worse metrics post-fix).

**Definition:**
- Regression = Post-fix Lighthouse/a11y/privacy score < baseline score
- Regression rate = Audits with regressions / Total audits

**Threshold:** `regression_rate ≤ 0.05` (5% regression rate maximum)

---

### Q4: Fix Effectiveness
**Claim:** `improvement_rate ≥ 0.80` - At least 80% of audits improve at least one metric category.

**Definition:**
- Improvement = Lighthouse score increase >5 points OR a11y violations reduced OR privacy headers added
- Improvement rate = Audits with improvements / Total audits

**Threshold:** `improvement_rate ≥ 0.80` (80% of audits should show measurable improvement)

---

## Scope Claims (S)

### S1: Supported Repositories
**Scope:** Validated for:
- React/Next.js applications
- Public GitHub repositories
- Repositories with Storybook or marketing site
- Repositories with npm/yarn package.json

**Limitation:** Not validated for:
- Monorepos with complex build systems
- Legacy frameworks (jQuery, AngularJS)
- Private repositories without GitHub App access

---

### S2: Supported Metrics
**Scope:** Validated for:
- Lighthouse Performance score (0-100)
- Lighthouse Accessibility score (0-100)
- WCAG 2.1 Level AA violations (count)
- Privacy headers (presence/absence)
- Cookie consent implementation (present/missing)

**Limitation:** Not validated for:
- SEO scores (monitored but not guaranteed)
- Specific a11y violations (only aggregate counts)
- Third-party script security (only presence, not code review)

---

### S3: Delivery Time
**Scope:** 
- Target: ~3 days for typical scopes (Standard)
- Target: ~24 hours for urgent requests (Rush)

**Current Status:** No historical data - targets are goals, not guarantees.

**Future Validation:** After n≥10 audits, measure:
- Actual delivery time distribution
- On-time completion rate (within target + 1 day buffer)

---

## Validation Dataset Requirements

### Gold-Standard Test Set
- **Minimum:** 10 repositories with known issues
- **Ideal:** 30+ repositories for statistical significance
- **Sources:**
  - Your own public repositories
  - Open-source projects with documented issues
  - Synthetic repositories with seeded issues

### Labelling Requirements
- Human expert audits on each repository
- Marked issues with severity (P0/P1/P2)
- Before/after metrics from manual fixes
- Regression flags (did manual fix introduce issues?)

---

## Claim Verification Integration

These claims will be verified by:
1. `scripts/mergeproof_eval.py` - Runs evaluation harness
2. `scripts/verify_claim.py` - Checks claims against thresholds
3. `.github/workflows/aican-scientific-gate.yml` - Enforces claims in CI

**Status:** Claims defined, validation harness implementation pending.

