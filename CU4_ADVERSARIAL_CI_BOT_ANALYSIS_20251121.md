# CU4 Adversarial Analysis: MergeProof CI Bot Implementation
**Date:** 2025-11-21  
**Mode:** Adversarial-Devil's Advocate-Scientific-Statistician-Programmer  
**Authority:** SOP v25.2 + Evidence-Based Verification  
**Status:** CRITICAL ISSUES IDENTIFIED

---

## Executive Summary

**VERDICT:** CI Bot implementation has **SCHEMA MISMATCH** with actual `EXPERIMENTS_MERGEPROOF.yaml`. Bot will fail to extract prices, SKUs, and EV metrics correctly. **NOT PRODUCTION-READY** without fixes.

**Critical Issues:**
1. ❌ **Schema Mismatch**: Bot expects nested `offer`/`metrics` structure, but actual schema is flat
2. ❌ **Price Extraction Failure**: Bot looks in `offer.price_usd`, but actual schema has `avg_deal_revenue`/`expected_revenue_per_conversion`
3. ❌ **EV Extraction Failure**: Bot looks in `metrics.ev_per_hour`, but actual schema has `baseline_ev_per_hour` at top level
4. ⚠️ **Missing Error Handling**: Base64 decoding, PR comment posting not gracefully handled
5. ⚠️ **Workflow Missing GITHUB_EVENT_PATH**: Workflow doesn't set `GITHUB_EVENT_PATH` env var

**What Works:**
- ✅ Python syntax valid
- ✅ Regex patterns valid
- ✅ File path correct (`DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml`)
- ✅ Pagination logic present
- ✅ Experiment loading handles both list and dict schemas

---

## Evidence-Based Verification

### 1. Schema Mismatch (CRITICAL)

**Claim:** Bot extracts prices from `offer.price_usd`, `offer.price`, etc.

**Reality Check:**
```bash
# Actual experiment structure (from EXPERIMENTS_MERGEPROOF.yaml):
experiments:
  - id: LINKEDIN_DMS_WARM
    status: idea
    baseline_ev_per_hour: 832.0
    avg_deal_revenue: 1200.0
    expected_revenue_per_conversion: 1200.0
    # NO 'offer' key
    # NO 'metrics' key
```

**Bot's Extraction Logic:**
```python
# scripts/mergeproof_ci_bot.py:193-201
def _extract_offer_price(exp: Dict[str, Any]) -> Optional[float]:
    offer = exp.get("offer") or {}  # ❌ Returns {} for actual schema
    for key in ("price_usd", "price", "price_per_repo_month", "price_k"):
        v = offer.get(key)  # ❌ Will always be None
        ...
```

**Impact:** Bot will **NEVER** find prices in actual experiments. Price-based claim matching will fail.

**Fix Required:**
```python
def _extract_offer_price(exp: Dict[str, Any]) -> Optional[float]:
    # Try nested offer first (for future schema)
    offer = exp.get("offer") or {}
    for key in ("price_usd", "price", "price_per_repo_month", "price_k"):
        v = offer.get(key)
        if isinstance(v, (int, float)):
            if key == "price_k":
                return float(v) * 1000.0
            return float(v)
    
    # Fallback to flat schema (actual current schema)
    for key in ("avg_deal_revenue", "expected_revenue_per_conversion", "price_usd", "price"):
        v = exp.get(key)
        if isinstance(v, (int, float)):
            return float(v)
    return None
```

### 2. EV Extraction Failure (CRITICAL)

**Claim:** Bot extracts EV from `metrics.ev_per_hour`.

**Reality Check:**
```bash
# Actual experiment has:
baseline_ev_per_hour: 832.0  # At top level, not in metrics
```

**Bot's Extraction Logic:**
```python
# scripts/mergeproof_ci_bot.py:211-217
def _extract_ev_per_hour(exp: Dict[str, Any]) -> Optional[float]:
    metrics = exp.get("metrics") or exp.get("oec") or {}  # ❌ Returns {} for actual schema
    for key in ("ev_per_hour", "revenue_per_eng_hour", "baseline_ev_per_hour"):
        v = metrics.get(key)  # ❌ Will always be None
        ...
```

**Impact:** Bot will **NEVER** find EV metrics. EV-based analysis will fail.

