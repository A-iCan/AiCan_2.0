# MergeProof Validation - Quick Start
**72-Hour Sprint Execution Guide**

---

## PREREQUISITES

```bash
# Install Lighthouse globally
npm install -g lighthouse

# Verify installation
lighthouse --version
```

---

## STEP 1: BASELINE - First Repo (5 runs)

```bash
# Set variables
URL="https://your-site.com/"
REPO_NAME="your_repo_name"

# Create output directory
mkdir -p DevAge/mergeproof_evals/raw

# Run 5 baseline audits (multi-run median protocol)
python3 scripts/audit_wrapper.py "$URL" \
  --repo-name "${REPO_NAME}" \
  --phase baseline \
  --num-runs 5 \
  --output-dir DevAge/mergeproof_evals
```

**Expected Output**:
- 5 raw Lighthouse JSON files in `DevAge/mergeproof_evals/raw/`
- 1 aggregated file with medians in `DevAge/mergeproof_evals/`
- Summary printed to console

**Time**: ~10-15 minutes (depending on site load time)

---

## STEP 2: MANUAL FIXES (≤ 6 hours)

**High-Leverage Fixes Only**:

1. **Image Optimization**:
   - Compress images (PNG → WebP)
   - Add lazy loading to below-the-fold images
   - Add explicit dimensions to prevent CLS

2. **CSS/JS Optimization**:
   - Minify/merge critical CSS
   - Defer non-critical JS
   - Remove render-blocking resources

3. **Accessibility**:
   - Add missing alt text
   - Fix color contrast issues
   - Add ARIA labels where needed

4. **SEO Basics**:
   - Ensure title tags are present
   - Add meta descriptions
   - Add canonical tags
   - Add OG tags

**Log Each Fix**:

Create `DevAge/mergeproof_evals/fix_log.md`:

```markdown
## F001 - Image Optimization
- **Timestamp**: 2025-11-18T14:30:00Z
- **Hours**: 1.5
- **Description**: Compressed hero images (PNG→WebP), added lazy loading
- **Tags**: [perf], [seo]

## F002 - CSS Minification
- **Timestamp**: 2025-11-18T16:00:00Z
- **Hours**: 0.5
- **Description**: Minified critical CSS, deferred non-critical
- **Tags**: [perf]
```

---

## STEP 3: AFTER - First Repo (5 runs)

```bash
# Same URL, same repo name, phase=after
python3 scripts/audit_wrapper.py "$URL" \
  --repo-name "${REPO_NAME}" \
  --phase after \
  --num-runs 5 \
  --output-dir DevAge/mergeproof_evals
```

**Expected Output**:
- 5 raw "after" Lighthouse JSON files
- 1 aggregated "after" file with medians
- Summary with deltas

---

## STEP 4: BUILD VALIDATION LOG

```bash
# Create validation_log.json from aggregated results
python3 scripts/build_validation_log.py \
  --output DevAge/mergeproof_evals/validation_log.json
```

**Note**: If `build_validation_log.py` doesn't exist yet, manually create `validation_log.json` following the schema in `VALIDATION_PLAN.md`.

---

## STEP 5: GENERATE CLAIMS REPORT

```bash
python3 scripts/validate_mergeproof_claims.py \
  --log-path DevAge/mergeproof_evals/validation_log.json \
  --output DevAge/mergeproof_evals/VALIDATION_REPORT.md
```

**Expected Output**:
- Markdown report with:
  - Before/after metrics
  - Guardrail checks
  - ROI analysis
  - Scientific rigor notes

---

## STEP 6: REPEAT FOR SECOND REPO

Repeat Steps 1-5 for second repository.

---

## TROUBLESHOOTING

### Lighthouse Not Found
```bash
npm install -g lighthouse
# Verify: lighthouse --version
```

### Timeout Errors
- Increase timeout in `audit_wrapper.py` (default: 120s)
- Check site is accessible
- Try desktop mode: `--mode desktop`

### Inconsistent Scores
- **Expected**: Lighthouse scores vary. That's why we use multi-run medians.
- **Solution**: Ensure ≥5 runs per condition, use medians (not single runs).

### Missing Aggregated Results
- Check `DevAge/mergeproof_evals/raw/` for raw JSON files
- Re-run aggregation manually if needed

---

## VERIFICATION CHECKLIST

Before considering validation complete:

- [ ] Baseline: ≥5 runs completed, medians computed
- [ ] Fixes: All logged in `fix_log.md` with hours
- [ ] After: ≥5 runs completed, medians computed
- [ ] Validation log: `validation_log.json` created with correct schema
- [ ] Claims report: Generated and reviewed
- [ ] Guardrails: All pass (no regressions)
- [ ] ROI: ≥ $150/hr (estimated)

---

**Next**: Review `VALIDATION_REPORT.md` and create case study PDF

