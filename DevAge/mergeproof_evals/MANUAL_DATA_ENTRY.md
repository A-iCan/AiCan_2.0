# 📝 Manual Data Entry Template - MergeProof Validation

**Use this when:** Lighthouse CLI is unavailable or API audit fails  
**Purpose:** Manually record validation data for rigorous compilation

---

## Data Entry Form

### Repo Information

```json
{
  "repo_name": "_____________________",
  "url": "_____________________",
  "audit_date": "YYYY-MM-DD",
  "audit_type": "baseline" | "after"
}
```

---

## Baseline Metrics (Before Fixes)

### Lighthouse Scores (0-100)

| Category | Score | Notes |
|----------|-------|-------|
| **Performance** | ___ / 100 | |
| **Accessibility** | ___ / 100 | |
| **Best Practices** | ___ / 100 | |
| **SEO** | ___ / 100 | |

### Core Web Vitals

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| **LCP (Largest Contentful Paint)** | ___ ms | < 2500ms | ⚠️ |
| **CLS (Cumulative Layout Shift)** | ___ | < 0.1 | ⚠️ |
| **INP (Interaction to Next Paint)** | ___ ms | < 200ms | ⚠️ |

**Source:** [Google PageSpeed Insights](https://pagespeed.web.dev/) or [WebPageTest](https://www.webpagetest.org/)

---

## After Metrics (After Fixes)

### Lighthouse Scores (0-100)

| Category | Score | Improvement | Notes |
|----------|-------|-------------|-------|
| **Performance** | ___ / 100 | +___ points | |
| **Accessibility** | ___ / 100 | +___ points | |
| **Best Practices** | ___ / 100 | +___ points | |
| **SEO** | ___ / 100 | +___ points | |

### Core Web Vitals

| Metric | Value | Improvement | Target | Status |
|--------|-------|-------------|--------|--------|
| **LCP** | ___ ms | -___ ms | < 2500ms | ✅ |
| **CLS** | ___ | -___ | < 0.1 | ✅ |
| **INP** | ___ ms | -___ ms | < 200ms | ✅ |

---

## Time & Fixes Applied

- **Time Spent (hours):** ___
- **Fixes Applied:** ___ (count)
- **PR-Ready Snippets:** Yes / No
- **Issues Fixed (list top 5):**
  1. _________________________________
  2. _________________________________
  3. _________________________________
  4. _________________________________
  5. _________________________________

---

## JSON Entry for validation_log.json

Copy this template and fill in values:

```json
{
  "repo_1": {
    "name": "REPO_NAME",
    "url": "https://example.com",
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

## How to Use

1. **Run Audit:** Use [PageSpeed Insights](https://pagespeed.web.dev/) or [WebPageTest](https://www.webpagetest.org/)
2. **Record Metrics:** Fill in baseline metrics above
3. **Apply Fixes:** Spend max 6 hours on high-leverage fixes
4. **Re-Run Audit:** Record after metrics
5. **Calculate Deltas:** After - Baseline
6. **Update validation_log.json:** Add entry using template above
7. **Compile Report:** Run `python3 scripts/run_validation_sprint.py compile`

---

## Quick Audit URLs

- **Google PageSpeed Insights:** https://pagespeed.web.dev/analysis?url=YOUR_URL
- **WebPageTest:** https://www.webpagetest.org/
- **Lighthouse (Chrome DevTools):** Open Chrome → F12 → Lighthouse tab → Run audit

---

**Remember:** Rigor requires accurate data. Double-check all metrics before logging.

