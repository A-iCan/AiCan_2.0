# Adversarial Analysis: Bus Backlog Metrics + Outcome Lock Generator

**Date:** 2025-11-21  
**Analyst:** Cursor (Adversarial/Devil's Advocate/Scientific/Statistical/Programmer Mode)  
**SOP Authority:** SOP v25.2 §4 (Task Breakdown Protocol), §6 (Quality Gates), §12 (Decision Framework)  
**Files Analyzed:**
- `bus/bus_backlog_metrics.py`
- `experiments/outcome_locks/generate_outcome_lock.py`
- `.github/workflows/bus-health.yml`

---

## Executive Summary

**Verdict: INTEGRATE with Critical Fixes**

**Overall Assessment:**
- **Code Quality:** 7/10 (functional but needs hardening)
- **Statistical Rigor:** 8/10 (Wilson CI correct, but missing power analysis)
- **Integration:** 4/10 (placeholder paths, no actual BUS_SCHEMA_V3 structure)
- **Production Readiness:** 3/10 (works but not wired to actual infrastructure)

**Critical Issues:**
1. **Directory paths are placeholders** - `bus/v3/cd_to_cc` doesn't exist; actual structure is `bus/outbox/`, `bus/inbox/`
2. **Missing integration tests** - No validation against real data
3. **Wilson interval implementation has edge cases** - n=0 returns [0.0, 1.0] (correct but should warn)
4. **No atomic write protocol** - Log file writes not following SOP §5
5. **GitHub workflow path issue** - Uses `python DevAge/bus/...` but working directory may vary

---

## KEEP (What Works & Should Be Maintained)

### ✅ 1. `bus_backlog_metrics.py` - Core Algorithm Correctness

**Evidence:**
```bash
# Test run on actual directories:
python3 bus/bus_backlog_metrics.py bus/outbox bus/inbox
# Output: timestamp_utc=2025-11-21T11:12:50Z dirs=bus/outbox,bus/inbox files_total=4 ...
```

**Strengths:**
- ✅ File age calculation correct: `age = max(0.0, now - st.st_mtime)`
- ✅ Percentile calculation sound: `idx_95 = max(0, int(0.95 * (len(ages_sorted) - 1)))`
- ✅ Median calculation uses standard library (`statistics.median`)
- ✅ Error handling for missing directories (warns, continues)
- ✅ Defensive CLI: no-args case handled gracefully (exits 1 with usage)
- ✅ Type hints comprehensive (`Sequence[Path]`, `List[float]`, etc.)

**Verdict:** **KEEP** - Algorithm is correct, handles edge cases reasonably.

---

### ✅ 2. `generate_outcome_lock.py` - Wilson Interval Implementation

**Evidence:**
```python
# Wilson CI test cases (verified):
n=  0, s=  0: CI=[0.0000, 1.0000]  # Correct for n=0
n=  1, s=  1: CI=[0.2065, 1.0000]  # Correct (asymmetric)
n= 10, s=  5: CI=[0.2366, 0.7634]  # Correct (balanced)
n=100, s= 50: CI=[0.4038, 0.5962]  # Correct (narrow)
n=100, s=100: CI=[0.9630, 1.0000]  # Correct (near-perfect)
```

**Strengths:**
- ✅ Wilson formula implementation matches standard reference (Newcombe 1998)
- ✅ Z-scores correct: 0.90 (1.645), 0.95 (1.960), 0.99 (2.576)
- ✅ Edge case handling: `n <= 0` returns `[0.0, 1.0]` (conservative)
- ✅ Bounds clamping: `max(0.0, ...)`, `min(1.0, ...)` prevents invalid CIs
- ✅ Sample size warning: `< 30` triggers warning (per SOP §6)
- ✅ CSV loading robust: handles missing fields, empty rows

**Verdict:** **KEEP** - Statistically rigorous, matches academic standards.

---

### ✅ 3. Defensive Programming Patterns

**Strengths:**
- ✅ No-args case handled: both scripts exit 1 with usage hints (not SystemExit(2))
- ✅ FileNotFoundError handling: gracefully skips missing files
- ✅ Missing directory warnings: `sys.stderr.write` (not silent failures)
- ✅ Type safety: comprehensive type hints, dataclasses
- ✅ Self-contained: no internal imports (can drop into repo)

**Verdict:** **KEEP** - Defensive patterns align with SOP v25.2 principles.

---

## INTEGRATE (Needs Fixes/Improvements)

### ⚠️ 1. Directory Path Integration - CRITICAL

**Problem:**
- Scripts reference `bus/v3/cd_to_cc`, `bus/v3/cc_to_cd` (placeholders)
- Actual bus structure: `bus/outbox/`, `bus/inbox/`
- No `bus/v3/` directory exists
- GitHub workflow also uses placeholder paths

**Evidence:**
```bash
$ find /Users/nguythe/DevAge/bus -type d -maxdepth 2
/Users/nguythe/DevAge/bus
/Users/nguythe/DevAge/bus/outbox
/Users/nguythe/DevAge/bus/inbox
/Users/nguythe/DevAge/bus/tools
/Users/nguythe/DevAge/bus/archive
# NO bus/v3/ directory
```

**Impact:** Scripts will fail in CI (directories don't exist)

**Fix Required:**
1. Update workflow to use actual directories:
   ```yaml
   BUS_DIRS: |
     bus/outbox
     bus/inbox
   ```
2. OR: Create `bus/v3/` structure if that's the intended architecture
3. OR: Make paths configurable via env var with fallback

**SOP Violation:** SOP §4 (Task Breakdown Protocol) requires "KNOW" phase to verify actual paths

**Verdict:** **INTEGRATE** - Wire to actual directory structure before deployment.

---

### ⚠️ 2. Atomic Write Protocol - SOP Compliance

**Problem:**
- Log file writes use direct `open("a")` (not atomic)
- SOP §5 requires: `tmp → move` protocol for all writes
- Risk: Corrupted logs if process interrupted mid-write

**Evidence:**
```python
# Current (non-atomic):
with log_path.open("a", encoding="utf-8") as f:
    f.write(line + "\n")

# Should be:
tmp = f"{log_path}.tmp.{os.getpid()}"
with open(tmp, "w", encoding="utf-8") as f:
    f.write(line + "\n")
os.rename(tmp, log_path)  # Atomic on POSIX
```

**Fix Required:**
- Implement atomic append for `--log-file` writes
- Consider JSONL append with atomic rotation

**Verdict:** **INTEGRATE** - Fix atomic write compliance before production.

---

### ⚠️ 3. Wilson Interval Edge Cases - Statistical Hygiene

**Problem:**
- `n=0` returns `[0.0, 1.0]` (correct but should emit warning)
- `successes > n` not validated (impossible but should assert)
- No power analysis (SOP §6 requires power ≥0.80 for production)

**Evidence:**
```python
# Current:
if n <= 0:
    return 0.0, 1.0  # Silent return

# Should warn:
if n <= 0:
    warnings.append("wilson_interval_n_zero")
    return 0.0, 1.0

if successes > n:
    raise ValueError(f"successes ({successes}) > n ({n})")
```

**Additional Gap:**
- SOP §6 requires power analysis for production experiments
- Current: Only computes CI (not power)
- Missing: Power calculation for sample size planning

**Verdict:** **INTEGRATE** - Add warnings, validation, power analysis.

---

### ⚠️ 4. GitHub Workflow Path Resolution

**Problem:**
- Workflow uses: `python DevAge/bus/bus_backlog_metrics.py`
- Working directory may vary (checkout@v4 defaults to repo root)
- Path might be relative or absolute (inconsistent)

**Evidence:**
```yaml
run: |
  python DevAge/bus/bus_backlog_metrics.py \
    $dirs \
```

**Fix Required:**
- Use relative path: `python bus/bus_backlog_metrics.py` (repo root is default)
- OR: Use absolute with `${{ github.workspace }}/bus/bus_backlog_metrics.py`
- Verify working directory: `pwd` before execution

**Verdict:** **INTEGRATE** - Fix path resolution for CI reliability.

---

### ⚠️ 5. Missing Integration Tests

**Problem:**
- Unit tests exist (`_test_compute_metrics_empty_tmpdir`, `_test_wilson_interval_smoke`)
- No integration tests with real data
- No validation against actual CSV structure

**Gap:**
- `generate_outcome_lock.py` assumes CSV columns: `experiment_id`, `deals_closed`, `revenue_realized`, `time_spent_hours`
- Actual CSV has: `timestamp`, `experiment_id`, `experiment_name`, `platform`, `type`, `time_hours`, `reach`, `ctr`, `conversion_rate`, `expected_clicks`, `expected_conversions`, `expected_revenue`, `ev_per_hour`, `rank`, `executed`, `actual_clicks`, `actual_conversions`, `actual_revenue`, `notes`

**Mismatch:**
- Script expects: `deals_closed` (doesn't exist in actual CSV)
- Script expects: `revenue_realized` (actual CSV has `actual_revenue`)
- Script expects: `time_spent_hours` (actual CSV has `time_hours`)

**Fix Required:**
1. Map actual CSV columns to expected fields
2. OR: Update CSV schema to match script expectations
3. Add integration test with real CSV sample

**Verdict:** **INTEGRATE** - Fix CSV column mapping + add integration tests.

---

### ⚠️ 6. Missing Verification Blocks - SOP Compliance

**Problem:**
- Scripts don't emit verification blocks per SOP §5
- No command/output/timestamp/agent_id tracking
- Cannot validate claims post-execution

**SOP Requirement:**
```json
"verification": {
  "command": "test -f /path && echo exists",
  "output": "exists",
  "timestamp": "2025-11-21T11:12:50Z",
  "agent_id": "CC"
}
```

**Fix Required:**
- Option 1: Scripts emit verification JSON to stdout/stderr
- Option 2: Workflow wraps script output with verification block
- Option 3: Scripts write verification to separate file

**Verdict:** **INTEGRATE** - Add verification blocks per SOP v25.2.

---

### ⚠️ 7. Missing Statistical Power Analysis

**Problem:**
- SOP §6 requires power ≥0.80 for production experiments
- Current: Only computes confidence intervals (not power)
- Cannot determine if sample size sufficient for hypothesis testing

**Gap:**
- No `compute_power()` function
- No effect size calculation
- No sample size planning

**Fix Required:**
- Add power analysis function (scipy.stats or manual)
- Compute power given: effect size, sample size, alpha=0.05
- Warn if power < 0.80 (per SOP §6)

**Verdict:** **INTEGRATE** - Add power analysis for production compliance.

---

## OMIT (Remove or Replace)

### ❌ 1. Placeholder Directory References

**Problem:**
- Documentation references `bus/v3/cd_to_cc` (doesn't exist)
- Workflow uses placeholder paths
- Creates confusion about actual architecture

**Evidence:**
```python
# Usage example (WRONG):
python DevAge/bus/bus_backlog_metrics.py \
    bus/v3/cd_to_cc bus/v3/cc_to_cd
```

**Verdict:** **OMIT** - Remove placeholder references, use actual paths.

---

### ❌ 2. Missing Error Context

**Problem:**
- SLO violations write to stderr but don't indicate which directory violated
- No per-directory breakdown (only aggregate metrics)

**Example:**
```
[ERROR] backlog_metrics: max_file_age_sec=650.23 exceeds SLO 600
```
(Which directory? Which file? Unclear)

**Fix:**
- Add per-directory metrics output
- Include violating file paths in error messages

**Verdict:** **OMIT** - Current error messages lack context (enhance, don't remove entirely).

---

### ❌ 3. Hardcoded Confidence Level

**Problem:**
- Wilson interval hardcoded to 95% (no configurability)
- Should allow 90%, 99% for different use cases

**Verdict:** **OMIT** - Add `--confidence` parameter (0.90, 0.95, 0.99).

---

## Statistical Rigor Assessment

### ✅ Strengths
1. **Wilson Interval:** Mathematically correct, handles edge cases
2. **Sample Size Warning:** Alerts when `n < 30` (per SOP §6 alpha threshold)
3. **CI Bounds:** Correctly clamped to [0, 1]

### ⚠️ Gaps
1. **No Power Analysis:** Cannot determine if sample size sufficient for production
2. **No Effect Size:** Cannot assess practical significance (only statistical)
3. **No Hypothesis Testing:** Computes CIs but doesn't test H₀ vs H₁
4. **No Multiple Comparisons Correction:** If testing multiple experiments, need Bonferroni/FDR

**SOP §6 Compliance:**
- ✅ n≥30 check (alpha threshold)
- ❌ Power ≥0.80 (production threshold) - MISSING
- ❌ Effect size ≥20% (practical significance) - MISSING

---

## Integration Assessment

### Current State
- **Scripts exist and work** (tested on real directories)
- **Not wired to actual infrastructure** (placeholder paths)
- **No CI integration** (workflow exists but will fail)
- **CSV schema mismatch** (columns don't match actual data)

### Required Integration Steps
1. **Wire directory paths:**
   - Update workflow: `bus/outbox bus/inbox` (or create `bus/v3/`)
   - Remove placeholder references

2. **Fix CSV column mapping:**
   - Map `actual_revenue` → `revenue_realized`
   - Map `time_hours` → `time_spent_hours`
   - Map `actual_conversions` → `deals_closed` (or clarify metric)

3. **Add verification blocks:**
   - Scripts emit verification JSON
   - Workflow wraps with agent_id/timestamp

4. **Atomic writes:**
   - Implement SOP §5 protocol for log files

5. **Integration tests:**
   - Test with real CSV samples
   - Test with actual bus directories

---

## Recommendations

### Immediate (P0)
1. **Fix directory paths** - Update workflow to use `bus/outbox bus/inbox`
2. **Fix CSV column mapping** - Align script expectations with actual CSV schema
3. **Add atomic writes** - Implement SOP §5 protocol

### Short-term (P1)
4. **Add verification blocks** - SOP compliance for claims validation
5. **Add power analysis** - SOP §6 production threshold compliance
6. **Add integration tests** - Validate against real data

### Medium-term (P2)
7. **Per-directory breakdown** - Better error context
8. **Configurable confidence** - Allow 90%, 99% CIs
9. **Effect size calculation** - Practical significance assessment

---

## Final Verdict

**KEEP:** Core algorithms (backlog metrics, Wilson CI) - mathematically sound, defensively programmed  
**INTEGRATE:** Fix paths, atomic writes, CSV mapping, verification blocks, power analysis  
**OMIT:** Placeholder references, hardcoded confidence, missing error context

**Production Readiness:** **3/10** → **7/10** after fixes (INTEGRATE phase)

**Next Steps:**
1. Create integration task list with priority assignments
2. Update scripts with fixes (paths, CSV mapping, atomic writes)
3. Add integration tests with real data samples
4. Deploy to staging for validation before production

---

**Analysis Complete:** 2025-11-21T11:45:00Z  
**Methodology:** Adversarial/Devil's Advocate + Scientific/Statistical + Programmer rigor per SOP v25.2  
**Evidence Files:** Attached test outputs, code reviews, directory listings, CSV samples