**Fix Required:**
```python
def _extract_ev_per_hour(exp: Dict[str, Any]) -> Optional[float]:
    # Try nested metrics first (for future schema)
    metrics = exp.get("metrics") or exp.get("oec") or {}
    for key in ("ev_per_hour", "revenue_per_eng_hour", "baseline_ev_per_hour"):
        v = metrics.get(key)
        if isinstance(v, (int, float)):
            return float(v)
    
    # Fallback to flat schema (actual current schema)
    for key in ("baseline_ev_per_hour", "ev_per_hour", "revenue_per_eng_hour"):
        v = exp.get(key)
        if isinstance(v, (int, float)):
            return float(v)
    return None
```

### 3. SKU Extraction (PARTIALLY WORKING)

**Claim:** Bot extracts SKU from `offer.sku` or `exp.id`.

**Reality Check:**
```bash
# Actual experiment has:
id: LINKEDIN_DMS_WARM  # ✅ Bot will find this via fallback
```

**Bot's Extraction Logic:**
```python
# scripts/mergeproof_ci_bot.py:203-209
def _extract_sku(exp: Dict[str, Any]) -> Optional[str]:
    offer = exp.get("offer") or {}  # ❌ Returns {} for actual schema
    for key in ("sku", "name", "id"):
        v = offer.get(key) or exp.get(key)  # ✅ Fallback to exp.get("id") works
        ...
```

**Impact:** SKU extraction **WORKS** via fallback to `exp.get("id")`, but inefficient (checks empty dict first).

**Fix Required:** Optimize to check top-level first:
```python
def _extract_sku(exp: Dict[str, Any]) -> Optional[str]:
    # Check top-level first (actual schema)
    for key in ("id", "sku", "name"):
        v = exp.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()
    
    # Fallback to nested offer (for future schema)
    offer = exp.get("offer") or {}
    for key in ("sku", "name", "id"):
        v = offer.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None
```

### 4. Workflow Missing GITHUB_EVENT_PATH (CRITICAL)

**Claim:** Bot reads PR event from `GITHUB_EVENT_PATH`.

**Reality Check:**
```yaml
# .github/workflows/mergeproof-ci-bot.yml:30-35
- name: Run MergeProof CI Bot
  env:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
    MERGEPROOF_STRICT: "1"
  run: |
    python scripts/mergeproof_ci_bot.py
```

**Missing:** `GITHUB_EVENT_PATH` is not set. GitHub Actions automatically sets this, but it's not explicit.

