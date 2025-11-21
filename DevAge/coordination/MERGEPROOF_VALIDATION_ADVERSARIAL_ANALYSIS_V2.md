# MergeProof Validation v2 - Adversarial Analysis
**Date**: 2025-11-18
**Mode**: Devil's Advocate, Scientific, Statistical, Programmer
**Status**: ❌ **CRITICAL BUGS FOUND** - Must Fix Before Execution

---

## EXECUTIVE SUMMARY

**Finding**: Validation infrastructure has **CRITICAL BUGS** and **LOGICAL GAPS** that would produce incorrect results.

**Critical Issues**:
1. ❌ **BUG**: LCP extraction wrong in `build_validation_log.py` (line 151)
2. ❌ **GAP**: Percentile calculation has edge case bugs (single value, empty list)
3. ❌ **GAP**: Guardrails don't actually prevent execution (soft warnings only)
4. ❌ **GAP**: No validation that aggregated files exist before building log
5. ❌ **GAP**: ROI calculation uses hardcoded assumptions (20 hours saved)
6. ❌ **GAP**: No error handling for missing Core Web Vitals data

**Verdict**: **NOT READY** for execution. Must fix bugs before 72-hour sprint.

---

## CRITICAL BUG #1: LCP Extraction Error

### Location
`scripts/build_validation_log.py`, line 151

### Bug
```python
"lcp_ms": after_data.get("core_web_vitals", {}).get("inp_ms", {}).get("median"),
```

**Should be**:
```python
"lcp_ms": after_data.get("core_web_vitals", {}).get("lcp_ms", {}).get("median"),
```

### Impact
- **CRITICAL**: After-phase LCP will be wrong (using INP value instead)
- Delta LCP calculation will be incorrect
- ROI calculation based on LCP will be wrong
- Reports will show incorrect Core Web Vitals

### Fix
Replace `inp_ms` with `lcp_ms` on line 151.

---

## CRITICAL BUG #2: Percentile Calculation Edge Cases

### Location
`scripts/audit_wrapper.py`, `median_and_range()` function

### Issues

**Issue 1: Empty List**
```python
def median_and_range(values):
    if not values:
        return None, None, None  # ✅ OK
```

**Issue 2: Single Value**
```python
# Current: Returns (value, value, value)
# Problem: p10 and p90 are same as median (not meaningful)
# Better: Return None for p10/p90 when n=1
```

**Issue 3: Index Out of Bounds Risk**
```python
p10 = sorted_vals[int(len(sorted_vals) * 0.1)] if len(sorted_vals) > 1 else median
# Problem: If len(sorted_vals) = 1, int(1 * 0.1) = 0, but we already handled that
# But if len = 2, int(2 * 0.1) = 0, which is correct
# But if len = 3, int(3 * 0.1) = 0, which might not be what we want
```

**Issue 4: Percentile Calculation for Small N**
- With n=5, p10 = index 0, p90 = index 4
- This is min/max, not true percentiles
- Should document this limitation

### Impact
- **MEDIUM**: Percentile calculations may be misleading for small sample sizes
- **LOW**: Edge cases handled but not optimally

### Fix
- Add explicit handling for n=1 (return None for p10/p90)
- Document that p10/p90 are approximate for small n
- Consider using proper percentile calculation (numpy.percentile if available)

---

## CRITICAL GAP #3: Guardrails Don't Block Execution

### Location
`scripts/validate_mergeproof_claims.py`, `check_guardrails()`

### Issue
Guardrails are **checked but not enforced**. The function returns a dict of pass/fail, but:
- No exit code on failure
- No blocking of report generation
- No automatic rollback
- Just prints warnings

### Current Behavior
```python
guardrails = check_guardrails(repo)
all_pass = all(guardrails.values())

if not all_pass:
    report_lines.append("⚠️ **GUARDRAIL VIOLATIONS DETECTED**")
    # But report still generates!
```

### Impact
- **HIGH**: Users can generate reports with guardrail violations
- **HIGH**: No enforcement of "no regressions" rule
- **MEDIUM**: Violates scientific method (should fail fast)

### Fix
- Add `--strict` flag to exit on guardrail violations
- Default to strict mode
- Add `--warn-only` for soft mode

---

## CRITICAL GAP #4: No Validation of Aggregated Files

### Location
`scripts/build_validation_log.py`, `build_repo_entry()`

### Issue
Function checks if baseline file exists, but:
- Doesn't validate file is valid JSON
- Doesn't validate file has required fields
- Doesn't check if aggregated data is complete
- Doesn't warn if after file is missing (just continues)

### Current Behavior
```python
if not files["baseline"]:
    print(f"⚠️  No baseline file found for {repo_name}")
    return None  # ✅ Good

# But then:
baseline_data = load_aggregated_file(files["baseline"])
if not baseline_data:
    return None  # ✅ Good

# But what if baseline_data is missing required fields?
# No validation!
```

### Impact
- **MEDIUM**: Invalid aggregated files could produce invalid validation_log.json
- **MEDIUM**: Missing fields could cause downstream errors
- **LOW**: Silent failures in report generation

### Fix
- Add schema validation for aggregated files
- Check required fields exist
- Warn if after file is missing (but allow baseline-only entry)

---

## CRITICAL GAP #5: Hardcoded ROI Assumptions

### Location
`scripts/validate_mergeproof_claims.py`, `calculate_roi()`

### Issue
```python
# Estimate hours saved (industry average: 20 hours for similar fixes)
hours_saved_estimate = max(0, 20 - total_hours)  # Conservative estimate
```

