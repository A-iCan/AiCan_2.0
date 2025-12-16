# MergeProof Delivery Playbook

**Version:** 1.0  
**Last Updated:** 2025-11-21  
**Purpose:** Step-by-step operational playbook for delivering MergeProof pilot service  
**Status:** INTERNAL USE ONLY

---

## Overview

This playbook provides a clear, repeatable process for delivering MergeProof pilot engagements. Follow these steps in order.

**Duration:** 2-4 weeks per repo  
**Team:** 1-2 MergeProof operators

---

## Phase 1: Intake & Qualification (Day 1-2)

### 1.1 Initial Contact & Discovery

**Objective:** Understand customer needs and qualify fit

**Steps:**
1. Receive inquiry (LinkedIn DM, email, referral)
2. Schedule 15-minute discovery call
3. During call, assess:
   - Repo access (GitHub URL)
   - CI system (GitHub Actions, CircleCI, etc.)
   - Existing test suite (presence, health)
   - Pain points (flaky tests, slow CI, merge anxiety)
   - Team size and activity level
   - Budget/timeline

**Qualification Criteria:**
- ✅ Repo accessible (public or private with access)
- ✅ Existing CI system (GitHub Actions, CircleCI, etc.)
- ✅ Existing test suite (even if flaky)
- ✅ Frequent PRs (several per week minimum)
- ✅ Team size: 2-20 engineers
- ✅ Budget: USD 1,500-3,000 range

**Qualification Questions:**
- "Can you share your GitHub repo URL?"
- "What CI system are you using?"
- "How many tests do you currently have?"
- "What's your biggest CI pain point?"
- "How many PRs do you merge per week?"

**Decision Point:**
- ✅ Qualified → Proceed to Phase 2
- ❌ Not qualified → Politely decline or refer

**Output:** Qualified prospect with repo access

---

## Phase 2: Repo Access & Baseline (Day 2-3)

### 2.1 Repository Access Setup

**Objective:** Gain access to customer repo and CI logs

**Steps:**
1. Request GitHub access (read permissions minimum)
2. If private repo, coordinate access via GitHub org invitation
3. Verify access by:
   - Cloning repo locally (dry-run)
   - Viewing CI logs (GitHub Actions history)
   - Confirming test suite exists

**Access Requirements:**
- Read access to repository
- Read access to CI logs/workflows
- Write access to create branches (for PRs)
- OR: Customer creates PRs from our suggestions

**Documentation:**
- Log repo URL, access method, permissions in CRM/spreadsheet
- Note any access limitations

**Output:** Repo access confirmed

---

### 2.2 Baseline Metrics Collection

**Objective:** Establish baseline CI health metrics

**Steps:**
1. **Analyze CI History:**
   ```bash
   # Use GitHub API or Actions logs
   # Collect last 30-60 days of CI runs
   # Calculate:
   # - Pass rate (%)
   # - Average runtime
   # - Flake rate (if measurable)
   ```

2. **Run Baseline Audit (if web-based repo):**
   ```bash
   # Run MergeProof harness baseline
   ./scripts/run_mergeproof_workflow.sh \
     --url <customer-site-url> \
     --repo-name <customer-repo-name> \
     --experiment-id BASELINE_<customer-name> \
     --time-hours 2.0 \
     --phase baseline
   ```

3. **Collect Test Suite Info:**
   - Number of tests
   - Test framework (pytest, jest, etc.)
   - Test structure and organization
   - Identify flaky tests (if obvious)

4. **Document Baseline:**
   - Save metrics to `DevAge/mergeproof_evals/<customer-repo>/baseline.json`
   - Create baseline report summary

**Baseline Metrics to Collect:**
- CI pass rate (last 30 days)
- Average CI runtime
- Flake rate (if measurable)
- PR throughput (PRs/week)
- Test count and structure
- Critical pain points

**Output:** Baseline metrics documented

---

### 2.3 Confirm "Definition of Done"

**Objective:** Align on success criteria with customer

**Steps:**
1. Review baseline metrics with customer
2. Discuss pain points and priorities
3. Define success criteria:
   - "Reduce CI failures by X%"
   - "Reduce flake rate to Y%"
   - "Reduce average CI time by Z minutes"
   - "Improve PR merge confidence"

**Documentation:**
- Save "definition of done" in customer notes
- Set expectations (best-effort, not guarantees)

