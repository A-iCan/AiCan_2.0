# MergeProof Validation Plan - 72-Hour Sprint
**Date**: 2025-11-18
**Status**: Ready for Execution
**Method**: AiCan Dev Scientific Method (ADSM) with multi-run medians

---

## EXECUTIVE SUMMARY

**Goal**: Validate MergeProof with real before/after metrics on 2-3 repos using scientifically rigorous methodology.

**Timeline**: 72 hours
**Success Criteria**:
- N ≥ 2 repos
- ≤ 10 hours/repo (≤ 6h manual fixes)
- ROI ≥ $150/hr (estimated)
- All guardrails pass (no regressions)

**Positioning**: **Early pilot case studies**, not large-scale scientific proof.

---

## SCIENTIFIC RIGOR REQUIREMENTS

### Multi-Run Medians (Google Recommendation)

Lighthouse scores are **inherently variable**. Google explicitly recommends:
- **≥5 runs per condition** (baseline and after)
- Use **medians** (not single-run scores)
- Report **10th-90th percentile bands** or min/max ranges

**Implementation**: `audit_wrapper.py` now supports `--num-runs 5` with automatic median aggregation.

### OEC (Overall Evaluation Criteria) + Guardrails

**Primary Metric (OEC)**:
- Δ median Lighthouse **Performance** score across audited pages, normalized per hour of work

**Guardrails (Hard "No Regressions" Rules)**:
1. **No Lighthouse category may decrease by >2 pts** in median score (Performance, Accessibility, Best Practices, SEO)
2. **Accessibility violations** must not increase (WCAG-style checks)
3. **No runtime errors** / failed builds introduced by fixes
4. **Metrics must be stable** across runs (no obvious variance spikes)

---

## REPOSITORY SELECTION

### Priority Order

1. **Your own MergeProof landing page** (full control, no client risk)
2. **One friend/customer site** (with permission to optimize)
3. **Optional**: Public demo site (OSS project docs) if permission granted

### Requirements

- Enough traffic/business relevance that performance matters
- Simple hosting (no weird auth) so Lighthouse runs are clean
- Access to deploy fixes

---

## PROTOCOL PER REPO

### Phase 1: Baseline (0.5-1h)

For each key page (start with home/landing):

1. Run Lighthouse **5×** using multi-run protocol:
   ```bash
   python3 scripts/audit_wrapper.py <URL> \
     --repo-name <REPO_NAME> \
     --phase baseline \
     --num-runs 5
   ```

2. Script automatically:
   - Runs 5 audits
   - Computes medians
   - Saves aggregated results
   - Reports median scores with ranges

3. Extract medians for:
   - Performance
   - Accessibility
   - Best Practices
   - SEO
   - LCP, CLS, INP/FID

### Phase 2: Fixes (≤ 6h)

**Only high-leverage, low-context changes**:

- ✅ Image compression + WebP + lazy loading
- ✅ Minify/merge critical CSS, defer non-critical JS
- ✅ Fix obvious a11y issues (labels, contrast, alt text)
- ✅ Basic SEO (titles, meta, canonical, OG tags) if missing

**Logging Discipline**:

For each logical batch of fixes, create entry in `fix_log.md`:
- `FIX_ID` (e.g., F001)
- Timestamp
- Description
- Dev hours spent
- Tags: `[perf]`, `[a11y]`, `[seo]`, `[best_practices]`

**Example**:
```markdown
## F001 - Image Optimization
- **Timestamp**: 2025-11-18T14:30:00Z
- **Hours**: 1.5
- **Description**: Compressed hero images (PNG→WebP), added lazy loading to below-the-fold images
- **Tags**: [perf], [seo]
```

### Phase 3: After (0.5-1h)

Repeat Phase 1 exactly:
- Same URLs
- Same number of runs (≥5)
- Same environment (device/network/browser) as much as possible

```bash
python3 scripts/audit_wrapper.py <URL> \
  --repo-name <REPO_NAME> \
  --phase after \
  --num-runs 5
```

### Phase 4: Synthesis

1. Build `validation_log.json` from aggregated results:
   ```bash
   python3 scripts/build_validation_log.py
   ```

2. Generate claims report:
   ```bash
   python3 scripts/validate_mergeproof_claims.py \
     --log-path DevAge/mergeproof_evals/validation_log.json \
     --output DevAge/mergeproof_evals/VALIDATION_REPORT.md
   ```