**Impact:** Bot will fail immediately if `GITHUB_EVENT_PATH` is missing (which it shouldn't be in Actions, but explicit is better).

**Fix Required:** Make it explicit:
```yaml
- name: Run MergeProof CI Bot
  env:
    GITHUB_EVENT_PATH: ${{ github.event_path }}
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
    GITHUB_REPOSITORY: ${{ github.repository }}
    MERGEPROOF_STRICT: "1"
  run: |
    python scripts/mergeproof_ci_bot.py
```

### 5. Error Handling Gaps (MEDIUM)

**Issues Identified:**
1. Base64 decoding errors not caught (line 184-188 has try/except, but may not cover all cases)
2. PR comment posting failures are caught but only logged (line 494-495)
3. Missing `GITHUB_EVENT_PATH` raises `SystemExit` (line 89) - correct behavior

**Impact:** Bot may fail silently on some errors, making debugging harder.

**Fix Required:** Add more explicit error handling and logging.

---

## K/I/O Assessment

### KEEP ✅

1. **Core Design Philosophy**
   - ✅ Self-contained Python script
   - ✅ GitHub Actions workflow pattern
   - ✅ Status-based gating logic
   - ✅ Claim matching algorithm (conceptually sound)

2. **Regex Patterns**
   - ✅ PRICE_PATTERN: Valid
   - ✅ SLA_PATTERN: Valid
   - ✅ GUARANTEE_PATTERN: Valid
   - ✅ SKU_PATTERN: Valid

3. **File Path Configuration**
   - ✅ `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml` path correct
   - ✅ Handles both list and dict YAML schemas

### INTEGRATE 🔄 (WITH FIXES)

1. **Schema Compatibility Layer**
   - 🔄 Add fallback extraction for flat schema
   - 🔄 Support both nested (`offer`/`metrics`) and flat schemas
   - 🔄 Prioritize actual schema (flat) over hypothetical nested schema

2. **Error Handling**
   - 🔄 Explicit `GITHUB_EVENT_PATH` in workflow
   - 🔄 Better error messages for schema mismatches
   - 🔄 Graceful degradation when experiments file missing

3. **Testing**
   - 🔄 Unit tests for extraction functions with actual schema
   - 🔄 Integration test with real `EXPERIMENTS_MERGEPROOF.yaml`
   - 🔄 Test claim matching with real experiment data

### OMIT ❌

1. **Hypothetical Nested Schema Support** (as primary)
   - ❌ Don't prioritize `offer.price_usd` over `avg_deal_revenue`
   - ❌ Don't prioritize `metrics.ev_per_hour` over `baseline_ev_per_hour`
   - ❌ Support nested as fallback only

2. **Silent Failures**
   - ❌ Don't silently skip experiments when extraction fails
   - ❌ Don't silently fail PR comment posting
   - ❌ Log all failures explicitly

---

## Statistical Rigor Assessment

### Sample Size (n)

**Current State:**
- Experiments in file: **10**
- Bot can load: **10** (✅)
- Bot can extract SKU: **10** (✅, via fallback)
- Bot can extract price: **0** (❌, schema mismatch)
- Bot can extract EV: **0** (❌, schema mismatch)

**Required for Statistical Validity:**
- n ≥ 30 for alpha-level testing
- Current: n = 10 (insufficient for production claims)

**Verdict:** Bot cannot extract sufficient data for statistical validation due to schema mismatch.

### Power Analysis

**Not Applicable:** Bot is a gating mechanism, not a statistical test. However, it must correctly identify experiment status to gate PRs.

**Status Distribution (from actual file):**
- `idea`: Multiple experiments
- `running`: Unknown (need full file analysis)
- `candidate`: Unknown
- `ready`: Unknown
- `production`: Unknown
- `pruned`: Unknown

**Impact:** Bot's status-based gating depends on correct status extraction, which should work (status is at top level).

---

## Programmer Mode: Code Quality

### Code Structure

**Strengths:**
- ✅ Clean dataclass models
- ✅ Separation of concerns (loading, extraction, matching, evaluation)
- ✅ Type hints present
- ✅ Debug logging infrastructure

**Weaknesses:**
- ❌ Schema extraction assumes nested structure (doesn't match reality)
- ⚠️ Error handling could be more explicit
- ⚠️ No unit tests visible

### Dependencies

**Claimed:** `pyyaml`, `requests` only

**Verified:** ✅ Correct. No external services, no Redis, no complex orchestration.

### Performance

**Not Critical:** Bot runs on PR events, not in hot path. Performance acceptable even with inefficient extraction.

---

## Recommendations

### P0 - CRITICAL (Must Fix Before Production)

1. **Fix Schema Extraction**
   - Update `_extract_offer_price()` to check flat schema first
   - Update `_extract_ev_per_hour()` to check flat schema first
   - Optimize `_extract_sku()` to check top-level first

2. **Fix Workflow**
   - Add explicit `GITHUB_EVENT_PATH` env var
   - Add explicit `GITHUB_REPOSITORY` env var

3. **Add Integration Test**
   - Test with actual `EXPERIMENTS_MERGEPROOF.yaml`
   - Verify price/EV/SKU extraction works
   - Verify claim matching works

### P1 - HIGH (Should Fix Soon)

1. **Improve Error Handling**
   - Explicit error messages for schema mismatches
   - Better logging for debugging

2. **Add Unit Tests**
   - Test extraction functions with both schemas
   - Test claim matching logic
   - Test status-based gating

### P2 - MEDIUM (Nice to Have)

1. **Schema Documentation**
   - Document supported schemas
   - Document extraction priority

2. **Performance Optimization**
   - Cache experiment loading
   - Optimize regex matching

---

## Final Verdict

**Status:** ❌ **NOT PRODUCTION-READY**

**Blockers:**
1. Schema mismatch prevents price/EV extraction
2. Workflow missing explicit env vars
3. No integration tests with actual schema

**Path to Production:**
1. Fix schema extraction (P0)
2. Fix workflow env vars (P0)
3. Add integration test (P0)
4. Test with real PR (P1)
5. Set as required check (P1)

**Estimated Fix Time:** 2-4 hours

---

**Analysis Complete**  
**CU4 - Adversarial-Devil's Advocate-Scientific-Statistician-Programmer Mode**