**Output:** Clear success criteria agreed

---

## Phase 3: Test Hardening & Improvements (Day 3-21)

### 3.1 Identify High-Value Targets

**Objective:** Prioritize test improvements for maximum impact

**Steps:**
1. **Analyze Test Suite:**
   - Identify most flaky tests (via CI history)
   - Identify critical paths (user-facing features)
   - Identify slow tests (bottlenecks)
   - Identify test gaps (critical features without tests)

2. **Prioritize:**
   - High flake rate + high value = Priority 1
   - Critical paths without tests = Priority 2
   - Slow tests = Priority 3
   - Low-value flaky tests = Priority 4

**Tooling:**
- CI log analysis
- Test runtime analysis
- Code coverage analysis (if available)

**Output:** Prioritized list of test improvements

---

### 3.2 Implement Test Fixes

**Objective:** Fix flaky tests and add minimal high-value tests

**Steps:**
1. **Create Feature Branch:**
   ```bash
   git checkout -b mergeproof/improve-tests-$(date +%Y%m%d)
   ```

2. **Fix Flaky Tests (Priority 1):**
   - Add timeouts where missing
   - Add retries for transient failures
   - Improve test isolation (mocks, fixtures)
   - Fix race conditions
   - Fix async timing issues

3. **Add Critical Path Tests (Priority 2):**
   - Add minimal tests for user-facing features
   - Focus on high-value, high-risk paths
   - Keep tests small and focused

4. **Optimize Slow Tests (Priority 3):**
   - Parallelize where possible
   - Reduce setup/teardown overhead
   - Optimize test data setup

5. **For Each Change:**
   - Keep changes small and reversible
   - Write clear commit messages
   - Ensure changes pass local tests
   - Create PR with clear description

**Change Principles:**
- Small, focused changes (one issue per PR)
- Reversible (easy to rollback)
- Well-documented (clear commit messages)
- Tested locally before PR

**Output:** PRs created with test improvements

---

### 3.3 Install Basic Guardrails (Optional)

**Objective:** Add Scientific Gate workflow if appropriate

**Steps:**
1. **Assess Customer Readiness:**
   - Do they want automated gates?
   - Is their workflow compatible?
   - Do they have capacity to review?

2. **If Appropriate, Install:**
   - Copy `.github/workflows/aican-scientific-gate.yml` (adapted)
   - Configure basic checks (test suite, linting)
   - Run dry-run on test branch
   - Document configuration

**Note:** Only install if customer requests it. Not required for pilot.

**Output:** Guardrails installed (if requested)

---

### 3.4 Wire Basic Telemetry (Optional)

**Objective:** Add telemetry hooks if appropriate

**Steps:**
1. **Assess Need:**
   - Do they want telemetry?
   - Is it appropriate for their repo?
   - Any privacy/security concerns?

2. **If Appropriate:**
   - Wire basic event logging
   - Configure `bus/events_mergeproof_writer.py` (adapted)
   - Test telemetry hooks
   - Document configuration

**Note:** Only install if customer requests it. Not required for pilot.

**Output:** Telemetry wired (if requested)

---

## Phase 4: Measurement & Reporting (Day 21-28)

### 4.1 Run After Audit

**Objective:** Measure post-sprint metrics

**Steps:**
1. **Wait for CI to Stabilize:**
   - Let PRs merge and settle
   - Wait 3-5 days for metrics to stabilize

2. **Run After Audit (if web-based repo):**
   ```bash
   ./scripts/run_mergeproof_workflow.sh \
     --url <customer-site-url> \
     --repo-name <customer-repo-name> \
     --experiment-id AFTER_<customer-name> \
     --time-hours 2.0 \
     --phase after \
     --baseline-json DevAge/mergeproof_evals/<customer-repo>/baseline.json
   ```

3. **Collect Post-Sprint Metrics:**
   - CI pass rate (last 7 days)
   - Average CI runtime (last 7 days)
   - Flake rate (last 7 days)
   - PR throughput (last 7 days)
   - Compare to baseline

**Output:** After metrics collected

---

### 4.2 Generate MergeProof Sprint Report

**Objective:** Create before/after report for customer

**Template Structure:**

