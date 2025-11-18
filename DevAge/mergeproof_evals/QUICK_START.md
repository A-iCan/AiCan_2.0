# 🚀 MergeProof Validation - Quick Start Guide

**Goal:** Run first baseline audit in < 5 minutes

---

## Prerequisites

### 1. Install Lighthouse CLI

```bash
npm install -g lighthouse
```

**Verify:**
```bash
lighthouse --version
```

### 2. Python Dependencies

```bash
# Should already be installed, but verify:
python3 --version
```

---

## Step 1: Run Baseline Audit (30 minutes)

### Option A: MergeProof Landing Page (Self-Audit)

```bash
cd /Users/nguythe/AiCan_2.0

python3 scripts/audit_wrapper.py \
  https://mergeproof-landing-b2kgttvo6q-uc.a.run.app/ \
  --baseline \
  --repo-name mergeproof_landing
```

**Expected Output:**
```
🔍 Running Lighthouse audit on https://mergeproof-landing-b2kgttvo6q-uc.a.run.app/...
✅ Audit complete!
   Lighthouse JSON: DevAge/mergeproof_evals/mergeproof_landing_lighthouse_baseline.json
   Metrics JSON: DevAge/mergeproof_evals/mergeproof_landing_metrics_baseline.json
   Fix List: DevAge/mergeproof_evals/mergeproof_landing_fix_list_baseline.md

📊 Baseline Metrics:
   Performance: 72.5/100
   Accessibility: 85.0/100
   Best Practices: 90.0/100
   SEO: 88.0/100

🎯 Found 15 fixable opportunities
```

### Option B: External Repo (Open Source)

Find a React/Next.js repo with a public staging URL, then:

```bash
python3 scripts/audit_wrapper.py \
  https://example-staging-url.com/ \
  --baseline \
  --repo-name example_repo
```

---

## Step 2: Review Fix List

```bash
cat DevAge/mergeproof_evals/mergeproof_landing_fix_list_baseline.md
```

**Focus on:**
- Top 10 prioritized fixes
- High-impact, low-effort opportunities
- Config/metadata fixes (not architectural)

---

## Step 3: Apply Fixes (6 hours max)

**Time Boxing:**
- **Hour 1-2:** Review fix list, prioritize top 10
- **Hour 3-4:** Implement fixes (config, metadata, simple a11y)
- **Hour 5-6:** Generate PR-ready code snippets, test locally

**Scope:**
- ✅ Config fixes (meta tags, robots.txt, sitemap)
- ✅ Simple a11y patches (alt text, ARIA labels, focus states)
- ✅ SEO improvements (meta descriptions, structured data)
- ✅ Performance optimizations (image compression, lazy loading)
- ❌ **OMIT:** Architectural refactoring (LCP fixes requiring layout changes)

---

## Step 4: Run After Audit (30 minutes)

```bash
python3 scripts/audit_wrapper.py \
  https://mergeproof-landing-b2kgttvo6q-uc.a.run.app/ \
  --after \
  --repo-name mergeproof_landing
```

**Expected Output:**
```
🔍 Running Lighthouse audit on https://mergeproof-landing-b2kgttvo6q-uc.a.run.app/...
✅ Audit complete!
   Lighthouse JSON: DevAge/mergeproof_evals/mergeproof_landing_lighthouse_after.json
   Metrics JSON: DevAge/mergeproof_evals/mergeproof_landing_metrics_after.json
   Fix List: DevAge/mergeproof_evals/mergeproof_landing_fix_list_after.md

📊 After Metrics:
   Performance: 85.0/100 (+12.5)
   Accessibility: 95.0/100 (+10.0)
   Best Practices: 92.0/100 (+2.0)
   SEO: 95.0/100 (+7.0)
```

---

## Step 5: Update Validation Log

Create/edit: `DevAge/mergeproof_evals/validation_log.json`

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

## Step 6: Generate Sales Metrics

```bash
python3 scripts/validate_mergeproof_claims.py
```

**Expected Output:**
```
🔍 MergeProof Claims Validator
==================================================

# MergeProof Validation Results - Sales Metrics

## Aggregate Metrics (N=1 repos)

### Average Improvement Deltas

- **Performance:** +12.5 points
- **Accessibility:** +10.0 points
- **Best Practices:** +2.0 points
- **SEO:** +7.0 points

### Delivery Metrics

- **Average Delivery Time:** 5.5 hours
- **ROI per Hour:** $272.73/hour
- **3-Day SLA Feasible:** ✅ YES

✅ Report saved to: DevAge/mergeproof_evals/sales_metrics_report.md
```

---

## Step 7: Repeat for Second Repo

Run Steps 1-6 for a second repo to reach N ≥ 2 validation threshold.

---

## Troubleshooting

### Lighthouse Not Found

```bash
# Install Lighthouse
npm install -g lighthouse

# Verify
lighthouse --version
```

### Permission Denied

```bash
# Make scripts executable
chmod +x scripts/audit_wrapper.py
chmod +x scripts/validate_mergeproof_claims.py
```

### Invalid JSON from Lighthouse

- Check URL is accessible
- Try with `--chrome-flags=--headless` (already included)
- Check Lighthouse version: `lighthouse --version`

---

## Next Steps After Validation

1. **Update Sales Pitch:** Use real numbers from `sales_metrics_report.md`
2. **Generate Case Study:** Before/after metrics, time saved
3. **Calibrate Pricing:** If delivery time > 10 hours, adjust scope or price
4. **Proceed to High-Volume Outreach:** With confidence in claims

---

**START NOW:** Run baseline audit on first repo.

