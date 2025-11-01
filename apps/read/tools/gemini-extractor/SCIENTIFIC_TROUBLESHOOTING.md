# 🔬 SCIENTIFIC METHOD: Troubleshooting Extraction Failures

**Framework:** GENERATE → TEST → OUTCOME → LEARN  
**Goal:** Understand why test-002 failed media capture while test-001/003 succeeded  
**Approach:** Rapid hypothesis generation and testing with zero regression

---

## 📊 CURRENT DATA

### Success Pattern (test-001, test-003)
- ✅ URL format: `gemini.google.com/share/XXXXXXXX`
- ✅ Images captured: 13/13
- ✅ Audio captured: 13/13
- ✅ Text captured: 13/13
- ✅ Duration: ~115 seconds

### Failure Pattern (test-002)
- ⚠️ URL format: `gemini.google.com/gem/storybook/XXXXXXXX`
- ❌ Images captured: 0/13
- ❌ Audio captured: 0/13
- ✅ Text captured: 13/13
- ⚠️ Duration: 117 seconds (similar)

---

## 🧪 PHASE 1: GENERATE HYPOTHESES

### Hypothesis 1: URL Format Difference
**Theory:** `/share/` vs `/gem/storybook/` URLs have different asset loading patterns

**Evidence:**
- test-001: `/share/` → SUCCESS
- test-002: `/gem/storybook/` → FAILURE
- test-003: `/share/` → SUCCESS

**Probability:** HIGH (100% correlation so far)

**Test:** Extract from another `/gem/storybook/` URL to confirm pattern

---

### Hypothesis 2: Network Timing Issue
**Theory:** test-002 didn't wait long enough for assets to load

**Evidence:**
- Duration similar (~117s vs ~115s)
- Text extracted successfully (loads first)
- Assets might load asynchronously after text

**Probability:** MEDIUM (timing could be factor)

**Test:** Re-extract test-002 with longer wait times

---

### Hypothesis 3: Page Structure Variation
**Theory:** Different URL formats serve different DOM structures

**Evidence:**
- Text extraction worked (same selectors)
- Media failed (different selectors/structure?)
- Same story content, different presentation

**Probability:** HIGH (architectural difference)

**Test:** Compare DOM structure between `/share/` and `/gem/storybook/`

---

### Hypothesis 4: Authentication/Permissions
**Theory:** `/gem/storybook/` URLs require different permissions

**Evidence:**
- Both URLs load in browser
- Text accessible, media blocked
- Could be CSP/CORS difference

**Probability:** MEDIUM (security headers)

**Test:** Check network responses for 403/401 errors

---

### Hypothesis 5: Asset URL Pattern Difference
**Theory:** Media assets use different URL patterns between formats

**Evidence:**
- Network interception looks for `googleusercontent`
- Different formats might use different CDNs
- Text is in HTML, media is external

**Probability:** HIGH (network capture logic)

**Test:** Monitor network traffic to see actual asset URLs

---

## 🎯 PHASE 2: PRIORITIZED EXPERIMENTS

### Experiment 1: URL Format Correlation Test
**Hypothesis:** `/share/` works, `/gem/storybook/` fails  
**Time:** 2 minutes  
**Regression Risk:** ZERO (read-only test)  
**Expected Outcome:** Confirm pattern with more data  

**Actions:**
1. Check if test-002 URL is accessible
2. Note any differences in page load behavior
3. Document URL format findings

**Success Criteria:** Pattern confirmed or refuted

---

### Experiment 2: Extended Wait Time Test
**Hypothesis:** Longer wait = more assets captured  
**Time:** 5 minutes  
**Regression Risk:** ZERO (only increases wait)  
**Expected Outcome:** test-002 captures assets with more time  

**Actions:**
1. Modify `extract-simple.mjs` to wait 15s per page (vs 5s)
2. Re-run on test-002 URL
3. Compare asset capture count

**Success Criteria:** Images/audio > 0 with longer wait

---