3. Report includes:
   - Δ median for all categories
   - Guardrail violations (if any)
   - ROI/hour metrics
   - Scientific rigor notes

---

## VALIDATION_LOG.JSON SCHEMA

Strict schema (no manual edits outside tooling):

```json
{
  "repos": [
    {
      "repo_name": "mergeproof_landing",
      "url": "https://mergeproof-landing-...app/",
      "runs": [
        {
          "phase": "baseline",
          "timestamp": "2025-11-18T21:13:00Z",
          "page": "/",
          "run_id": 1,
          "lighthouse": {
            "performance": 72,
            "accessibility": 89,
            "best_practices": 92,
            "seo": 88,
            "core_web_vitals": {
              "lcp_ms": 3200,
              "cls": 0.14,
              "inp_ms": 180
            }
          }
        }
      ],
      "fixes": [
        {
          "fix_id": "F001",
          "timestamp": "2025-11-18T23:00:00Z",
          "dev_hours": 1.5,
          "description": "Compress hero images; lazy-load below-the-fold images.",
          "categories": ["performance", "seo"]
        }
      ],
      "summary": {
        "total_hours": 5.75,
        "baseline_performance_median": 72.0,
        "after_performance_median": 90.0,
        "delta_performance_median": 18.0,
        "delta_lcp_ms": -1400,
        "roi_per_hour_usd": 220
      }
    }
  ]
}
```

**Key Requirements**:
- All timestamps in ISO 8601
- All metrics from aggregated medians (not single runs)
- Fixes logged with hours and categories
- Summary computed from baseline vs after medians

---

## ROI CALCULATION

**Definition**:
> ROI/hr = (estimated cash value of saved engineering time + projected uplift from industry benchmarks) ÷ hours worked

**Components**:
1. **Saved eng hours**: "We shipped these perf+SEO fixes in 6 hours that would normally take a generalist team ~20 hours."
2. **Projected uplift**: "Given we improved LCP from 4.2s → 2.1s, industry data suggests up to a 10% conversion improvement; we cite that as background, not as a guaranteed outcome."

**Industry Benchmarks** (cite, don't claim):
- 1s→3s load time increases bounce by ~32% (Gitnux, 2025)
- Small load-time improvements (1-2s) can increase conversions by ~10% (Gitnux, 2025)

**Important**: We **cannot** honestly say "MergeProof generated $X revenue" without real conversion data. For first sprint, base ROI on saved time + industry benchmarks.

---

## MARKETING POSITIONING

### ✅ Safe Claims (After Validation)

- "MergeProof is a scientific web performance + quality audit that:
  * runs repeatable Lighthouse-based lab tests (multi-run medians),
  * applies high-leverage fixes within a 6-hour timebox, and
  * provides transparent before/after metrics and implementation diff."

- "In our early pilot audits, we improved median Lighthouse performance by X points in Y hours, with no regressions in accessibility/SEO."

- "Industry data suggests that 1-2s LCP improvements can increase conversions by ~10% (Gitnux, 2025)."

### ❌ Forbidden Claims (Until We Have Data)

- ❌ "MergeProof guarantees X% revenue uplift"
- ❌ "Scientifically proven to increase conversions" (without sample size and methodology)
- ❌ "Proven in production at scale" (N=2 is pilot, not proof)

---

## SUCCESS CRITERIA

### Must Pass (Hard Requirements)

- [ ] N ≥ 2 repos completed
- [ ] All guardrails pass (no regressions)
- [ ] Multi-run medians computed (≥5 runs per condition)
- [ ] Structured `validation_log.json` created
- [ ] Claims report generated

### Should Pass (Soft Requirements)

- [ ] ≤ 10 hours/repo (≤ 6h manual fixes)
- [ ] ROI ≥ $150/hr (estimated)
- [ ] Performance delta ≥ +15 points (median)
- [ ] LCP improvement ≥ -500ms

---

## NEXT STEPS AFTER VALIDATION

1. **Review Report**: Check guardrails, ROI, deltas
2. **Create Case Study PDF**: 1-2 pages with charts
3. **Update Landing Page**: Add "Early Pilot Results" section
4. **Design First Offer**: $1.5k "MergeProof Pilot Audit" for 1-2 early customers

---

**Status**: Ready for execution
**Next Action**: Run Phase 1 (Baseline) for first repo
**See**: `QUICK_START.md` for command-level steps