```markdown
# MergeProof Sprint Report — [Customer Name]

**Sprint Date:** [Start] - [End]
**Repository:** [Repo URL]
**Duration:** [X] weeks

## Executive Summary
- Brief overview of engagement
- Key findings
- Main improvements

## Baseline Metrics (Pre-Sprint)
- CI pass rate: X%
- Average CI runtime: Y minutes
- Flake rate: Z%
- PR throughput: N PRs/week

## Changes Implemented
- List of PRs merged
- Summary of test fixes
- Summary of new tests
- Guardrails installed (if any)

## After Metrics (Post-Sprint)
- CI pass rate: X% (delta: +Y%)
- Average CI runtime: Y minutes (delta: -Z minutes)
- Flake rate: Z% (delta: -W%)
- PR throughput: N PRs/week (delta: +M)

## Improvements
- Measurable improvements
- Qualitative improvements
- Customer feedback

## Recommendations
- Ongoing improvements
- Next steps
- Best practices
```

**Report Generation:**
1. Use report template
2. Fill in baseline metrics
3. Fill in after metrics
4. Calculate deltas
5. List changes made
6. Add recommendations
7. Review for accuracy
8. Send to customer

**Output:** MergeProof Sprint Report delivered

---

## Phase 5: Post-Sale Follow-up (Day 28+)

### 5.1 Customer Feedback

**Objective:** Gather feedback and reference potential

**Steps:**
1. Send follow-up email (7 days after report)
2. Ask for feedback:
   - "How was the engagement?"
   - "Did we meet your expectations?"
   - "What could we improve?"
   - "Would you recommend us?"

3. Request reference/case study (if appropriate):
   - "Can we use this as a reference case?"
   - "Would you be open to a case study?"

**Output:** Customer feedback collected

---

### 5.2 Internal Debrief

**Objective:** Learn from engagement

**Steps:**
1. **Log Outcome:**
   ```bash
   python3 scripts/log_outcome.py \
     --id LINKEDIN_DMS_WARM \
     --contacted 1 \
     --responded 1 \
     --calls 1 \
     --deals 1 \
     --revenue 1500 \
     --time 20.0 \
     --notes "Customer: [Name], Repo: [URL], Feedback: [Summary]"
   ```

2. **Update Delivery Playbook:**
   - Note any process improvements
   - Update based on learnings

3. **Archive Artifacts:**
   - Save baseline/after metrics
   - Save report
   - Save customer feedback

**Output:** Engagement logged and archived

---

## Quality Gates

### Before Starting Engagement

**Checklist:**
- ✅ Readiness check passes (`scripts/mergeproof_ready_for_sale_check.py`)
- ✅ Telemetry wired (if applicable)
- ✅ Harness healthy
- ✅ Monetization loop present
- ✅ Claims hygiene enforced

### During Engagement

**Quality Checks:**
- ✅ All changes pass Scientific Gate
- ✅ All claims pass verification
- ✅ All metrics measured (not estimated)
- ✅ Regular communication with customer

### After Engagement

**Quality Checks:**
- ✅ Report delivered
- ✅ Metrics documented
- ✅ Outcome logged
- ✅ Feedback collected

---

## Troubleshooting

### Common Issues

**Issue: Repo Access Denied**
- Solution: Coordinate access via customer
- Escalation: Request customer support

**Issue: CI Logs Unavailable**
- Solution: Use customer-provided data
- Alternative: Manual analysis

**Issue: Tests Too Brittle**
- Solution: Focus on most critical tests only
- Set expectations: Some tests may be too risky to touch

**Issue: Scope Creep**
- Solution: Refer back to definition of done
- Escalation: Discuss with customer

---

## Success Metrics

### Customer Success

- ✅ Baseline metrics collected
- ✅ At least 1-2 improvements implemented
- ✅ Report delivered
- ✅ Customer satisfaction positive

### Internal Success

- ✅ Playbook followed
- ✅ Readiness check passes
- ✅ Quality gates met
- ✅ Outcome logged

---

## Version Control

**This Playbook:**
- Tracked in `docs/mergeproof/DELIVERY_PLAYBOOK.md`
- Updated based on learnings
- Versioned and committed to git

**Related Documents:**
- Product spec: `docs/mergeproof/PRODUCT_SPEC_PILOT.md`
- Service definition: `docs/MERGEPROOF_SERVICE_DEFINITION.md`
- Readiness checker: `scripts/mergeproof_ready_for_sale_check.py`

---

**Internal Use Only** — Do not share with customers without review.

