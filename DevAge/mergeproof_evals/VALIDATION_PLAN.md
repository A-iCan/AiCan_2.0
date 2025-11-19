# 🔬 MergeProof Validation Plan - Data Collection Sprint

**Objective:** Validate MergeProof's **Delivery Time** and **Improvement Delta** on N ≥ 2 repos  
**Timeline:** 72-hour sprint  
**Goal:** Generate empirical data to support sales claims

---

## 📊 Hypothesis

**H0 (Null):** MergeProof cannot deliver measurable improvements (Lighthouse/a11y/privacy) within 3 days  
**H1 (Alternative):** MergeProof can deliver measurable improvements within 3 days

**Success Criteria:**
- ✅ At least 2 repos audited
- ✅ Measurable improvement in at least 2 categories (Performance/Accessibility/Best Practices/SEO)
- ✅ Actual delivery time ≤ 10 hours per repo (maintains ≥ $150/hr margin)
- ✅ Ready-to-merge PRs generated for high-leverage fixes

---

## 🎯 Test Repos Selection

### Criteria:
1. **Public/Staging URL** (for Lighthouse access)
2. **React/Next.js** (matches target market)
3. **Active repository** (recent commits)
4. **Visible issues** (Lighthouse score < 90 in at least one category)

### Recommended Repos:
1. **MergeProof Landing Page** (self-audit)
   - URL: `https://mergeproof-landing-b2kgttvo6q-uc.a.run.app/`
   - Rationale: Immediate validation, public-facing
   
2. **Open Source Project** (external validation)
   - Search: GitHub "react" "next.js" "storybook" stars:>100
   - Rationale: Real-world validation, credibility

3. **Personal/Test Site** (if available)
   - Rationale: Full control, faster iteration

---

## 📝 Execution Protocol

### Phase 1: Baseline Collection (30 minutes per repo)

```bash
# Run baseline audit
python3 scripts/audit_wrapper.py https://mergeproof-landing-b2kgttvo6q-uc.a.run.app/ \
  --baseline \
  --repo-name mergeproof_landing

# Output files:
# - DevAge/mergeproof_evals/mergeproof_landing_lighthouse_baseline.json
# - DevAge/mergeproof_evals/mergeproof_landing_metrics_baseline.json
# - DevAge/mergeproof_evals/mergeproof_landing_fix_list_baseline.md
```

**Document:**
- Baseline scores (Performance, Accessibility, Best Practices, SEO)
- Core Web Vitals (LCP, CLS, INP)
- Number of opportunities found
- Timestamp

### Phase 2: Manual Audit & Fixes (6 hours max per repo)

**Scope (High-Leverage, Low-Context):**
- ✅ Config fixes (meta tags, robots.txt, sitemap)
- ✅ Simple a11y patches (alt text, ARIA labels, focus states)
- ✅ SEO improvements (meta descriptions, structured data)
- ✅ Performance optimizations (image compression, lazy loading)
- ❌ **OMIT:** Architectural refactoring (LCP fixes requiring layout changes)

**Time Boxing:**
- **Hour 1-2:** Review fix list, prioritize top 10
- **Hour 3-4:** Implement fixes (config, metadata, simple a11y)
- **Hour 5-6:** Generate PR-ready code snippets, test locally

**Deliverables:**
- PR-ready code snippets (copy-paste fixes)
- Before/after screenshots (if applicable)
- Implementation notes

### Phase 3: After Audit (30 minutes per repo)

```bash
# Run after audit (on staging/local with fixes)
python3 scripts/audit_wrapper.py https://mergeproof-landing-b2kgttvo6q-uc.a.run.app/ \
  --after \
  --repo-name mergeproof_landing

# Output files:
# - DevAge/mergeproof_evals/mergeproof_landing_lighthouse_after.json
# - DevAge/mergeproof_evals/mergeproof_landing_metrics_after.json
# - DevAge/mergeproof_evals/mergeproof_landing_fix_list_after.md
```

### Phase 4: Data Analysis & Reporting (1 hour)

**Calculate Deltas:**
- Performance: `after - baseline`
- Accessibility: `after - baseline`
- Best Practices: `after - baseline`
- SEO: `after - baseline`
- Core Web Vitals: `after - baseline`

**Generate Report:**
- Before/after metrics table
- Improvement deltas
- Actual time spent
- ROI calculation ($1,500 / hours = $/hr)

---

## 📋 Validation Log Template

Create: `DevAge/mergeproof_evals/validation_log.json`

```json
{
  "repo_1": {
    "name": "mergeproof_landing",
    "url": "https://mergeproof-landing-b2kgttvo6q-uc.a.run.app/",
    "baseline": {
      "timestamp": "2025-11-18T10:00:00Z",
      "performance": 72.5,
      "accessibility": 85.0,
      "best_practices": 90.0,
      "seo": 88.0,
      "lcp": 2500,
      "cls": 0.15,
      "inp": 150
    },
    "after": {
      "timestamp": "2025-11-18T16:00:00Z",
      "performance": 85.0,
      "accessibility": 95.0,
      "best_practices": 92.0,
      "seo": 95.0,
      "lcp": 1800,
      "cls": 0.05,
      "inp": 120
    },
    "deltas": {
      "performance": 12.5,
      "accessibility": 10.0,
      "best_practices": 2.0,
      "seo": 7.0,
      "lcp": -700,
      "cls": -0.10,
      "inp": -30
    },
    "time_spent_hours": 5.5,
    "fixes_applied": 8,
    "pr_ready_snippets": true
  }
}
```

---

## ✅ Success Criteria

| Metric | Target | Status |
|--------|--------|--------|
| **Repos Audited** | ≥ 2 | ___ / 2 |
| **Improvement in 2+ Categories** | Yes | ___ |
| **Delivery Time** | ≤ 10 hours/repo | ___ hours |
| **PR-Ready Snippets** | Yes | ___ |
| **ROI** | ≥ $150/hr | $___ /hr |

---

## 🚨 Critical Rules

1. **Time Boxing:** Maximum 6 hours per repo for manual fixes
2. **Scope Limitation:** Only high-leverage, low-context fixes
3. **No Speculation:** All claims must be backed by data
4. **Document Everything:** Every fix, every hour, every metric

---

## 📊 Integration with OfferSlotEngine

**Data Flow:**
1. Validation results → `DevAge/mergeproof_evals/validation_log.json`
2. Feed into `EXPERIMENTS_MERGEPROOF.yaml` to calibrate:
   - Expected improvement deltas
   - Actual delivery time (update SLA claims)
   - Conversion rates (if leads from validation repos)

**Example Update:**
```yaml
mergeproof:
  avg_improvement_delta:
    performance: 12.5  # From validation_log.json
    accessibility: 10.0
    best_practices: 2.0
    seo: 7.0
  avg_delivery_time_hours: 5.5  # From validation_log.json
  roi_per_hour: 272.73  # $1,500 / 5.5 hours
```

---

## 🎯 Next Steps After Validation

1. **Update Sales Pitch:** Use real numbers from validation_log.json
2. **Generate Case Study:** Before/after metrics, time saved
3. **Calibrate Pricing:** If delivery time > 10 hours, adjust scope or price
4. **Proceed to High-Volume Outreach:** With confidence in claims

---

**START NOW:** Run baseline audit on first repo.

