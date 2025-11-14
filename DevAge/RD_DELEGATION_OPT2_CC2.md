# 🔬 R&D DELEGATION: OPT2 - Wait Time Optimization

**Delegated To:** CC2 (Claude Code - Automation Agent)
**Priority:** P2
**Effort:** ~2 hours
**Expected ROI:** HIGH (50% time reduction)
**Status:** READY FOR AUTONOMOUS EXECUTION
**Correlation ID:** opt2-wait-optimization-20251031

---

## 🎯 OBJECTIVE

Optimize wait times in extraction script to reduce total test duration by 50%.

**Current:** 40 minutes (30 tests)
**Target:** 20 minutes (30 tests)
**Method:** Reduce unnecessary waits in page navigation

---

## 📊 BASELINE DATA

**Current Wait Times (per test):**
- Initial page load: 15,000ms (15s)
- Listen button: 5,000ms (5s)
- Per page (×12): 6,000ms (6s) = 72s total
- Next button delay: 2,000ms (2s) × 11 = 22s
- **Total waits: ~114s per test**
- **Extraction time: ~360s per test**
- **Waits = 31.7% of total time**

---

## 🔬 HYPOTHESIS

**H1:** Reducing waits from 6s → 3s per page will cut total time by ~50%

**Scientific Basis:**
- Current: 72s page waits + 22s button waits + 20s initial = 114s waits
- Proposed: 36s page waits + 11s button waits + 10s initial = 57s waits
- Savings: 57s per test
- 30 tests: 1,710s saved = 28.5 minutes saved
- Expected: 40 min → 20-25 min

---

## 📋 IMPLEMENTATION TASKS

### Task 1: Analyze Current Waits
**File:** `tools/gemini-extractor/test-single-baseline.mjs`
**Lines:** Check all `waitForTimeout()` calls
**Data:** Measure actual necessary wait vs current wait

### Task 2: Optimize Wait Times
**Changes:**
```javascript
// Current (lines ~66-82)
await page.waitForTimeout(15000);  // Initial load
await page.waitForTimeout(5000);   // Listen button
await page.waitForTimeout(6000);   // Per page (×12)
await page.waitForTimeout(2000);   // Next button (×11)

// Proposed
await page.waitForTimeout(10000);  // Initial load (15s → 10s)
await page.waitForTimeout(3000);   // Listen button (5s → 3s)
await page.waitForTimeout(3000);   // Per page (6s → 3s)
await page.waitForTimeout(1000);   // Next button (2s → 1s)
```

### Task 3: Replace Fixed Waits with Smart Waits
**Method:** Use Playwright's `waitForSelector` instead of fixed timeouts
```javascript
// Instead of: await page.waitForTimeout(6000);
// Use: await page.waitForSelector('audio', { state: 'attached', timeout: 10000 });
```

### Task 4: Create OPT2 Branch
```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read
git checkout -b opt2-wait-optimization-20251031
```

### Task 5: Implement Changes
- Copy `test-single-baseline.mjs` → `test-single-opt2.mjs`
- Apply optimizations
- Test with n=1 (should be ~180-200s)
- Validate extraction quality (13/13 images + audio)

### Task 6: F2S2 Validation
**Protocol:** Fail Fast, Scale Slow
- n=1: Test single extraction (~3 min expected)
- n=5: Test 5 parallel (~6-7 min expected vs 6.4 min baseline)
- n=30: Full batch (20-25 min expected vs 40 min baseline)

### Task 7: Create Batch Script
- Copy `run-batch-parallel-with-retry.sh`
- Update to use `test-single-opt2.mjs`
- Name: `run-batch-opt2.sh`

### Task 8: Generate Outcome Lock
**File:** `outcome_locks/opt2_validation_*.json`
**Contents:**
- Hypothesis statement
- Baseline vs OPT2 comparison
- Statistical analysis (n=30)
- Success rate
- Time savings
- ADSM scoring

---

## ✅ SUCCESS CRITERIA

**Minimum (Acceptable):**
- n=30 completes in <30 minutes (25% improvement)
- Success rate ≥90%
- All extraction quality maintained (13/13)

**Target (Goal):**
- n=30 completes in 20-25 minutes (40-50% improvement)
- Success rate ≥93% (match baseline)
- Statistical significance p<0.05

**Excellent:**
- n=30 completes in <20 minutes (50%+ improvement)
- Success rate ≥95%
- Zero quality degradation

---

## 🚨 ROLLBACK CRITERIA

**Abort if:**
- Success rate drops below 85%
- Quality degrades (missing images/audio)
- Extraction errors increase
- No measurable speedup after n=5 test

---

## 📊 VERIFICATION REQUIREMENTS

**Must Include:**
```json
{
  "verification": {
    "command": "test -f test-opt2-output/manifest.json && jq .success test-opt2-output/manifest.json",
    "output": "true",
    "timestamp": "ISO-8601",
    "agent_id": "CC2"
  }
}
```

**Per SOP §6:** All claims require verification with timestamp <5min

---

## 🔄 COORDINATION PROTOCOL (SOP §2)

### Before Starting
```bash
# Post to bus
{
  "type": "COORDINATION",
  "from": "CC2",
  "to": ["CU3", "ALL"],
  "action": "opt2_starting",
  "summary": "CC2 starting OPT2 wait optimization per delegation"
}
```

### After Each Phase
```bash
# Post progress
{
  "type": "STATUS",
  "from": "CC2",
  "action": "opt2_phase_complete",
  "summary": "OPT2 n=X complete: Y/X success, Z seconds"
}
```

### When Complete
```bash
# Post final results
{
  "type": "STATUS",
  "from": "CC2",
  "action": "opt2_complete",
  "summary": "OPT2 validated: X% success, Y% time savings"
}
```

---

## 📁 DELIVERABLES

1. **Code:**
   - `tools/gemini-extractor/test-single-opt2.mjs`
   - `tools/gemini-extractor/run-batch-opt2.sh`

2. **Data:**
   - Test results logs (n=1, n=5, n=30)
   - Outcome lock JSON
   - Performance comparison

3. **Documentation:**
   - OPT2 results markdown
   - Wait time analysis
   - Recommendations

4. **Git:**
   - Branch: `opt2-wait-optimization-20251031`
   - Commit with full context
   - Ready for PR/merge

---

## 🤖 AUTONOMOUS EXECUTION APPROVED

**Decision Type:** Type 1 (SOP §7 - Execute First)
- Reversible: YES (git revert)
- Impact: LOW (development branch)
- ROI: HIGH (50% time savings)

**CC2 Authority:** FULL AUTONOMOUS EXECUTION
- No approval needed for development
- Post to bus at key milestones
- Create outcome locks
- Self-validate with F2S2

---

## 📞 SUPPORT & ESCALATION

**Questions:** Post to bus with correlation ID
**Blockers:** Escalate to CU3 or Tu
**Success:** Post results to bus for team awareness

---

**Status:** ✅ READY FOR CC2 AUTONOMOUS EXECUTION
**Expected Completion:** 2-4 hours
**Expected Result:** 50% time reduction (40 min → 20 min)

**GO!** 🚀