### Experiment 3: Network Traffic Analysis
**Hypothesis:** Different asset URLs not captured  
**Time:** 3 minutes  
**Regression Risk:** ZERO (diagnostic only)  
**Expected Outcome:** Identify actual asset URLs  

**Actions:**
1. Run extraction with full network logging
2. Capture all response URLs
3. Identify why assets not matching filters

**Success Criteria:** Find actual asset URL patterns

---

### Experiment 4: DOM Structure Comparison
**Hypothesis:** Different page structures  
**Time:** 2 minutes  
**Regression Risk:** ZERO (read-only)  
**Expected Outcome:** Find structural differences  

**Actions:**
1. Save HTML of both URL formats
2. Compare DOM selectors
3. Document differences

**Success Criteria:** Identify structural variations

---

### Experiment 5: Enhanced Asset Detection
**Hypothesis:** Need broader URL matching  
**Time:** 10 minutes  
**Regression Risk:** LOW (only expands matching)  
**Expected Outcome:** Capture more asset types  

**Actions:**
1. Add alternative URL patterns to network filter
2. Test on both URL formats
3. Measure improvement

**Success Criteria:** test-002 captures assets

---

## 📈 EXPERIMENT SCORING

### Formula:
```
Score = (Value / Cost) × Reliability × Impact

Value = Goal Contribution (1-10)
Cost = Time in minutes
Reliability = Success Probability (0-1)
Impact = How many users affected (1-10)
```

### Scores:

| Exp | Value | Cost | Reliability | Impact | Score |
|-----|-------|------|-------------|--------|-------|
| 1   | 8     | 2    | 0.9         | 7      | 25.2  |
| 2   | 7     | 5    | 0.6         | 8      | 6.7   |
| 3   | 9     | 3    | 0.8         | 9      | 21.6  |
| 4   | 6     | 2    | 0.9         | 6      | 16.2  |
| 5   | 10    | 10   | 0.7         | 10     | 7.0   |

**Execution Order:**
1. Exp 1 (Score: 25.2) - Quick pattern confirmation
2. Exp 3 (Score: 21.6) - Network analysis
3. Exp 4 (Score: 16.2) - DOM comparison
4. Exp 5 (Score: 7.0) - Enhancement
5. Exp 2 (Score: 6.7) - Wait time (if needed)

---

## 🚀 EXECUTION PLAN

### Phase 1: Rapid Diagnosis (7 minutes)
```
Minute 1-2: Exp 1 - URL format test
Minute 3-5: Exp 3 - Network analysis
Minute 6-7: Exp 4 - DOM comparison
```

### Phase 2: Solution (10-15 minutes)
```
Based on findings, implement fix
Test on both URL formats
Validate no regression
```

### Phase 3: Validation (5 minutes)
```
Re-test all 3 URLs
Confirm improvement
Document pattern
```

**Total Time:** 22-27 minutes  
**Regression Risk:** ZERO (diagnostic first, then careful implementation)

---

## 🎯 SUCCESS CRITERIA

### Tier 1 (Must Have):
- ✅ Understand why test-002 failed
- ✅ Document root cause with evidence
- ✅ No regression on test-001/003

### Tier 2 (Should Have):
- ✅ Fix implemented and tested
- ✅ test-002 re-run shows improvement
- ✅ Pattern documented for future

### Tier 3 (Nice to Have):
- ✅ Proactive detection of problematic URLs
- ✅ Automatic handling of both formats
- ✅ User warning for known issues

---

## 📝 ZERO REGRESSION GUARDRAILS

### Before ANY changes:
1. ✅ Save current `extract-simple.mjs` as backup
2. ✅ Document current behavior (test-001/003 work)
3. ✅ Define rollback procedure

### During changes:
1. ✅ Test on success case first (test-001)
2. ✅ Only proceed if no regression
3. ✅ Incremental changes with validation

### After changes:
1. ✅ Re-run all 3 tests
2. ✅ Confirm test-001/003 still work
3. ✅ Document any behavior changes

---

**Status:** Ready to execute  
**Framework:** Scientific Method with zero regression  
**Timeline:** 22-27 minutes to root cause + fix