**Problems**:
1. **Hardcoded "20 hours"** - No justification, no citation
2. **Linear assumption** - Assumes all fixes take same time
3. **No validation** - Doesn't check if estimate is reasonable
4. **No documentation** - Where does "20 hours" come from?

### Impact
- **HIGH**: ROI calculations are arbitrary
- **HIGH**: Not defensible to skeptical buyers
- **MEDIUM**: Could be challenged as "made up numbers"

### Fix
- Make hours_saved configurable (per repo or per fix type)
- Add citation for industry average
- Document assumptions
- Add validation that estimate is reasonable

---

## CRITICAL GAP #6: Missing Core Web Vitals Error Handling

### Location
`scripts/audit_wrapper.py`, `aggregate_lighthouse_runs()`

### Issue
If Lighthouse doesn't return Core Web Vitals (e.g., INP not available in older versions):
- Code continues but produces None values
- No warning that CWV data is missing
- Downstream code assumes CWV exists

### Current Behavior
```python
lcp_audit = audits.get("largest-contentful-paint", {})
if lcp_audit and "numericValue" in lcp_audit:
    lcp_values.append(lcp_audit["numericValue"])
# If not found, lcp_values stays empty
# Later: median_and_range(lcp_values) returns (None, None, None)
# No warning!
```

### Impact
- **MEDIUM**: Missing CWV data silently produces None
- **LOW**: Reports show "N/A" but no explanation

### Fix
- Warn if CWV data is missing
- Document which Lighthouse version supports which metrics
- Add fallback handling

---

## STATISTICAL RIGOR ISSUES

### Issue 1: Sample Size Justification Missing

**Problem**: We claim "multi-run medians" but don't justify why n=5 is sufficient.

**Google's Recommendation**: 
- Use medians from multiple runs
- But doesn't specify minimum n
- For statistical significance, typically need n≥30

**Our Claim**: "≥5 runs per condition"

**Gap**: No justification that n=5 is sufficient for median stability.

**Fix**: 
- Document that n=5 is a practical minimum (time/cost tradeoff)
- Acknowledge that n≥10 would be better for statistical rigor
- For production validation, recommend n≥10

### Issue 2: Percentile Calculation for Small N

**Problem**: With n=5, p10 and p90 are essentially min/max.

**Current**: p10 = index 0, p90 = index 4 (min and max)

**Better**: Document this limitation, or use proper percentile interpolation.

**Fix**: Add note that p10/p90 are approximate for small n.

---

## PROGRAMMER MODE: CODE QUALITY ISSUES

### Issue 1: No Type Hints in Some Functions

**Location**: `build_validation_log.py`, `load_fix_log()`

**Problem**: Returns `List[Dict]` but no type hints.

**Fix**: Add type hints for better IDE support and type checking.

### Issue 2: Hardcoded Paths

**Location**: Multiple scripts

**Problem**: Paths like `Path("DevAge/mergeproof_evals")` are hardcoded.

**Fix**: Use environment variables or config file.

### Issue 3: No Unit Tests

**Problem**: No tests for:
- Percentile calculation edge cases
- Guardrail logic
- ROI calculation
- Schema validation

**Fix**: Add pytest tests for critical functions.

### Issue 4: Error Messages Not Actionable

**Problem**: Errors like "Failed to load aggregated file" don't tell user what to do.

**Fix**: Add actionable error messages with next steps.

---

## KEEP / INTEGRATE / OMIT

### ✅ KEEP (After Fixes)

1. **Multi-run median protocol** - Concept is sound, implementation needs fixes
2. **Guardrail framework** - Good pattern, needs enforcement
3. **Strict schema** - Good idea, needs validation
4. **ROI calculation framework** - Good structure, needs configurable assumptions

### 🔄 INTEGRATE (Fix Before Use)

1. **Fix LCP bug** (line 151) - **CRITICAL**
2. **Add guardrail enforcement** - Exit on violations
3. **Add schema validation** - Validate aggregated files
4. **Make ROI configurable** - Remove hardcoded assumptions
5. **Add error handling** - Handle missing CWV data gracefully
6. **Fix percentile edge cases** - Handle n=1, n=2 properly

### ❌ OMIT (For Now)

1. **Advanced percentile calculation** - Use simple min/max for n=5, document limitation
2. **Complex ROI models** - Keep simple, make assumptions explicit
3. **Automatic rollback** - Too complex for v1, manual process OK

---

## IMMEDIATE FIXES REQUIRED

### Priority P0 (Block Execution)

1. **Fix LCP bug** (line 151) - 5 minutes
2. **Add guardrail enforcement** - 15 minutes
3. **Add schema validation** - 30 minutes

### Priority P1 (Before Production)

4. **Fix percentile edge cases** - 15 minutes
5. **Make ROI configurable** - 30 minutes
6. **Add error handling** - 30 minutes

### Priority P2 (Nice to Have)

7. **Add unit tests** - 2 hours
8. **Add type hints** - 1 hour
9. **Improve error messages** - 1 hour

---

## EXECUTION BLOCKER

**Status**: ❌ **BLOCKED** - Critical bugs must be fixed before 72-hour sprint.

**Next Action**: Fix P0 bugs, then re-run adversarial analysis.

---

**Report Status**: COMPLETE ✅
**Next Action**: Fix critical bugs (P0)
**Authority**: Adversarial analysis, scientific rigor, programmer mode

